import 'package:doctor_booking_app/features/appointments_tab/domain/entities/doctor_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'doctor_dto.g.dart';

@JsonSerializable()
class DoctorDto {
    @JsonKey(name: "id")
    String? id;
    @JsonKey(name: "full_name")
    String? fullName;
    @JsonKey(name: "title")
    String? title;
    @JsonKey(name: "speciality")
    String? speciality;
    @JsonKey(name: "image")
    String? image;
    @JsonKey(name: "clinic_name")
    String? clinicName;
    @JsonKey(name: "clinic_address")
    String? clinicAddress;
    @JsonKey(name: "area")
    String? area;
    @JsonKey(name: "governorate")
    String? governorate;
    @JsonKey(name: "consultation_fee")
    int? consultationFee;

    DoctorDto({
        this.id,
        this.fullName,
        this.title,
        this.speciality,
        this.image,
        this.clinicName,
        this.clinicAddress,
        this.area,
        this.governorate,
        this.consultationFee,
    });

    factory DoctorDto.fromJson(Map<String, dynamic> json) => _$DoctorDtoFromJson(json);

    Map<String, dynamic> toJson() => _$DoctorDtoToJson(this);
    DoctorEntity toEntity() {
      return DoctorEntity(
        id: id,
        fullName: fullName,
        title: title,
        speciality: speciality,
        image: image,
        clinicName: clinicName,
        clinicAddress: clinicAddress,
        area: area,
        governorate: governorate,
        consultationFee: consultationFee,
      );
    }
}