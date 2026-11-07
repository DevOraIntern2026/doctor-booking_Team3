import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'add_insurance_request_dto.g.dart';

/// body الـ POST:
/// { "insurance_company": "DevOra", "card_number": "1234567890123456",
///   "card_last4": "3456", "expiry_date": "12/28", "birth_date": "2004-06-30" }
@JsonSerializable(createFactory: false)
class AddInsuranceRequestDto {
  @JsonKey(name: 'insurance_company')
  final String insuranceCompany;

  @JsonKey(name: 'card_number')
  final String cardNumber;

  @JsonKey(name: 'card_last4')
  final String cardLast4;

  /// MM/YY
  @JsonKey(name: 'expiry_date')
  final String expiryDate;

  /// YYYY-MM-DD
  @JsonKey(name: 'birth_date')
  final String birthDate;

  const AddInsuranceRequestDto({
    required this.insuranceCompany,
    required this.cardNumber,
    required this.cardLast4,
    required this.expiryDate,
    required this.birthDate,
  });

  factory AddInsuranceRequestDto.fromEntity(AddInsuranceRequestEntity entity) {
    final cardNumber = entity.cardNumber.trim();
    String twoDigits(int value) => value.toString().padLeft(2, '0');

    return AddInsuranceRequestDto(
      insuranceCompany: entity.company.trim(),
      cardNumber: cardNumber,
      cardLast4: cardNumber.length <= 4
          ? cardNumber
          : cardNumber.substring(cardNumber.length - 4),
      expiryDate:
          '${twoDigits(entity.expiryDate.month)}/${twoDigits(entity.expiryDate.year % 100)}',
      birthDate:
          '${entity.birthDate.year}-${twoDigits(entity.birthDate.month)}-${twoDigits(entity.birthDate.day)}',
    );
  }

  Map<String, dynamic> toJson() => _$AddInsuranceRequestDtoToJson(this);
}
