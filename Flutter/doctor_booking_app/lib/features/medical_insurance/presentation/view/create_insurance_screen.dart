import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/utils/insurance_companies.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/utils/insurance_validators.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_events.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_states.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_view_model.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/widgets/insurance_form_widgets.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

/// صفحة إضافة تأمين طبي، أو تعديله لو [insurance] اتبعت.
/// كل الـ logic (التحقق والإرسال) في [CreateInsuranceViewModel]؛
/// الصفحة بتعرض الـ state وبتبعت events بس.
/// لما الحفظ ينجح بترجع [InsuranceEntity] (اللي السيرفر رجّعه)
/// للصفحة اللي فتحتها.
class CreateInsuranceScreen extends StatelessWidget {
  const CreateInsuranceScreen({super.key, this.insurance});

  /// التأمين الحالي لو الصفحة مفتوحة للتعديل.
  final InsuranceEntity? insurance;

  @override
  Widget build(BuildContext context) {
    return BlocProvider<CreateInsuranceViewModel>(
      create: (_) {
        final viewModel = getIt<CreateInsuranceViewModel>()
          ..doIntent(InitCreateInsuranceEvent());
        final existing = insurance;
        if (existing != null) {
          viewModel.doIntent(PrefillInsuranceEvent(existing));
        }
        return viewModel;
      },
      child: _CreateInsuranceView(insurance: insurance),
    );
  }
}

class _CreateInsuranceView extends StatefulWidget {
  const _CreateInsuranceView({this.insurance});

  final InsuranceEntity? insurance;

  @override
  State<_CreateInsuranceView> createState() => _CreateInsuranceViewState();
}

class _CreateInsuranceViewState extends State<_CreateInsuranceView> {
  late final TextEditingController _cardNumberController =
      TextEditingController(text: widget.insurance?.cardNumber ?? '');

  @override
  void dispose() {
    _cardNumberController.dispose();
    super.dispose();
  }

  CreateInsuranceViewModel get _viewModel =>
      context.read<CreateInsuranceViewModel>();

