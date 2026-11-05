import 'package:doctor_booking_app/features/appointments_tab/data/models/doctor_dto.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'appointment_dto.g.dart';

@JsonSerializable()
class AppointmentDto {
    @JsonKey(name: "id")
    String? id;
    @JsonKey(name: "booking_reference")
    String? bookingReference;
    @JsonKey(name: "appointment_date")
    DateTime? appointmentDate;
    @JsonKey(name: "appointment_time")
    String? appointmentTime;
    @JsonKey(name: "status")
    String? status;
    @JsonKey(name: "notes")
    dynamic notes;
    @JsonKey(name: "doctor")
    DoctorDto? doctor;

    AppointmentDto({
        this.id,
        this.bookingReference,
        this.appointmentDate,
        this.appointmentTime,
        this.status,
        this.notes,
        this.doctor,
    });

    factory AppointmentDto.fromJson(Map<String, dynamic> json) => _$AppointmentDtoFromJson(json);

    Map<String, dynamic> toJson() => _$AppointmentDtoToJson(this);
    AppointmentEntity toEntity() {
      return AppointmentEntity(
        id: id,
        bookingReference: bookingReference,
        appointmentDate: appointmentDate,
        appointmentTime: appointmentTime,
        status: status,
        notes: notes,
        doctor: doctor?.toEntity(),
      );
    }
}