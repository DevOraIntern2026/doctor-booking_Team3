import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_profile_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/add_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/update_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/utils/insurance_validators.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_events.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_states.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:injectable/injectable.dart';

@injectable
class CreateInsuranceViewModel extends Cubit<CreateInsuranceStates> {
  final AddInsuranceUseCase _addInsuranceUseCase;
  final UpdateInsuranceUseCase _updateInsuranceUseCase;
  final GetProfileUseCase _getProfileUseCase;

  CreateInsuranceViewModel(
    this._addInsuranceUseCase,
    this._updateInsuranceUseCase,
    this._getProfileUseCase,
  ) : super(CreateInsuranceStates());

  void doIntent(CreateInsuranceEvents event) {
    switch (event) {
      case InitCreateInsuranceEvent():
        _loadFullName();
      case PrefillInsuranceEvent():
        emit(
          state.copyWith(
            isEditing: true,
            company: event.insurance.company,
            cardNumber: event.insurance.cardNumber,
            birthDate: event.insurance.birthDate,
            expiryDate: event.insurance.expiryDate,
          ),
        );
      case CompanyChangedEvent():
        emit(state.copyWith(company: event.company));
      case BirthDateChangedEvent():
        emit(state.copyWith(birthDate: event.birthDate));
      case CardNumberChangedEvent():
        emit(state.copyWith(cardNumber: event.cardNumber));
      case ExpiryDateChangedEvent():
        emit(state.copyWith(expiryDate: event.expiryDate));
      case SubmitInsuranceEvent():
        _submit();
    }
  }

  /// الاسم للعرض بس، فلو فشل منوقفش الصفحة.
  Future<void> _loadFullName() async {
    final response = await _getProfileUseCase.call();
    if (isClosed) return;

    if (response case SuccessResponse(:final data)) {
      final name = data.fullName?.trim() ?? '';
      if (name.isNotEmpty) emit(state.copyWith(fullName: name));
    }
  }

  Future<void> _submit() async {
    if (state.isSubmitting) return;

    emit(state.copyWith(showErrors: true));
    if (!state.isValid) return;

    emit(
      state.copyWith(submitState: BaseState<InsuranceEntity>(isLoading: true)),
    );

    final request = AddInsuranceRequestEntity(
      company: state.company,
      cardNumber: InsuranceValidators.normalizeCardNumber(state.cardNumber),
      birthDate: state.birthDate!,
      expiryDate: state.expiryDate!,
    );

    // التعديل (PUT) والإضافة (POST) ليهم نفس الـ body ونفس شكل الرد.
    final response = state.isEditing
        ? await _updateInsuranceUseCase.call(request)
        : await _addInsuranceUseCase.call(request);
    if (isClosed) return;

    switch (response) {
      case SuccessResponse<InsuranceEntity>():
        emit(
          state.copyWith(
            submitState: BaseState<InsuranceEntity>(
              isLoading: false,
              data: response.data,
            ),
          ),
        );
      case ErrorResponse<InsuranceEntity>():
        emit(
          state.copyWith(
            submitState: BaseState<InsuranceEntity>(
              isLoading: false,
              errorMessage: response.error.message,
            ),
          ),
        );
    }
  }
}
