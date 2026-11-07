import 'dart:math' as math;

import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:flutter/material.dart';

/// عناصر مشتركة بين شيت الفلترة وشيت الترتيب عشان يبقوا نفس الشكل.
abstract class DoctorsSheetStyle {
  static const Color background = AppColors.whiteColor;
  static const Color card = Colors.white;
  static const Color divider = Color(0xFFEDF0F4);
  static const Color muted = Color(0xFFCBD5E1);

  static const TextStyle sectionTitle = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 12,
    fontWeight: FontWeight.w500,
    color: AppColors.greyColor,
  );

  static const TextStyle option = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 14,
    color: AppColors.blackColor,
  );

  static const TextStyle button = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 13,
    fontWeight: FontWeight.w600,
  );
}

/// الإطار الخارجي للشيت: خلفية فاتحة + عنوان + زرار قفل.
class DoctorsSheetFrame extends StatelessWidget {
  const DoctorsSheetFrame({
    super.key,
    required this.title,
    required this.child,
  });

  final String title;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final media = MediaQuery.of(context);
    final keyboard = media.viewInsets.bottom;
    final height = math.min(
      media.size.height * 0.75,
      media.size.height - keyboard - media.padding.top - 16,
    );

    return Padding(
      padding: EdgeInsets.only(bottom: keyboard),
      child: Container(
        height: height,
        decoration: const BoxDecoration(
          color: DoctorsSheetStyle.background,
          borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
        ),
        child: SafeArea(
          top: false,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 18, 16, 16),
                child: Row(
                  textDirection: TextDirection.rtl,
                  children: [
                    Expanded(
                      child: Text(
                        title,
                        style: const TextStyle(
                          fontFamily: 'Cairo',
                          fontSize: 18,
                          fontWeight: FontWeight.bold,
                          color: AppColors.blackColor,
                        ),
                      ),
                    ),
                    InkWell(
                      onTap: () => Navigator.of(context).pop(),
                      borderRadius: BorderRadius.circular(6),
                      child: Container(
                        width: 22,
                        height: 22,
                        decoration: BoxDecoration(
                          border: Border.all(
                            color: AppColors.blackColor,
                            width: 1.5,
                          ),
                          borderRadius: BorderRadius.circular(6),
                        ),
                        child: const Icon(
                          Icons.close_rounded,
                          size: 15,
                          color: AppColors.blackColor,
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              Expanded(child: child),
            ],
          ),
        ),
      ),
    );
  }
}

/// كارت أبيض للأقسام جوه الشيت.
class DoctorsSheetCard extends StatelessWidget {
  const DoctorsSheetCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.symmetric(horizontal: 12),
  });

  final Widget child;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 12),
      padding: padding,
      decoration: BoxDecoration(
        color: DoctorsSheetStyle.card,
        borderRadius: BorderRadius.circular(8),
      ),
      child: child,
    );
  }
}

/// عنوان القسم الرمادي + خط تحته.
class DoctorsSheetSectionTitle extends StatelessWidget {
  const DoctorsSheetSectionTitle({
    super.key,
    required this.title,
    this.trailing,
    this.onTap,
    this.showDivider = true,
  });

  final String title;
  final Widget? trailing;
  final VoidCallback? onTap;
  final bool showDivider;

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        InkWell(
          onTap: onTap,
          child: SizedBox(
            height: 44,
            child: Row(
              textDirection: TextDirection.rtl,
              children: [
                Expanded(
                  child: Text(
                    title,
                    textDirection: TextDirection.rtl,
                    style: DoctorsSheetStyle.sectionTitle,
                  ),
                ),
                ?trailing,
              ],
            ),
          ),
        ),
        if (showDivider)
          const Divider(height: 1, color: DoctorsSheetStyle.divider),
      ],
    );
  }
}

/// صف اختيار: الدايرة/المربع على اليمين والكلام جنبه.
class DoctorsSheetOptionRow extends StatelessWidget {
  const DoctorsSheetOptionRow({
    super.key,
    required this.label,
    required this.selected,
    required this.onTap,
    this.isCheckbox = false,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;
  final bool isCheckbox;

  @override
  Widget build(BuildContext context) {
    final indicator = isCheckbox
        ? DoctorsSheetCheckbox(selected: selected)
        : DoctorsSheetRadio(selected: selected);

    return InkWell(
      onTap: onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: Row(
          textDirection: TextDirection.rtl,
          children: isCheckbox
              ? [
                  // في الـ checkbox الكلام يمين والمربع شمال (زي الديزاين).
                  Expanded(child: _label()),
                  const SizedBox(width: 8),
                  indicator,
                ]
              : [
                  indicator,
                  const SizedBox(width: 8),
                  Expanded(child: _label()),
                ],
        ),
      ),
    );
  }

  Widget _label() {
    return Text(
      label,
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
      textDirection: TextDirection.rtl,
      style: DoctorsSheetStyle.option,
    );
  }
}

class DoctorsSheetRadio extends StatelessWidget {
  const DoctorsSheetRadio({super.key, required this.selected});

  final bool selected;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 150),
      width: 20,
      height: 20,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: selected ? AppColors.blueColor : Colors.white,
        border: Border.all(
          color: selected ? AppColors.blueColor : DoctorsSheetStyle.muted,
          width: 1.2,
        ),
      ),
    );
  }
}

class DoctorsSheetCheckbox extends StatelessWidget {
  const DoctorsSheetCheckbox({super.key, required this.selected});

  final bool selected;

  @override
  Widget build(BuildContext context) {
    return AnimatedContainer(
      duration: const Duration(milliseconds: 150),
      width: 20,
      height: 20,
      decoration: BoxDecoration(
        color: selected ? AppColors.blueColor : Colors.white,
        borderRadius: BorderRadius.circular(4),
        border: Border.all(
          color: selected ? AppColors.blueColor : DoctorsSheetStyle.muted,
          width: 1.2,
        ),
      ),
    );
  }
}
