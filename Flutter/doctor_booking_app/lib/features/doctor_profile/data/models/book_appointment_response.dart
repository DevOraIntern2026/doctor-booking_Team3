import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'book_appointment_response.g.dart';

@JsonSerializable()
class BookAppointmentResponse {
  final bool? success;
  final String? message;
  final AppointmentDto? data;

  const BookAppointmentResponse({
    this.success,
    this.message,
    this.data,
  });

  factory BookAppointmentResponse.fromJson(Map<String, dynamic> json) =>
      _$BookAppointmentResponseFromJson(json);

  Map<String, dynamic> toJson() => _$BookAppointmentResponseToJson(this);
}
