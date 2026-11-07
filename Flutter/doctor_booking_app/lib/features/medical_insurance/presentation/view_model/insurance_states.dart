import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';

/// الرسالة الخضرا اللي بتظهر فوق الصفحة بعد حفظ أو حذف.
enum InsuranceBanner { saved, deleted }

class InsuranceStates {
  /// `data == null` مع `isLoading == false` ومن غير error = مفيش تأمين متسجل.
  final BaseState<InsuranceEntity> getState;
  final BaseState<void> deleteState;
  final InsuranceBanner? banner;

  InsuranceStates({
    BaseState<InsuranceEntity>? getState,
    BaseState<void>? deleteState,
    this.banner,
  }) : getState = getState ?? BaseState<InsuranceEntity>(isLoading: true),
       deleteState = deleteState ?? BaseState<void>();

  InsuranceEntity? get insurance => getState.data;

  bool get isLoading => getState.isLoading == true;

  bool get isDeleting => deleteState.isLoading == true;

  bool get hasError => getState.errorMessage != null;

  bool get hasInsurance => insurance != null;

  InsuranceStates copyWith({
    BaseState<InsuranceEntity>? getState,
    BaseState<void>? deleteState,
    InsuranceBanner? banner,
    bool clearBanner = false,
  }) {
    return InsuranceStates(
      getState: getState ?? this.getState,
      deleteState: deleteState ?? this.deleteState,
      banner: clearBanner ? null : (banner ?? this.banner),
    );
  }
}
