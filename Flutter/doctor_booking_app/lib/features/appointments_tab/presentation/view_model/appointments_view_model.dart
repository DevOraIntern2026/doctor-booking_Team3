import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/use_cases/get_future_appointments_use_case.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/use_cases/get_past_appointments_use_case.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/view_model/appointments_tab_events.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/view_model/appointments_tab_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';

@injectable
class AppointmentsViewModel extends Cubit<AppointmentsTabStates> {
  final GetFutureAppointmentsUseCase _getFutureAppointmentsUseCase;
  final GetPastAppointmentsUseCase _getPastAppointmentsUseCase;
  AppointmentsViewModel(
    this._getFutureAppointmentsUseCase,
    this._getPastAppointmentsUseCase,
  ) : super(AppointmentsTabStates());
  void doIntent(AppointmentsTabEvents event) {
    switch (event) {
      case GetFutureAppointmentsEvent():
        _getFutureAppointments();
      case GetPastAppointmentsEvent():
        _getPastAppointments();
      case ChangeAppointmentsTabEvent():
        _changeTab(event.tab);
    }
  }

  Future<void> _getFutureAppointments() async {
    emit(
      state.copyWith(
        futureAppointmentsState: BaseState<List<AppointmentEntity>>(
          isLoading: true,
        ),
      ),
    );
    final res = await _getFutureAppointmentsUseCase.call();
    switch (res) {
      case SuccessResponse<List<AppointmentEntity>>():
        emit(
          state.copyWith(
            futureAppointmentsState: BaseState<List<AppointmentEntity>>(
              isLoading: false,
              data: res.data,
            ),
          ),
        );
      case ErrorResponse<List<AppointmentEntity>>():
        emit(
          state.copyWith(
            futureAppointmentsState: BaseState<List<AppointmentEntity>>(
              isLoading: false,
              errorMessage: res.error.message,
            ),
          ),
        );
    }
  }

  Future<void> _getPastAppointments() async {
    emit(
      state.copyWith(
        pastAppointmentsState: BaseState<List<AppointmentEntity>>(
          isLoading: true,
        ),
      ),
    );
    final res = await _getPastAppointmentsUseCase.call();
    switch (res) {
      case SuccessResponse<List<AppointmentEntity>>():
        emit(
          state.copyWith(
            pastAppointmentsState: BaseState<List<AppointmentEntity>>(
              isLoading: false,
              data: res.data,
            ),
          ),
        );
      case ErrorResponse<List<AppointmentEntity>>():
        emit(
          state.copyWith(
            pastAppointmentsState: BaseState<List<AppointmentEntity>>(
              isLoading: false,
              errorMessage: res.error.message,
            ),
          ),
        );
    }
  }

  void _changeTab(AppointmentTab tab) {
    if (state.selectedTab == tab) return;

    emit(state.copyWith(selectedTab: tab));

    if (tab == AppointmentTab.upcoming &&
        state.futureAppointmentsState == null) {
      _getFutureAppointments();
    } else if (tab == AppointmentTab.past &&
        state.pastAppointmentsState == null) {
      _getPastAppointments();
    }
  }
}
