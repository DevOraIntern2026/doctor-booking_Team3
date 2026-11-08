import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';

enum BookingStatus { initial, loading, success, failure }

class BookingConfirmationStates {
  final InsuranceEntity? insurance;
  final bool isLoadingInsurance;
  final bool useInsurance;
  final BookingStatus bookingStatus;
  final String? errorMessage;
  final AppointmentEntity? bookedAppointment;

  const BookingConfirmationStates({
    this.insurance,
    this.isLoadingInsurance = false,
    this.useInsurance = false,
    this.bookingStatus = BookingStatus.initial,
    this.errorMessage,
    this.bookedAppointment,
  });

  bool get hasActiveInsurance =>
      insurance != null &&
      !insurance!.isExpired &&
      (insurance!.status == null || insurance!.status!.toLowerCase() == 'active');

  num calculateDiscount(num fee) {
    if (!useInsurance || !hasActiveInsurance) return 0;
    final pct = insurance?.coveragePercentage ?? 0;
    return (fee * pct) / 100;
  }

  num calculateFinalFee(num fee) {
    final discount = calculateDiscount(fee);
    return fee - discount;
  }

  BookingConfirmationStates copyWith({
    InsuranceEntity? insurance,
    bool? isLoadingInsurance,
    bool? useInsurance,
    BookingStatus? bookingStatus,
    String? errorMessage,
    AppointmentEntity? bookedAppointment,
  }) {
    return BookingConfirmationStates(
      insurance: insurance ?? this.insurance,
      isLoadingInsurance: isLoadingInsurance ?? this.isLoadingInsurance,
      useInsurance: useInsurance ?? this.useInsurance,
      bookingStatus: bookingStatus ?? this.bookingStatus,
      errorMessage: errorMessage,
      bookedAppointment: bookedAppointment ?? this.bookedAppointment,
    );
  }
}
