import 'package:json_annotation/json_annotation.dart';

import 'doctor_profile_dto.dart';

part 'get_doctor_profile_response.g.dart';

@JsonSerializable(createToJson: false)
class GetDoctorProfileResponse {
  final bool success;
  final DoctorProfileDto? data;

  const GetDoctorProfileResponse({
    required this.success,
    this.data,
  });

  factory GetDoctorProfileResponse.fromJson(
      Map<String, dynamic> json,
      ) => _$GetDoctorProfileResponseFromJson(json);
}