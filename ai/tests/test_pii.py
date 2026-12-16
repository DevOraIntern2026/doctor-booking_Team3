import pytest

from app.services.pii_service import sanitize_pii


def test_email_redacted():
    result = sanitize_pii("Contact me at mahmoud@example.com please")
    assert result.detected is True
    assert result.sanitized_text == "Contact me at [EMAIL] please"
    assert result.entities[0].type == "email"
    assert result.entities[0].value == "mahmoud@example.com"
    assert result.entities[0].replacement == "[EMAIL]"


@pytest.mark.parametrize(
    "phone",
    [
        "01012345678",  # local Egyptian mobile
        "01112345678",
        "01212345678",
        "01512345678",
        "+201012345678",  # +20
        "00201012345678",  # 0020
        "010 1234 5678",  # spaced
        "010-1234-5678",  # dashed
        "٠١٠١٢٣٤٥٦٧٨",  # Arabic-Indic digits
    ],
)
def test_egyptian_phone_formats_redacted(phone):
    result = sanitize_pii(f"call {phone} now")
    assert result.sanitized_text == "call [PHONE] now"
    assert [(e.type, e.value) for e in result.entities] == [("phone", phone)]


def test_plus_20_phone_redacted():
    assert sanitize_pii("+201012345678").sanitized_text == "[PHONE]"


def test_0020_phone_redacted():
    assert sanitize_pii("00201012345678").sanitized_text == "[PHONE]"


def test_international_phone_with_plus_redacted():
    result = sanitize_pii("my number is +1 555 123 4567")
    assert result.sanitized_text == "my number is [PHONE]"


def test_national_id_redacted():
    result = sanitize_pii("My national ID is 29001011234567.")
    assert result.sanitized_text == "My national ID is [NATIONAL_ID]."
    assert result.entities[0].type == "national_id"
    assert result.entities[0].value == "29001011234567"


def test_14_digit_number_with_invalid_id_structure_preserved():
    # Century digit 1 and month 13 are not a valid national-ID layout.
    text = "Reference 11913011234567"
    assert sanitize_pii(text).sanitized_text == text


def test_multiple_pii_values_redacted_in_order():
    text = "Email a.b@example.org, phone +201112345678, ID 30105150101234."
    result = sanitize_pii(text)
    assert result.sanitized_text == "Email [EMAIL], phone [PHONE], ID [NATIONAL_ID]."
    assert [e.type for e in result.entities] == ["email", "phone", "national_id"]


def test_arabic_message_with_phone():
    result = sanitize_pii("رقمي 01012345678 وعندي صداع شديد")
    assert result.sanitized_text == "رقمي [PHONE] وعندي صداع شديد"


def test_arabic_text_attached_to_phone():
    assert sanitize_pii("رقمي01012345678").sanitized_text == "رقمي[PHONE]"


def test_english_message_with_email_and_phone():
    text = "My email is mahmoud@example.com and my phone is 01012345678. I have a headache."
    expected = "My email is [EMAIL] and my phone is [PHONE]. I have a headache."
    assert sanitize_pii(text).sanitized_text == expected


def test_digits_inside_email_not_treated_as_phone():
    result = sanitize_pii("01012345678@example.com")
    assert result.sanitized_text == "[EMAIL]"
    assert [e.type for e in result.entities] == ["email"]


def test_blood_pressure_preserved_next_to_phone():
    text = "My BP is 180/120 and my phone is 01012345678"
    assert sanitize_pii(text).sanitized_text == "My BP is 180/120 and my phone is [PHONE]"


@pytest.mark.parametrize(
    "text",
    [
        "My BP is 180/120",
        "Temperature 38.5",
        "Heart rate 120 bpm",
        "I took 5 mg",
        "I take 500 mg twice a day",
        "Since 2026",
        "Appointment on 2026-10-05",
        "Sugar 110 mg/dl, HbA1c 6.5%, weight 85 kg",
        "Glucose readings: 120 140 160 180",
    ],
)
def test_medical_values_preserved(text):
    result = sanitize_pii(text)
    assert result.detected is False
    assert result.sanitized_text == text
    assert result.entities == []


def test_trailing_dose_not_swallowed_by_international_phone():
    result = sanitize_pii("+1 555 123 4567 5 mg")
    assert result.sanitized_text == "[PHONE] 5 mg"


def test_message_without_pii_unchanged():
    text = "عندي وجع في بطني بعد الأكل وانتفاخ"
    result = sanitize_pii(text)
    assert result.detected is False
    assert result.sanitized_text == text


def test_original_input_not_mutated():
    text = "Phone 01012345678, email x@example.com"
    snapshot = str(text)
    sanitize_pii(text)
    assert text == snapshot
