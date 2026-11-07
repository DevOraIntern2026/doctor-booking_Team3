import 'package:doctor_booking_app/features/medical_insurance/data/models/insurance_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'insurance_response.g.dart';

/// { "success": true, "message": "Insurance added successfully", "data": { ... } }
@JsonSerializable(createToJson: false)
class InsuranceResponse {
  final bool success;
  final String? message;
  final InsuranceDto? data;

  const InsuranceResponse({required this.success, this.message, this.data});

  factory InsuranceResponse.fromJson(Map<String, dynamic> json) =>
      _$InsuranceResponseFromJson(json);
}
