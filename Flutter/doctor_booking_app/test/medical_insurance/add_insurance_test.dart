import 'package:doctor_booking_app/features/medical_insurance/data/models/add_insurance_request_dto.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/utils/insurance_validators.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('AddInsuranceRequestDto', () {
    test('builds the body the API expects', () {
      final dto = AddInsuranceRequestDto.fromEntity(
        AddInsuranceRequestEntity(
          company: ' DevOra ',
          cardNumber: '1234567890123456',
          birthDate: DateTime(2004, 6, 30),
          expiryDate: DateTime(2028, 12, 15),
        ),
      );

      expect(dto.toJson(), {
        'insurance_company': 'DevOra',
        'card_number': '1234567890123456',
        'card_last4': '3456',
        'expiry_date': '12/28',
        'birth_date': '2004-06-30',
      });
    });

    test('pads single-digit months and days', () {
      final json = AddInsuranceRequestDto.fromEntity(
        AddInsuranceRequestEntity(
          company: 'X',
          cardNumber: '123456',
          birthDate: DateTime(1999, 1, 5),
          expiryDate: DateTime(2030, 3),
        ),
      ).toJson();

      expect(json['birth_date'], '1999-01-05');
      expect(json['expiry_date'], '03/30');
      expect(json['card_last4'], '3456');
    });
  });

  group('InsuranceValidators', () {
    final now = DateTime(2026, 11, 6);

    test('required fields', () {
      expect(InsuranceValidators.company('  '), isNotNull);
      expect(InsuranceValidators.birthDate(null, now: now), isNotNull);
      expect(InsuranceValidators.cardNumber(''), isNotNull);
      expect(InsuranceValidators.expiryDate(null, now: now), isNotNull);
    });

    test('card number', () {
      expect(InsuranceValidators.cardNumber('1234 5678 9012'), isNull);
      expect(InsuranceValidators.cardNumber('12345'), isNotNull);
      // حروف وشرطة مسموحة (INS-12345678)، بس رموز تانية لأ.
      expect(InsuranceValidators.cardNumber('INS-12345678'), isNull);
      expect(InsuranceValidators.cardNumber('12_5678'), isNotNull);
      expect(InsuranceValidators.cardNumber('1' * 21), isNotNull);
    });

    test('card number normalization keeps non-numeric values intact', () {
      expect(InsuranceValidators.normalizeCardNumber('1234 5678'), '12345678');
      expect(InsuranceValidators.normalizeCardNumber('1234-5678'), '12345678');
      expect(
        InsuranceValidators.normalizeCardNumber('INS-12345678'),
        'INS-12345678',
      );
    });

    test('birth date cannot be in the future', () {
      expect(
        InsuranceValidators.birthDate(DateTime(2026, 11, 6), now: now),
        isNull,
      );
      expect(
        InsuranceValidators.birthDate(DateTime(2026, 11, 7), now: now),
        isNotNull,
      );
    });

    test('expiry must be this month or later', () {
      expect(
        InsuranceValidators.expiryDate(DateTime(2026, 11, 1), now: now),
        isNull,
      );
      expect(
        InsuranceValidators.expiryDate(DateTime(2026, 10, 31), now: now),
        isNotNull,
      );
    });
  });
}
