import 'package:json_annotation/json_annotation.dart';

part 'book_appointment_request_dto.g.dart';

@JsonSerializable()
class BookAppointmentRequestDto {
  @JsonKey(name: 'doctor_id')
  final String doctorId;

  @JsonKey(name: 'appointment_date')
  final String appointmentDate;

  @JsonKey(name: 'appointment_time')
  final String appointmentTime;

  @JsonKey(name: 'notes')
  final String? notes;

  @JsonKey(name: 'use_insurance')
  final bool useInsurance;

  const BookAppointmentRequestDto({
    required this.doctorId,
    required this.appointmentDate,
    required this.appointmentTime,
    this.notes,
    this.useInsurance = false,
  });

  factory BookAppointmentRequestDto.fromJson(Map<String, dynamic> json) =>
      _$BookAppointmentRequestDtoFromJson(json);

  Map<String, dynamic> toJson() => _$BookAppointmentRequestDtoToJson(this);
}
