import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'doctor_dto.g.dart';

@JsonSerializable()
class DoctorDto {
    @JsonKey(name: "doctor_id")
    String? doctorId;
    @JsonKey(name: "name")
    String? name;
    @JsonKey(name: "speciality")
    String? speciality;
    @JsonKey(name: "title")
    String? title;
    @JsonKey(name: "image")
    String? image;
    // num عشان التقييم ممكن يبقى كسر (4.8)
    @JsonKey(name: "rating")
    num? rating;
    @JsonKey(name: "area")
    String? area;
    @JsonKey(name: "governorate")
    String? governorate;
    @JsonKey(name: "consultation_fee")
    int? consultationFee;
    @JsonKey(name: "years_of_experience")
    int? yearsOfExperience;
    @JsonKey(name: "works_today")
    bool? worksToday;
    // { "date": "2026-11-05", "time": "16:30" }
    @JsonKey(name: "nearest_available_slot")
    Map<String, dynamic>? nearestAvailableSlot;

    DoctorDto({
        this.doctorId,
        this.name,
        this.speciality,
        this.title,
        this.image,
        this.rating,
        this.area,
        this.governorate,
        this.consultationFee,
        this.yearsOfExperience,
        this.worksToday,
        this.nearestAvailableSlot,
    });

    factory DoctorDto.fromJson(Map<String, dynamic> json) => _$DoctorDtoFromJson(json);

    Map<String, dynamic> toJson() => _$DoctorDtoToJson(this);
    DoctorEntity toEntity() {
      return DoctorEntity(
        doctorId: doctorId,
        name: name,
        speciality: speciality,
        title: title,
        image: image,
        rating: rating,
        area: area,
        governorate: governorate,
        consultationFee: consultationFee,
        yearsOfExperience: yearsOfExperience,
        worksToday: worksToday,
        nearestSlotDate: nearestAvailableSlot?['date']?.toString(),
        nearestSlotTime: nearestAvailableSlot?['time']?.toString(),
      );
    }
}