  @override
  Widget build(BuildContext context) {
    return BlocConsumer<CreateInsuranceViewModel, CreateInsuranceStates>(
      listenWhen: (previous, current) =>
          previous.submitState != current.submitState,
      listener: _onSubmitStateChanged,
      builder: (context, state) {
        final enabled = !state.isSubmitting;

        return Scaffold(
          backgroundColor: AppColors.whiteColor,
          appBar: AppBar(
            backgroundColor: AppColors.whiteColor,
            surfaceTintColor: Colors.transparent,
            elevation: 0,
            centerTitle: true,
            leading: IconButton(
              icon: const Icon(Icons.arrow_back, color: AppColors.blackColor),
              onPressed: () => Navigator.of(context).maybePop(),
            ),
            title: Text(
              state.isEditing ? 'تعديل التأمين الطبي' : 'إضافة التأمين الطبي',
              style: const TextStyle(
                fontFamily: 'Cairo',
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: AppColors.blackColor,
              ),
            ),
          ),
          body: SafeArea(
            top: false,
            child: ListView(
              padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
              children: [
                _formCard(state, enabled),
                const SizedBox(height: 24),
                _submitButton(state),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _formCard(CreateInsuranceStates state, bool enabled) {
    return Container(
      padding: const EdgeInsets.fromLTRB(16, 20, 16, 4),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.lightGreyColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          InsuranceFormSection(
            label: state.isEditing ? 'التأمين الطبي' : 'إضافة التأمين الطبي',
            error: state.companyError,
            child: InsuranceCompanyField(
              options: insuranceCompanies,
              initialValue: state.company,
              enabled: enabled,
              hasError: state.companyError != null,
              onChanged: (value) =>
                  _viewModel.doIntent(CompanyChangedEvent(value)),
            ),
          ),
          InsuranceFormSection(
            label: 'الاسم بالكامل',
            child: InsuranceTapField(
              hint: 'الاسم من حسابك',
              value: state.fullName,
              onTap: null,
            ),
          ),
          InsuranceFormSection(
            label: 'تاريخ الميلاد',
            error: state.birthDateError,
            child: InsuranceTapField(
              hint: 'أدخل تاريخ الميلاد',
              value: _formatDay(state.birthDate),
              hasError: state.birthDateError != null,
              icon: Icons.calendar_today_outlined,
              onTap: enabled ? () => _pickBirthDate(state.birthDate) : null,
            ),
          ),
          InsuranceFormSection(
            label: 'رقم بطاقة التأمين',
            error: state.cardNumberError,
            child: InsuranceTextField(
              controller: _cardNumberController,
              hint: 'أدخل رقم بطاقة التأمين',
              allowedPattern: RegExp(r'[A-Za-z0-9\- ]'),
              maxLength: InsuranceValidators.maxCardLength,
              enabled: enabled,
              hasError: state.cardNumberError != null,
              onChanged: (value) =>
                  _viewModel.doIntent(CardNumberChangedEvent(value)),
            ),
          ),
          InsuranceFormSection(
            label: 'تاريخ انتهاء التأمين',
            error: state.expiryDateError,
            child: InsuranceTapField(
              hint: 'أدخل تاريخ انتهاء التأمين',
              value: _formatMonth(state.expiryDate),
              hasError: state.expiryDateError != null,
              icon: Icons.calendar_today_outlined,
              onTap: enabled ? () => _pickExpiryDate(state.expiryDate) : null,
            ),
          ),
          InsuranceFormSection(
            label: 'صورة بطاقة التأمين الطبي',
            child: InsuranceUploadBox(onTap: _onUploadTapped),
          ),
        ],
      ),
    );
  }

  Widget _submitButton(CreateInsuranceStates state) {
    return SizedBox(
      height: 52,
      width: double.infinity,
      child: FilledButton(
        onPressed: state.isSubmitting
            ? null
            : () => _viewModel.doIntent(SubmitInsuranceEvent()),
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.blueColor,
          disabledBackgroundColor: AppColors.blueColor.withValues(alpha: 0.6),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
        child: state.isSubmitting
            ? const SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(
                  strokeWidth: 2.5,
                  color: Colors.white,
                ),
              )
            : Text(
                state.isEditing ? 'حفظ التعديلات' : 'إضافة التأمين الطبي',
                style: const TextStyle(
                  fontFamily: 'Cairo',
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                ),
              ),
      ),
    );
  }

  void _onSubmitStateChanged(
    BuildContext context,
    CreateInsuranceStates state,
  ) {
    final submit = state.submitState;
    final messenger = ScaffoldMessenger.of(context);

    if (submit.data != null) {
      // رسالة النجاح بتظهر في صفحة "تأميني الطبي" اللي هنرجعلها.
      Navigator.of(context).pop(submit.data);
    } else if (submit.errorMessage != null) {
      messenger
        ..hideCurrentSnackBar()
        ..showSnackBar(_snackBar(submit.errorMessage!, AppColors.redColor));
    }
  }

  SnackBar _snackBar(String message, Color color) {
    return SnackBar(
      backgroundColor: color,
      content: Text(
        message,
        textDirection: TextDirection.rtl,
        style: const TextStyle(fontFamily: 'Cairo'),
      ),
    );
  }

  Future<void> _pickBirthDate(DateTime? current) async {
    final now = DateTime.now();
    final picked = await showDatePicker(
      context: context,
      initialDate: current ?? DateTime(now.year - 25, now.month, now.day),
      firstDate: DateTime(1900),
      lastDate: now,
      initialEntryMode: DatePickerEntryMode.calendarOnly,
    );
    if (picked == null || !mounted) return;
    _viewModel.doIntent(BirthDateChangedEvent(picked));
  }

  /// تاريخ الانتهاء بيتبعت شهر/سنة بس، فبنبدأ الاختيار من السنة.
  Future<void> _pickExpiryDate(DateTime? current) async {
    final now = DateTime.now();
    final firstDate = DateTime(now.year, now.month);
    final picked = await showDatePicker(
      context: context,
      initialDate: current != null && !current.isBefore(firstDate)
          ? current
          : now,
      firstDate: firstDate,
      lastDate: DateTime(now.year + 30, 12, 31),
      initialDatePickerMode: DatePickerMode.year,
      initialEntryMode: DatePickerEntryMode.calendarOnly,
    );
    if (picked == null || !mounted) return;
    _viewModel.doIntent(ExpiryDateChangedEvent(picked));
  }

  void _onUploadTapped() {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        _snackBar('رفع صورة البطاقة هيتاح قريبًا', AppColors.greyColor),
      );
  }

  String? _formatDay(DateTime? value) {
    if (value == null) return null;
    String two(int v) => v.toString().padLeft(2, '0');
    return '${two(value.day)}/${two(value.month)}/${value.year}';
  }

  String? _formatMonth(DateTime? value) {
    if (value == null) return null;
    return '${value.month.toString().padLeft(2, '0')}/${value.year}';
  }
}
