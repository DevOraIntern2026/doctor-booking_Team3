import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class BookingStepIndicator extends StatelessWidget {
  /// 1: تفاصيل الحجز, 2: مراجعه, 3: تأكيد
  final int currentStep;

  const BookingStepIndicator({
    super.key,
    required this.currentStep,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    final steps = [
      _StepInfo(number: 1, label: l10n.booking_step_details),
      _StepInfo(number: 2, label: l10n.booking_step_review),
      _StepInfo(number: 3, label: l10n.booking_step_confirm),
    ];

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          for (int i = 0; i < steps.length; i++) ...[
            _buildStepItem(context, steps[i]),
            if (i < steps.length - 1)
              Expanded(
                child: Container(
                  margin: const EdgeInsets.only(top: 14),
                  height: 2,
                  color: currentStep > i + 1
                      ? AppColors.blueColor
                      : (currentStep == i + 1 && i == 0 && currentStep >= 2
                          ? AppColors.blueColor
                          : const Color(0xFFD9E2EC)),
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _buildStepItem(BuildContext context, _StepInfo step) {
    final isActive = currentStep >= step.number;
    final circleColor = isActive ? AppColors.blueColor : const Color(0xFFB0B7C3);
    final textColor = isActive ? AppColors.blueColor : AppColors.greyColor;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 28,
          height: 28,
          decoration: BoxDecoration(
            color: circleColor,
            shape: BoxShape.circle,
          ),
          alignment: Alignment.center,
          child: Text(
            '${step.number}',
            style: const TextStyle(
              color: Colors.white,
              fontWeight: FontWeight.bold,
              fontSize: 14,
            ),
          ),
        ),
        const SizedBox(height: 6),
        Text(
          step.label,
          style: TextStyle(
            color: textColor,
            fontSize: 13,
            fontWeight: isActive ? FontWeight.bold : FontWeight.normal,
          ),
        ),
      ],
    );
  }
}

class _StepInfo {
  final int number;
  final String label;

  const _StepInfo({required this.number, required this.label});
}
