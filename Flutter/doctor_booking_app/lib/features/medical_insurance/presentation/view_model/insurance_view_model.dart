import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/delete_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/get_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_events.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';

/// منطق صفحة "تأميني الطبي": تحميل التأمين، حذفه، ورسالة النجاح.
@injectable
class InsuranceViewModel extends Cubit<InsuranceStates> {
  final GetInsuranceUseCase _getInsuranceUseCase;
  final DeleteInsuranceUseCase _deleteInsuranceUseCase;

  InsuranceViewModel(this._getInsuranceUseCase, this._deleteInsuranceUseCase)
    : super(InsuranceStates());

  /// مدة ظهور الرسالة الخضرا.
  static const Duration bannerDuration = Duration(seconds: 5);

  /// بيمنع رسالة قديمة إنها تخفي رسالة أحدث منها.
  int _bannerToken = 0;

  void doIntent(InsuranceEvents event) {
    switch (event) {
      case LoadInsuranceEvent():
        _load();
      case DeleteInsuranceEvent():
        _delete();
      case InsuranceSavedEvent():
        _onSaved(event.insurance);
      case DismissBannerEvent():
        _bannerToken++;
        emit(state.copyWith(clearBanner: true));
    }
  }

  Future<void> _load() async {
    emit(state.copyWith(getState: BaseState<InsuranceEntity>(isLoading: true)));

    final response = await _getInsuranceUseCase.call();
    if (isClosed) return;

    switch (response) {
      case SuccessResponse<InsuranceEntity?>():
        emit(
          state.copyWith(
            getState: BaseState<InsuranceEntity>(
              isLoading: false,
              data: response.data,
            ),
          ),
        );
      case ErrorResponse<InsuranceEntity?>():
        emit(
          state.copyWith(
            getState: BaseState<InsuranceEntity>(
              isLoading: false,
              errorMessage: response.error.message,
            ),
          ),
        );
    }
  }

  Future<void> _delete() async {
    if (state.isDeleting || !state.hasInsurance) return;

    emit(state.copyWith(deleteState: BaseState<void>(isLoading: true)));

    final response = await _deleteInsuranceUseCase.call();
    if (isClosed) return;

    switch (response) {
      case SuccessResponse<void>():
        emit(
          state.copyWith(
            // بعد الحذف الصفحة ترجع لكارت "إضافة تأمين طبي".
            getState: BaseState<InsuranceEntity>(isLoading: false),
            deleteState: BaseState<void>(isLoading: false),
          ),
        );
        _showBanner(InsuranceBanner.deleted);
      case ErrorResponse<void>():
        emit(
          state.copyWith(
            deleteState: BaseState<void>(
              isLoading: false,
              errorMessage: response.error.message,
            ),
          ),
        );
    }
  }

  void _onSaved(InsuranceEntity insurance) {
    emit(
      state.copyWith(
        getState: BaseState<InsuranceEntity>(isLoading: false, data: insurance),
      ),
    );
    _showBanner(InsuranceBanner.saved);
  }

  void _showBanner(InsuranceBanner banner) {
    final token = ++_bannerToken;
    emit(state.copyWith(banner: banner));

    Future<void>.delayed(bannerDuration, () {
      if (isClosed || token != _bannerToken) return;
      emit(state.copyWith(clearBanner: true));
    });
  }
}
