import 'dart:io';

import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_profile_use_case.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/edit_profile_request_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/upload_avatar_response_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/use_cases/edit_profile_use_case.dart';
import 'package:doctor_booking_app/features/my_data/domain/use_cases/upload_avatar_use_case.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_events.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';
@injectable
class MyDataViewModel extends Cubit<MyDataStates>{
  final EditProfileUseCase _editProfileUseCase;
  final UploadAvatarUseCase _uploadAvatarUseCase;
  final GetProfileUseCase _getProfileUseCase;
  MyDataViewModel(this._editProfileUseCase,this._uploadAvatarUseCase,this._getProfileUseCase):super(MyDataStates());
  void doIntent(MyDataEvents event){
    switch(event){
      
      case EditProfileEvent():
        _editProfile(event.request);
      case UploadAvatarEvent():
        _uploadAvatar(event.avatar);
      case GetProfileEvent():
        _getProfile();
    }
  }
  Future<void> _editProfile(EditProfileRequestEntity request)async{
    emit(state.copyWith(
      editProfileState: BaseState<UserProfileEntity>(
        isLoading: true
      )
    ));
    final res=await _editProfileUseCase.call(request);
    switch(res){
      
      case SuccessResponse<UserProfileEntity>():
        emit(state.copyWith(
          editProfileState: BaseState<UserProfileEntity>(
            isLoading: false,
            data: res.data
          )
        ));
      case ErrorResponse<UserProfileEntity>():
        emit(state.copyWith(
          editProfileState: BaseState<UserProfileEntity>(
            isLoading: false,
            errorMessage: res.error.message
          )
        ));
    }
  }
  Future<void> _uploadAvatar(File avatar)async{
    emit(state.copyWith(
      uploadAvatarState: BaseState<UploadAvatarResponseEntity>(
        isLoading: true
      )
    ));
    final res=await _uploadAvatarUseCase.call(avatar);
    switch(res){
      
      case SuccessResponse<UploadAvatarResponseEntity>():
        emit(state.copyWith(
          uploadAvatarState: BaseState<UploadAvatarResponseEntity>(
            isLoading: false,
            data: res.data
          )
        ));
        _getProfile();
      case ErrorResponse<UploadAvatarResponseEntity>():
        emit(state.copyWith(
          uploadAvatarState: BaseState<UploadAvatarResponseEntity>(
            isLoading: false,
            errorMessage: res.error.message
          )
        ));
    }
  }
  Future<void> _getProfile()async{
    emit(state.copyWith(
      getProfileState: BaseState<UserProfileEntity>(
        isLoading: true
      )
    ));
    final res=await _getProfileUseCase.call();
    switch(res){
      
      case SuccessResponse<UserProfileEntity>():
        emit(state.copyWith(
          getProfileState: BaseState<UserProfileEntity>(
            isLoading: false,
            data: res.data
          )
        ));
      case ErrorResponse<UserProfileEntity>():
        emit(state.copyWith(
          getProfileState: BaseState<UserProfileEntity>(
            isLoading: false,
            errorMessage: res.error.message
          )
        ));
    }
  }
}