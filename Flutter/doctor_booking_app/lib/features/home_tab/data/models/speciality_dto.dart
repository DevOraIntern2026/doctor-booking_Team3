import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'speciality_dto.g.dart';

@JsonSerializable()
class SpecialityDto {
    @JsonKey(name: "_id")
    String? id;
    @JsonKey(name: "name")
    String? name;
    @JsonKey(name: "icon")
    String? icon;
    @JsonKey(name: "description")
    String? description;
    @JsonKey(name: "active_status")
    bool? activeStatus;
    @JsonKey(name: "doctors_count")
    int? doctorsCount;

    SpecialityDto({
        this.id,
        this.name,
        this.icon,
        this.description,
        this.activeStatus,
        this.doctorsCount,
    });

    factory SpecialityDto.fromJson(Map<String, dynamic> json) => _$SpecialityDtoFromJson(json);

    Map<String, dynamic> toJson() => _$SpecialityDtoToJson(this);
    SpecialityEntity toEntity() {
      return SpecialityEntity(
        id: id,
        name: name,
        icon: icon,
        description: description,
        activeStatus: activeStatus,
        doctorsCount: doctorsCount,
      );
    }
}