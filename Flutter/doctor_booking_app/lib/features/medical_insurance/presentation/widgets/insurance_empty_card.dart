import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:flutter/material.dart';

/// الكارت اللي بيظهر لما المستخدم معندوش تأمين متسجل،
/// وفيه زرار "إضافة تأمين طبي".
class InsuranceEmptyCard extends StatelessWidget {
  const InsuranceEmptyCard({super.key, required this.onAdd});

  final VoidCallback onAdd;

  @override
  Widget build(BuildContext context) {
    return Container(
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.lightGreyColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const Padding(
            padding: EdgeInsets.fromLTRB(16, 24, 16, 20),
            child: Row(
              textDirection: TextDirection.rtl,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                InsuranceShieldIcon(),
                SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'التأمين الطبي',
                        textDirection: TextDirection.rtl,
                        style: TextStyle(
                          fontFamily: 'Cairo',
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                          color: AppColors.blackColor,
                        ),
                      ),
                      SizedBox(height: 4),
                      Text(
                        'أضف بيانات التأمين الطبي الخاصة بك لتسهيل استخدامها عند حجز المواعيد.',
                        textDirection: TextDirection.rtl,
                        style: TextStyle(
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
          ),
          const Divider(
            height: 1,
            thickness: 1,
            indent: 16,
            endIndent: 16,
            color: AppColors.lightGreyColor,
          ),
          InkWell(
            onTap: onAdd,
            child: const Padding(
              padding: EdgeInsets.symmetric(horizontal: 16, vertical: 18),
              child: Row(
                textDirection: TextDirection.rtl,
                children: [
                  Icon(Icons.add, size: 24, color: AppColors.blueColor),
                  SizedBox(width: 10),
                  Text(
                    'إضافة تأمين طبي',
                    style: TextStyle(
                      fontFamily: 'Cairo',
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: AppColors.blueColor,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

/// درع جواه قفل جوه دايرة زرقا فاتحة (مستخدم في الكارتين).
class InsuranceShieldIcon extends StatelessWidget {
  const InsuranceShieldIcon({super.key});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 40,
      height: 40,
      decoration: const BoxDecoration(
        color: AppColors.activeBgNavBarColor,
        shape: BoxShape.circle,
      ),
      child: const Stack(
        alignment: Alignment.center,
        children: [
          Icon(Icons.shield_outlined, size: 24, color: AppColors.blueColor),
          Padding(
            padding: EdgeInsets.only(top: 1),
            child: Icon(Icons.lock, size: 9, color: AppColors.blueColor),
          ),
        ],
      ),
    );
  }
}
