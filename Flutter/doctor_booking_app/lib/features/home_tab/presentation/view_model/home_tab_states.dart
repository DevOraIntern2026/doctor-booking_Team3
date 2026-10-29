import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';

class HomeTabStates {
  BaseState<List<DoctorEntity>>? availableDoctorsState;
  BaseState<UserProfileEntity>? userProfileState;
  BaseState<List<SpecialityEntity>>? specialitiesState;
  HomeTabStates({
    this.availableDoctorsState,
    this.userProfileState,
    this.specialitiesState,
  });
  HomeTabStates copyWith({
    BaseState<List<DoctorEntity>>? availableDoctorsState,
    BaseState<UserProfileEntity>? userProfileState,
    BaseState<List<SpecialityEntity>>? specialitiesState,
  }) {
    return HomeTabStates(
      availableDoctorsState:availableDoctorsState ?? this.availableDoctorsState,
      userProfileState: userProfileState ?? this.userProfileState,
      specialitiesState: specialitiesState ?? this.specialitiesState,
    );
  }
}
