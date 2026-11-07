import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_events.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_states.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_view_model.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/widgets/insurance_banner.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/widgets/insurance_details_card.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/widgets/insurance_empty_card.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

/// صفحة "تأميني الطبي":
/// - مفيش تأمين: كارت "إضافة تأمين طبي".
/// - فيه تأمين: كارت "بيانات التأمين" (تعديل / حذف).
/// - بعد الحفظ أو الحذف: رسالة خضرا فوق الصفحة.
/// كل الـ logic في [InsuranceViewModel]؛ الصفحة بتعرض الـ state بس.
class InsuranceScreen extends StatelessWidget {
  const InsuranceScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return BlocProvider<InsuranceViewModel>(
      create: (_) =>
          getIt<InsuranceViewModel>()..doIntent(LoadInsuranceEvent()),
      child: const _InsuranceView(),
    );
  }
}

class _InsuranceView extends StatelessWidget {
  const _InsuranceView();

  @override
  Widget build(BuildContext context) {
    return BlocConsumer<InsuranceViewModel, InsuranceStates>(
      // الحذف لما يفشل بس؛ نجاحه بيبان في الرسالة الخضرا.
      listenWhen: (previous, current) =>
          previous.deleteState != current.deleteState,
      listener: (context, state) {
        final error = state.deleteState.errorMessage;
        if (error == null) return;
        ScaffoldMessenger.of(context)
          ..hideCurrentSnackBar()
          ..showSnackBar(
            SnackBar(
              backgroundColor: AppColors.redColor,
              content: Text(
                error,
                textDirection: TextDirection.rtl,
                style: const TextStyle(fontFamily: 'Cairo'),
              ),
            ),
          );
      },
      builder: (context, state) {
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
            title: const Text(
              'تأميني الطبي',
              style: TextStyle(
                fontFamily: 'Cairo',
                fontSize: 18,
                fontWeight: FontWeight.w600,
                color: AppColors.blackColor,
              ),
            ),
          ),
          body: SafeArea(top: false, child: _body(context, state)),
        );
      },
    );
  }

  Widget _body(BuildContext context, InsuranceStates state) {
    if (state.isLoading && !state.hasInsurance) {
      return const Center(child: CircularProgressIndicator());
    }

    if (state.hasError) {
      return _LoadError(
        message: state.getState.errorMessage!,
        onRetry: () =>
            context.read<InsuranceViewModel>().doIntent(LoadInsuranceEvent()),
      );
    }

    final insurance = state.insurance;

    return RefreshIndicator(
      onRefresh: () async =>
          context.read<InsuranceViewModel>().doIntent(LoadInsuranceEvent()),
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 24),
        children: [
          AnimatedSize(
            duration: const Duration(milliseconds: 250),
            alignment: Alignment.topCenter,
            child: state.banner == null
                ? const SizedBox(width: double.infinity)
                : Padding(
                    padding: const EdgeInsets.only(bottom: 16),
                    child: InsuranceMessageBanner(banner: state.banner!),
                  ),
          ),
          if (insurance == null)
            InsuranceEmptyCard(onAdd: () => _openForm(context))
          else
            InsuranceDetailsCard(
              insurance: insurance,
              isDeleting: state.isDeleting,
              onEdit: () => _openForm(context, existing: insurance),
              onDelete: () => _confirmDelete(context),
              onUseInBooking: () =>
                  Navigator.of(context).pushNamed(AppRoutes.doctors),
            ),
        ],
      ),
    );
  }

  /// بيفتح صفحة الإضافة (أو التعديل لو [existing] موجود)،
  /// ولما ترجع بتأمين متحفوظ بنعرضه ومعاه الرسالة الخضرا.
  Future<void> _openForm(
    BuildContext context, {
    InsuranceEntity? existing,
  }) async {
    final viewModel = context.read<InsuranceViewModel>();
    final saved = await Navigator.of(context).pushNamed<InsuranceEntity>(
      AppRoutes.createInsurance,
      arguments: existing,
    );

    if (saved != null) viewModel.doIntent(InsuranceSavedEvent(saved));
  }

  Future<void> _confirmDelete(BuildContext context) async {
    final viewModel = context.read<InsuranceViewModel>();
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        backgroundColor: Colors.white,
        surfaceTintColor: Colors.transparent,
        title: const Text(
          'حذف التأمين',
          textDirection: TextDirection.rtl,
          style: TextStyle(fontFamily: 'Cairo', fontWeight: FontWeight.w700),
        ),
        content: const Text(
          'هل أنت متأكد إنك عايز تحذف بيانات التأمين الطبي؟ مش هتقدر ترجعها تاني.',
          textDirection: TextDirection.rtl,
          style: TextStyle(fontFamily: 'Cairo', height: 1.5),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: const Text('إلغاء', style: TextStyle(fontFamily: 'Cairo')),
          ),
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            style: TextButton.styleFrom(foregroundColor: AppColors.redColor),
            child: const Text('حذف', style: TextStyle(fontFamily: 'Cairo')),
          ),
        ],
      ),
    );

    if (confirmed == true) viewModel.doIntent(DeleteInsuranceEvent());
  }
}

class _LoadError extends StatelessWidget {
  const _LoadError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: onRetry,
              child: const Text(
                'إعادة المحاولة',
                style: TextStyle(fontFamily: 'Cairo'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
