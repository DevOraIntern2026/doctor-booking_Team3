import 'package:doctor_booking_app/features/appointments_tab/presentation/view_model/appointments_tab_states.dart';

sealed class AppointmentsTabEvents{}
class GetFutureAppointmentsEvent extends AppointmentsTabEvents{}
class GetPastAppointmentsEvent extends AppointmentsTabEvents{}
class ChangeAppointmentsTabEvent extends AppointmentsTabEvents{
  final AppointmentTab tab;
  ChangeAppointmentsTabEvent(this.tab);
}