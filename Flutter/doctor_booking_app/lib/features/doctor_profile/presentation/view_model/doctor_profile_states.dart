import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';

class DoctorProfileStates {
  final BaseState<DoctorProfileEntity> profileState;

  DoctorProfileStates({
    required this.profileState,
  });
}