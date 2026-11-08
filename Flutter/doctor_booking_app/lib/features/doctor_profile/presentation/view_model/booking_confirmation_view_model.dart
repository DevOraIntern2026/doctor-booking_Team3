import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/use_cases/book_appointment_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/get_insurance_use_case.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';

import 'booking_confirmation_events.dart';
import 'booking_confirmation_states.dart';

@injectable
class BookingConfirmationViewModel extends Cubit<BookingConfirmationStates> {
  final GetInsuranceUseCase _getInsuranceUseCase;
  final BookAppointmentUseCase _bookAppointmentUseCase;

  BookingConfirmationViewModel(
    this._getInsuranceUseCase,
    this._bookAppointmentUseCase,
  ) : super(const BookingConfirmationStates());

  void doIntent(BookingConfirmationEvents event) {
    switch (event) {
      case LoadBookingInsuranceEvent():
        _loadInsurance();
      case ChangePaymentMethodEvent():
        _changePaymentMethod(event.useInsurance);
      case ConfirmBookingEvent():
        _confirmBooking(event);
    }
  }

  Future<void> _loadInsurance() async {
    emit(state.copyWith(isLoadingInsurance: true));

    final response = await _getInsuranceUseCase.call();

    if (isClosed) return;

    switch (response) {
      case SuccessResponse<InsuranceEntity?>():
        final insurance = response.data;
        final hasActive = insurance != null &&
            !insurance.isExpired &&
            (insurance.status == null || insurance.status!.toLowerCase() == 'active');

        emit(
          state.copyWith(
            isLoadingInsurance: false,
            insurance: insurance,
            useInsurance: hasActive,
          ),
        );
      case ErrorResponse<InsuranceEntity?>():
        emit(
          state.copyWith(
            isLoadingInsurance: false,
            insurance: null,
            useInsurance: false,
          ),
        );
    }
  }

  void _changePaymentMethod(bool useInsurance) {
    emit(state.copyWith(useInsurance: useInsurance));
  }

  Future<void> _confirmBooking(ConfirmBookingEvent event) async {
    if (state.bookingStatus == BookingStatus.loading) return;

    emit(
      state.copyWith(
        bookingStatus: BookingStatus.loading,
        errorMessage: null,
      ),
    );

    final response = await _bookAppointmentUseCase.call(
      doctorId: event.doctor.id,
      appointmentDate: event.date,
      appointmentTime: event.time,
      notes: event.notes,
      useInsurance: state.useInsurance,
    );

    if (isClosed) return;

    switch (response) {
      case SuccessResponse<AppointmentEntity>():
        emit(
          state.copyWith(
            bookingStatus: BookingStatus.success,
            bookedAppointment: response.data,
          ),
        );
      case ErrorResponse<AppointmentEntity>():
        emit(
          state.copyWith(
            bookingStatus: BookingStatus.failure,
            errorMessage: response.error.message,
          ),
        );
    }
  }
}
