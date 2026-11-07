import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'doctor_profile_dto.g.dart';

@JsonSerializable(createToJson: false)
class DoctorProfileDto {
  final String? title;
  final String? image;

  @JsonKey(name: '_id')
  final String id;

  final String? bio;
  @JsonKey(name: 'user_id')
  final DoctorProfileUserDto user;

  @JsonKey(name: 'speciality_id')
  final DoctorProfileSpecialityDto speciality;

  @JsonKey(name: 'education_and_qualifications')
  final String? educationAndQualifications;

  @JsonKey(name: 'clinic_name')
  final String? clinicName;

  @JsonKey(name: 'clinic_address')
  final String? clinicAddress;

  final String? area;
  final String? governorate;

  @JsonKey(name: 'rating_average')
  final double ratingAverage;

  @JsonKey(name: 'rating_count')
  final int ratingCount;

  @JsonKey(name: 'consultation_fee')
  final num consultationFee;

  @JsonKey(name: 'years_of_experience')
  final int? yearsOfExperience;

  const DoctorProfileDto({
    required this.id,
    this.bio,
    required this.user,
    required this.speciality,
    this.title,
    this.image,
    this.educationAndQualifications,
    this.clinicName,
    this.clinicAddress,
    this.area,
    this.governorate,
    required this.ratingAverage,
    required this.ratingCount,
    required this.consultationFee,
    this.yearsOfExperience,
  });

  factory DoctorProfileDto.fromJson(Map<String, dynamic> json) =>
      _$DoctorProfileDtoFromJson(json);

  DoctorProfileEntity toEntity() {
    return DoctorProfileEntity(
      id: id,
      name: user.fullName,
      speciality: speciality.name,
      consultationFee: consultationFee,
      ratingAverage: ratingAverage,
      ratingCount: ratingCount,
      title: title,
      image: image,
      bio: bio,
      educationAndQualifications: educationAndQualifications,
      clinicName: clinicName,
      clinicAddress: clinicAddress,
      area: area,
      governorate: governorate,
      yearsOfExperience: yearsOfExperience,
    );
  }
}

@JsonSerializable(createToJson: false)
class DoctorProfileUserDto {
  @JsonKey(name: 'full_name')
  final String fullName;

  const DoctorProfileUserDto({required this.fullName});

  factory DoctorProfileUserDto.fromJson(Map<String, dynamic> json) =>
      _$DoctorProfileUserDtoFromJson(json);
}

@JsonSerializable(createToJson: false)
class DoctorProfileSpecialityDto {
  final String name;

  const DoctorProfileSpecialityDto({required this.name});

  factory DoctorProfileSpecialityDto.fromJson(Map<String, dynamic> json) =>
      _$DoctorProfileSpecialityDtoFromJson(json);
}
