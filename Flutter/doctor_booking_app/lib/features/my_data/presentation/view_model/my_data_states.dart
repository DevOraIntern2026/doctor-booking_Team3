import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/upload_avatar_response_entity.dart';

class MyDataStates {
  BaseState<UserProfileEntity>? editProfileState;
  BaseState<UploadAvatarResponseEntity>? uploadAvatarState;
  BaseState<UserProfileEntity>? getProfileState;
  MyDataStates({this.editProfileState,this.uploadAvatarState,this.getProfileState});
  MyDataStates copyWith({BaseState<UserProfileEntity>? editProfileState,BaseState<UploadAvatarResponseEntity>? uploadAvatarState,BaseState<UserProfileEntity>? getProfileState}){
    return MyDataStates(
      editProfileState: editProfileState ?? this.editProfileState,
      uploadAvatarState: uploadAvatarState ?? this.uploadAvatarState,
      getProfileState: getProfileState ?? this.getProfileState
    );
  }
}