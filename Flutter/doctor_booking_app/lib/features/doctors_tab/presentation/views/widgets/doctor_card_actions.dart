import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/core/ui_utils/dialog_utils.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/use_cases/get_doctor_profile_use_case.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/views/screens/booking_details_screen.dart';
import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

/// أزرار كارت الطبيب ("عرض الملف" و"حجز سريع").
/// مستخدمة في شاشة الأطباء والـ home عشان السلوك يبقى واحد.
abstract class DoctorCardActions {
  /// ضغطتين ورا بعض ميفتحوش حجزين.
  static bool _quickBooking = false;

  static void openProfile(BuildContext context, DoctorModel doctor) {
    if (doctor.id.trim().isEmpty) return;
    Navigator.of(
      context,
    ).pushNamed(AppRoutes.doctorProfile, arguments: doctor.id);
  }

  /// حجز سريع = أقرب موعد متاح للدكتور.
  /// لو مفيش موعد (أو الموعد عدّى) بنفتح البروفايل عشان يختار بنفسه.
  /// بنجيب البروفايل الأول لأن ليستة الأطباء مفيهاش عنوان العيادة.
  static Future<void> quickBook(
    BuildContext context,
    DoctorModel doctor,
  ) async {
    if (_quickBooking) return;

    final slot = doctor.nearestAvailableSlot;
    if (slot == null ||
        slot.isBefore(DateTime.now()) ||
        doctor.id.trim().isEmpty) {
      openProfile(context, doctor);
      return;
    }

    _quickBooking = true;
    final l10n = AppLocalizations.of(context)!;
    final navigator = Navigator.of(context, rootNavigator: true);
    _showBlockingLoading(context, l10n.loading);

    final response = await getIt<GetDoctorProfileUseCase>().call(doctor.id);

    // بنقفل الـ loading بالـ navigator اللي مسكناه قبل الطلب،
    // عشان ميتقفلش الشاشة نفسها بالغلط.
    navigator.pop();
    _quickBooking = false;
    if (!context.mounted) return;

    switch (response) {
      case ErrorResponse(:final error):
        DialogUtils.showMessage(
          context: context,
          message: error.message,
          posActionName: l10n.doctor_profile_retry,
          posAction: () => quickBook(context, doctor),
        );
      case SuccessResponse(:final data):
        String twoDigits(int value) => value.toString().padLeft(2, '0');

        Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => BookingDetailsScreen(
              doctor: data,
              date:
                  '${slot.year}-${twoDigits(slot.month)}-${twoDigits(slot.day)}',
              time: '${twoDigits(slot.hour)}:${twoDigits(slot.minute)}',
            ),
          ),
        );
    }
  }

  /// زي `DialogUtils.showLoading` بس زرار الرجوع ميقفلهوش،
  /// عشان منقفلش شاشة غلط لما الطلب يخلص.
  static void _showBlockingLoading(BuildContext context, String text) {
    showDialog<void>(
      context: context,
      barrierDismissible: false,
      useRootNavigator: true,
      builder: (dialogContext) => PopScope(
        canPop: false,
        child: AlertDialog(
          content: Row(
            children: [
              const CircularProgressIndicator(color: AppColors.primaryColor),
              const SizedBox(width: 16),
              Text(text, style: Theme.of(dialogContext).textTheme.bodyLarge),
            ],
          ),
        ),
      ),
    );
  }
}
