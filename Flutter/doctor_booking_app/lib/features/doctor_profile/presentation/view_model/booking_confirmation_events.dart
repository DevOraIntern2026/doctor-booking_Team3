import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';

sealed class BookingConfirmationEvents {}

class LoadBookingInsuranceEvent extends BookingConfirmationEvents {}

class ChangePaymentMethodEvent extends BookingConfirmationEvents {
  final bool useInsurance;
  ChangePaymentMethodEvent({required this.useInsurance});
}

class ConfirmBookingEvent extends BookingConfirmationEvents {
  final DoctorProfileEntity doctor;
  final String date;
  final String time;
  final String? notes;

  ConfirmBookingEvent({
    required this.doctor,
    required this.date,
    required this.time,
    this.notes,
  });
}
