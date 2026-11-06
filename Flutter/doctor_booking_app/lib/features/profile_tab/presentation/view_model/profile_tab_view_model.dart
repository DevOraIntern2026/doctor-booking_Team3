import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_profile_use_case.dart';
import 'package:doctor_booking_app/features/profile_tab/domain/use_cases/logout_use_case.dart';
import 'package:doctor_booking_app/features/profile_tab/presentation/view_model/profile_tab_events.dart';
import 'package:doctor_booking_app/features/profile_tab/presentation/view_model/profile_tab_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';
@injectable
class ProfileTabViewModel extends Cubit<ProfileTabStates>{
  final LogoutUseCase _logoutUseCase;
  final GetProfileUseCase _getProfileUseCase;
  ProfileTabViewModel(this._logoutUseCase,this._getProfileUseCase):super(ProfileTabStates());
  void doIntent(ProfileTabEvents event){
    switch(event){
      
      case LogoutEvent():
        _logout();
      case GetProfileEvent():
        _getUserProfile();
    }
  }
  Future<void> _getUserProfile()async{
    emit(state.copyWith(
      userProfileState: BaseState<UserProfileEntity>(
        isLoading: true
      )
    ));
    final res=await _getProfileUseCase.call();
    switch(res){
      
      case SuccessResponse<UserProfileEntity>():
        emit(state.copyWith(
          userProfileState: BaseState<UserProfileEntity>(
            isLoading: false,
            data: res.data
          )
        ));
      case ErrorResponse<UserProfileEntity>():
        emit(state.copyWith(
          userProfileState: BaseState<UserProfileEntity>(
            isLoading: false,
            errorMessage: res.error.message
          )
        ));
    }
  }
  Future<void> _logout() async {
    emit(state.copyWith(logoutState: BaseState(isLoading: true)));
    
    final res = await _logoutUseCase.call();
    
    switch (res) {
      case SuccessResponse<void>():
        emit(state.copyWith(logoutState: BaseState(isLoading: false, data: null)));
      case ErrorResponse<void>():
        emit(state.copyWith(logoutState: BaseState(isLoading: false, errorMessage: res.error.message)));
    }
  }
}