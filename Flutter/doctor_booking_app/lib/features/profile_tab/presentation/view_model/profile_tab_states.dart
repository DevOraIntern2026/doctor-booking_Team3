import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';

class ProfileTabStates {
  BaseState<void>? logoutState;
  BaseState<UserProfileEntity>? userProfileState;
  ProfileTabStates({this.logoutState,this.userProfileState});
  ProfileTabStates copyWith({
    BaseState<void>? logoutState,
    BaseState<UserProfileEntity>? userProfileState
  }){
    return ProfileTabStates(
      logoutState: logoutState ?? this.logoutState,
      userProfileState: userProfileState ?? this.userProfileState
    );
  }
}