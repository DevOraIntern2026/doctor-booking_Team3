import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_schedule_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/use_cases/get_doctor_schedule_use_case.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_schedule_events.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_schedule_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';

@injectable
class DoctorScheduleViewModel extends Cubit<DoctorScheduleStates> {
  final GetDoctorScheduleUseCase _getDoctorScheduleUseCase;

  DoctorScheduleViewModel(this._getDoctorScheduleUseCase)
      : super(
    DoctorScheduleStates(
      scheduleState: BaseState<DoctorScheduleEntity>(),
    ),
  );

  void doIntent(DoctorScheduleEvents event) {
    switch (event) {
      case GetDoctorScheduleEvent():
        _getDoctorSchedule(event.doctorId);
    }
  }

  Future<void> _getDoctorSchedule(String doctorId) async {
    if (state.scheduleState.isLoading == true) return;

    emit(
      DoctorScheduleStates(
        scheduleState: BaseState<DoctorScheduleEntity>(
          isLoading: true,
        ),
      ),
    );

    final response = await _getDoctorScheduleUseCase.call(doctorId);

    if (isClosed) return;

    switch (response) {
      case SuccessResponse<DoctorScheduleEntity>():
        emit(
          DoctorScheduleStates(
            scheduleState: BaseState<DoctorScheduleEntity>(
              isLoading: false,
              data: response.data,
            ),
          ),
        );

      case ErrorResponse<DoctorScheduleEntity>():
        emit(
          DoctorScheduleStates(
            scheduleState: BaseState<DoctorScheduleEntity>(
              isLoading: false,
              errorMessage: response.error.message,
            ),
          ),
        );
    }
  }
}