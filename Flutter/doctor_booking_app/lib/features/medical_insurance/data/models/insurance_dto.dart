import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'insurance_dto.g.dart';

@JsonSerializable(createToJson: false)
class InsuranceDto {
  @JsonKey(name: '_id')
  final String? id;

  @JsonKey(name: 'insurance_company')
  final String? insuranceCompany;

  @JsonKey(name: 'card_number')
  final String? cardNumber;

  @JsonKey(name: 'card_last4')
  final String? cardLast4;

  /// ISO: "2028-12-01T00:00:00.000Z"
  @JsonKey(name: 'expiry_date')
  final String? expiryDate;

  @JsonKey(name: 'birth_date')
  final String? birthDate;

  @JsonKey(name: 'card_image')
  final String? cardImage;

  @JsonKey(name: 'coverage_percentage')
  final num? coveragePercentage;

  final String? status;
  final bool? isExpired;

  const InsuranceDto({
    this.id,
    this.insuranceCompany,
    this.cardNumber,
    this.cardLast4,
    this.expiryDate,
    this.birthDate,
    this.cardImage,
    this.coveragePercentage,
    this.status,
    this.isExpired,
  });

  factory InsuranceDto.fromJson(Map<String, dynamic> json) =>
      _$InsuranceDtoFromJson(json);

  InsuranceEntity toEntity() {
    return InsuranceEntity(
      id: id ?? '',
      company: insuranceCompany ?? '',
      cardNumber: cardNumber ?? '',
      cardLast4: cardLast4 ?? '',
      expiryDate: DateTime.tryParse(expiryDate ?? ''),
      birthDate: DateTime.tryParse(birthDate ?? ''),
      cardImage: cardImage,
      coveragePercentage: coveragePercentage,
      status: status,
      isExpired: isExpired ?? false,
    );
  }
}
