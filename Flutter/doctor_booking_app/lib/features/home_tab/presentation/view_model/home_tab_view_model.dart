import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_available_doctors_use_case.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_profile_use_case.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_specialities_use_case.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/view_model/home_tab_events.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/view_model/home_tab_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';
@injectable
class HomeTabViewModel extends Cubit<HomeTabStates> {
  final GetAvailableDoctorsUseCase _getAvailableDoctorsUseCase;
  final GetProfileUseCase _getProfileUseCase;
  final GetSpecialitiesUseCase _getSpecialitiesUseCase;
  HomeTabViewModel(
    this._getAvailableDoctorsUseCase,
    this._getProfileUseCase,
    this._getSpecialitiesUseCase) : super(HomeTabStates());
  void doIntent(HomeTabEvents event){
    switch(event){
      
      case GetAvailableDoctorsEvent():
        _getAvailableDoctors();
      case GetProfileEvent():
        _getUserProfile();
      case GetSpecialitiesEvent():
        _getSpecialities();
    }
  }
  Future<void> _getAvailableDoctors()async{
    emit(state.copyWith(
      availableDoctorsState:BaseState<List<DoctorEntity>>(
        isLoading: true,
      )
    ));
    final res=await _getAvailableDoctorsUseCase.call();
    switch(res){
      
      case SuccessResponse<List<DoctorEntity>>():
        emit(state.copyWith(
          availableDoctorsState: BaseState<List<DoctorEntity>>(
            isLoading: false,
            data: res.data
          )
        ));
      case ErrorResponse<List<DoctorEntity>>():
        emit(state.copyWith(
          availableDoctorsState: BaseState<List<DoctorEntity>>(
            isLoading: false,
            errorMessage: res.error.message
          )
        ));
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
  Future<void> _getSpecialities()async{
    emit(state.copyWith(
      specialitiesState: BaseState<List<SpecialityEntity>>(
        isLoading: true
      )
    ));
    final res=await _getSpecialitiesUseCase.call();
    switch(res){
      
      case SuccessResponse<List<SpecialityEntity>>():
        emit(state.copyWith(
          specialitiesState: BaseState<List<SpecialityEntity>>(
            isLoading: false,
            data: res.data
          )
        ));
      case ErrorResponse<List<SpecialityEntity>>():
        emit(state.copyWith(
          specialitiesState: BaseState<List<SpecialityEntity>>(
            isLoading: false,
            errorMessage: res.error.message
          )
        ));
    }
  }
}
