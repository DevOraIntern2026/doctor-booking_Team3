import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/use_cases/get_doctor_profile_use_case.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_profile_events.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_profile_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';

@injectable
class DoctorProfileViewModel extends Cubit<DoctorProfileStates> {
  final GetDoctorProfileUseCase _getDoctorProfileUseCase;

  DoctorProfileViewModel(this._getDoctorProfileUseCase)
      : super(
    DoctorProfileStates(
      profileState: BaseState<DoctorProfileEntity>(),
    ),
  );

  void doIntent(DoctorProfileEvents event) {
    switch (event) {
      case GetDoctorProfileEvent():
        _getDoctorProfile(event.doctorId);
    }
  }

  Future<void> _getDoctorProfile(String doctorId) async {
    if (state.profileState.isLoading == true) return;

    emit(
      DoctorProfileStates(
        profileState: BaseState<DoctorProfileEntity>(
          isLoading: true,
        ),
      ),
    );

    final response = await _getDoctorProfileUseCase.call(doctorId);

    if (isClosed) return;

    switch (response) {
      case SuccessResponse<DoctorProfileEntity>():
        emit(
          DoctorProfileStates(
            profileState: BaseState<DoctorProfileEntity>(
              isLoading: false,
              data: response.data,
            ),
          ),
        );

      case ErrorResponse<DoctorProfileEntity>():
        emit(
          DoctorProfileStates(
            profileState: BaseState<DoctorProfileEntity>(
              isLoading: false,
              errorMessage: response.error.message,
            ),
          ),
        );
    }
  }
}