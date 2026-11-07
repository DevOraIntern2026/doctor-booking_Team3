import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/utils/insurance_validators.dart';

class CreateInsuranceStates {
  final String company;

  /// للعرض بس (جاي من البروفايل) ومش بيتبعت في الـ body.
  final String fullName;
  final DateTime? birthDate;
  final String cardNumber;
  final DateTime? expiryDate;

  /// الأخطاء بتظهر بعد أول ضغطة على "إضافة"، مش من أول ما الصفحة تفتح.
  final bool showErrors;

  /// true لما الصفحة مفتوحة لتعديل تأمين موجود (PUT بدل POST).
  final bool isEditing;

  final BaseState<InsuranceEntity> submitState;

  CreateInsuranceStates({
    this.company = '',
    this.fullName = '',
    this.birthDate,
    this.cardNumber = '',
    this.expiryDate,
    this.showErrors = false,
    this.isEditing = false,
    BaseState<InsuranceEntity>? submitState,
  }) : submitState = submitState ?? BaseState<InsuranceEntity>();

  bool get isSubmitting => submitState.isLoading == true;

  String? get companyError =>
      showErrors ? InsuranceValidators.company(company) : null;

  String? get birthDateError =>
      showErrors ? InsuranceValidators.birthDate(birthDate) : null;

  String? get cardNumberError =>
      showErrors ? InsuranceValidators.cardNumber(cardNumber) : null;

  String? get expiryDateError =>
      showErrors ? InsuranceValidators.expiryDate(expiryDate) : null;

  bool get isValid =>
      InsuranceValidators.company(company) == null &&
      InsuranceValidators.birthDate(birthDate) == null &&
      InsuranceValidators.cardNumber(cardNumber) == null &&
      InsuranceValidators.expiryDate(expiryDate) == null;

  CreateInsuranceStates copyWith({
    String? company,
    String? fullName,
    DateTime? birthDate,
    String? cardNumber,
    DateTime? expiryDate,
    bool? showErrors,
    bool? isEditing,
    BaseState<InsuranceEntity>? submitState,
  }) {
    return CreateInsuranceStates(
      company: company ?? this.company,
      fullName: fullName ?? this.fullName,
      birthDate: birthDate ?? this.birthDate,
      cardNumber: cardNumber ?? this.cardNumber,
      expiryDate: expiryDate ?? this.expiryDate,
      showErrors: showErrors ?? this.showErrors,
      isEditing: isEditing ?? this.isEditing,
      // الـ submitState بيتصفّر مع أي تعديل عشان رسالة خطأ قديمة متتكررش.
      submitState: submitState ?? BaseState<InsuranceEntity>(),
    );
  }
}
