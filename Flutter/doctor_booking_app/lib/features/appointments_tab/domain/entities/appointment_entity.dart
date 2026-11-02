import 'package:doctor_booking_app/features/appointments_tab/domain/entities/doctor_entity.dart';

class AppointmentEntity {
  String? id;
  String? bookingReference;
  DateTime? appointmentDate;
  String? appointmentTime;
  String? status;
  dynamic notes;
  DoctorEntity? doctor;
  AppointmentEntity({
    this.id,
    this.bookingReference,
    this.appointmentDate,
    this.appointmentTime,
    this.status,
    this.notes,
    this.doctor,
  });
}