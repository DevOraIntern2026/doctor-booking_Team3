import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
enum AppointmentTab { upcoming, past }
class AppointmentsTabStates {
  final AppointmentTab selectedTab;
  BaseState<List<AppointmentEntity>>? futureAppointmentsState;
  BaseState<List<AppointmentEntity>>? pastAppointmentsState;
  AppointmentsTabStates({
    this.selectedTab = AppointmentTab.upcoming,
    this.futureAppointmentsState,
    this.pastAppointmentsState,
  });
  AppointmentsTabStates copyWith({
    BaseState<List<AppointmentEntity>>? futureAppointmentsState,
    BaseState<List<AppointmentEntity>>? pastAppointmentsState,
    AppointmentTab? selectedTab,
  }) {
    return AppointmentsTabStates(
      selectedTab: selectedTab ?? this.selectedTab,
      futureAppointmentsState: futureAppointmentsState ?? this.futureAppointmentsState,
      pastAppointmentsState: pastAppointmentsState ?? this.pastAppointmentsState,
    );
  }
}