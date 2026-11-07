import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/widgets/insurance_empty_card.dart';
import 'package:flutter/material.dart';

/// كارت "بيانات التأمين" لما المستخدم يكون مسجل تأمين:
/// الحالة والبيانات وزراير التعديل والحذف.
/// (تصميم بس: كل الأحداث بتتبعت بره عن طريق الـ callbacks).
class InsuranceDetailsCard extends StatelessWidget {
  const InsuranceDetailsCard({
    super.key,
    required this.insurance,
    required this.onEdit,
    required this.onDelete,
    required this.onUseInBooking,
    this.isDeleting = false,
  });

  final InsuranceEntity insurance;
  final VoidCallback onEdit;
  final VoidCallback onDelete;
  final VoidCallback onUseInBooking;

  /// أثناء الحذف الزراير بتتقفل.
  final bool isDeleting;

  @override
  Widget build(BuildContext context) {
    final coverage = insurance.coveragePercentage;

    return Container(
      padding: const EdgeInsets.fromLTRB(16, 16, 16, 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.lightGreyColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            textDirection: TextDirection.rtl,
            children: [
              const InsuranceShieldIcon(),
              const SizedBox(width: 12),
              const Expanded(
                child: Text(
                  'بيانات التأمين',
                  textDirection: TextDirection.rtl,
                  style: TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 18,
                    fontWeight: FontWeight.w700,
                    color: AppColors.blackColor,
                  ),
                ),
              ),
              _StatusBadge(insurance: insurance),
            ],
          ),
          const SizedBox(height: 12),
          const Divider(height: 1, color: AppColors.lightGreyColor),
          _InfoRow(label: 'التأمين الذاتى', value: insurance.company),
          _InfoRow(
            label: 'رقم التأمين',
            value: insurance.cardNumber,
            // الأرقام دايمًا LTR حتى في صفحة عربي.
            ltr: true,
          ),
          if (coverage != null)
            _InfoRow(
              label: 'نسبة التغطية',
              value: '${_formatPercent(coverage)}٪ من قيمة الكشف',
            ),
          const SizedBox(height: 16),
          Row(
            textDirection: TextDirection.rtl,
            children: [
              Expanded(
                child: SizedBox(
                  height: 48,
                  child: FilledButton(
                    onPressed: isDeleting ? null : onEdit,
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.blueColor,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                    ),
                    child: const Text(
                      'تعديل بيانات التأمين',
                      style: TextStyle(fontFamily: 'Cairo', fontSize: 13),
                    ),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: SizedBox(
                  height: 48,
                  child: OutlinedButton(
                    onPressed: isDeleting ? null : onDelete,
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.redColor,
                      side: const BorderSide(color: AppColors.redColor),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(10),
                      ),
                    ),
                    child: isDeleting
                        ? const SizedBox(
                            width: 20,
                            height: 20,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.5,
                              color: AppColors.redColor,
                            ),
                          )
                        : const Text(
                            'حذف التأمين',
                            style: TextStyle(fontFamily: 'Cairo', fontSize: 13),
                          ),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Align(
            alignment: AlignmentDirectional.centerStart,
            child: TextButton.icon(
              onPressed: onUseInBooking,
              style: TextButton.styleFrom(
                foregroundColor: AppColors.blueColor,
                padding: const EdgeInsets.symmetric(horizontal: 4),
              ),
              icon: const Text(
                'استخدمه في حجز جديد',
                style: TextStyle(fontFamily: 'Cairo', fontSize: 13),
              ),
              label: const Icon(Icons.arrow_back, size: 20),
            ),
          ),
        ],
      ),
    );
  }

  /// 70 → "70"، و 72.5 → "72.5".
  static String _formatPercent(num value) => value == value.roundToDouble()
      ? value.toStringAsFixed(0)
      : value.toString();
}

class _StatusBadge extends StatelessWidget {
  const _StatusBadge({required this.insurance});

  final InsuranceEntity insurance;

  @override
  Widget build(BuildContext context) {
    final expired = insurance.isExpired;
    final active = !expired && insurance.status?.toLowerCase() == 'active';

    final String label;
    final Color color;
    final Color background;

    if (expired) {
      label = 'منتهي';
      color = AppColors.redColor;
      background = const Color(0xFFFDECEC);
    } else if (active) {
      label = 'نشط';
      color = AppColors.successColor;
      background = AppColors.lightShadyBgGreenColor;
    } else {
      label = insurance.status ?? 'غير نشط';
      color = AppColors.statusTextGreyColor;
      background = AppColors.statusGreyBgColor;
    }

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        textDirection: TextDirection.rtl,
        children: [
          Container(
            width: 6,
            height: 6,
            decoration: BoxDecoration(color: color, shape: BoxShape.circle),
          ),
          const SizedBox(width: 6),
          Text(
            label,
            style: TextStyle(fontFamily: 'Cairo', fontSize: 12, color: color),
          ),
        ],
      ),
    );
  }
}

class _InfoRow extends StatelessWidget {
  const _InfoRow({required this.label, required this.value, this.ltr = false});

  final String label;
  final String value;
  final bool ltr;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(8, 14, 8, 12),
          child: Row(
            textDirection: TextDirection.rtl,
            crossAxisAlignment: CrossAxisAlignment.center,
            children: [
              Text(
                label,
                textDirection: TextDirection.rtl,
                style: const TextStyle(
                  fontFamily: 'Cairo',
                  fontSize: 12,
                  color: AppColors.greyColor,
                ),
              ),
              const SizedBox(width: 16),
              Expanded(
                child: Text(
                  value.isEmpty ? '—' : value,
                  textAlign: TextAlign.left,
                  textDirection: ltr ? TextDirection.ltr : TextDirection.rtl,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 15,
                    fontWeight: FontWeight.w500,
                    color: AppColors.blackColor,
                  ),
                ),
              ),
            ],
          ),
        ),
        const Divider(height: 1, color: AppColors.lightGreyColor),
      ],
    );
  }
}
