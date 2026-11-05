import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_schedule_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'get_doctor_schedule_response.g.dart';

@JsonSerializable(createToJson: false)
class GetDoctorScheduleResponse {
  final bool success;
  final DoctorScheduleDto? data;

  const GetDoctorScheduleResponse({
    required this.success,
    this.data,
  });

  factory GetDoctorScheduleResponse.fromJson(
      Map<String, dynamic> json,
      ) => _$GetDoctorScheduleResponseFromJson(json);
}

@JsonSerializable(createToJson: false)
class DoctorScheduleDto {
  @JsonKey(name: 'doctor_id')
  final String doctorId;

  @JsonKey(name: 'slot_duration_minutes')
  final int slotDurationMinutes;

  final List<DoctorScheduleDayDto> days;

  const DoctorScheduleDto({
    required this.doctorId,
    required this.slotDurationMinutes,
    required this.days,
  });

  factory DoctorScheduleDto.fromJson(Map<String, dynamic> json) =>
      _$DoctorScheduleDtoFromJson(json);

  DoctorScheduleEntity toEntity() {
    return DoctorScheduleEntity(
      doctorId: doctorId,
      slotDurationMinutes: slotDurationMinutes,
      days: days.map((day) => day.toEntity()).toList(),
    );
  }
}

@JsonSerializable(createToJson: false)
class DoctorScheduleDayDto {
  final String date;
  final List<String> slots;

  const DoctorScheduleDayDto({
    required this.date,
    required this.slots,
  });

  factory DoctorScheduleDayDto.fromJson(Map<String, dynamic> json) =>
      _$DoctorScheduleDayDtoFromJson(json);

  DoctorScheduleDayEntity toEntity() {
    return DoctorScheduleDayEntity(
      date: date,
      slots: slots,
    );
  }
}