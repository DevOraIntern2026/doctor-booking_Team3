import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_states.dart';
import 'package:flutter/material.dart';

/// الرسالة الخضرا اللي بتظهر فوق صفحة التأمين بعد حفظ أو حذف.
/// (تصميم بس: النص بيتحدد من [InsuranceBanner]).
class InsuranceMessageBanner extends StatelessWidget {
  const InsuranceMessageBanner({super.key, required this.banner});

  final InsuranceBanner banner;

  static const Color _circle = Color(0xFFC9EFCB);
  static const Color _border = Color(0xFFCDEBCF);

  String get _title => switch (banner) {
    InsuranceBanner.saved => 'تم حفظ بيانات التأمين بنجاح!',
    InsuranceBanner.deleted => 'تم حذف التأمين بنجاح!',
  };

  String get _subtitle => switch (banner) {
    InsuranceBanner.saved => 'تم التأكد من بيانات التأمين وحفظها بنجاح',
    InsuranceBanner.deleted => 'تم حذف بيانات التأمين الطبي الخاصة بك',
  };

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: AppColors.lightShadyBgGreenColor,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: _border),
      ),
      child: Row(
        textDirection: TextDirection.rtl,
        children: [
          Container(
            width: 56,
            height: 56,
            decoration: const BoxDecoration(
              color: _circle,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.check_rounded,
              size: 36,
              color: AppColors.successColor,
            ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _title,
                  textDirection: TextDirection.rtl,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: AppColors.blackColor,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  _subtitle,
                  textDirection: TextDirection.rtl,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 12,
                    height: 1.5,
                    color: AppColors.greyColor,
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
