import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_schedule_entity.dart';

class DoctorScheduleStates {
  final BaseState<DoctorScheduleEntity> scheduleState;

  DoctorScheduleStates({
    required this.scheduleState,
  });
}