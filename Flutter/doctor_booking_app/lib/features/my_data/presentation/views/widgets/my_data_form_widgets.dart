import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// عناصر فورم "بياناتي" (تصميم بس، من غير logic).

OutlineInputBorder _border(Color color) => OutlineInputBorder(
  borderRadius: BorderRadius.circular(12),
  borderSide: BorderSide(color: color),
);

InputDecoration _decoration({required IconData icon, String? hint}) {
  return InputDecoration(
    hintText: hint,
    hintStyle: const TextStyle(
      fontSize: 13,
      fontWeight: FontWeight.w400,
      color: Color(0xFF98A2B3),
    ),
    prefixIcon: Icon(icon, size: 20, color: AppColors.greyColor),
    filled: true,
    fillColor: Colors.white,
    isDense: true,
    contentPadding: const EdgeInsets.symmetric(horizontal: 12, vertical: 15),
    border: _border(AppColors.lightGreyColor),
    enabledBorder: _border(AppColors.lightGreyColor),
    disabledBorder: _border(AppColors.lightGreyColor),
    focusedBorder: _border(AppColors.blueColor),
    errorBorder: _border(AppColors.redColor),
    focusedErrorBorder: _border(AppColors.redColor),
  );
}

const TextStyle _valueStyle = TextStyle(
  fontSize: 14,
  fontWeight: FontWeight.w400,
  color: AppColors.blackColor,
);

/// عنوان الخانة وتحته الخانة.
class MyDataField extends StatelessWidget {
  const MyDataField({super.key, required this.label, required this.child});

  final String label;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 14),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            label,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              fontWeight: FontWeight.w400,
              color: AppColors.blackColor,
            ),
          ),
          const SizedBox(height: 8),
          child,
        ],
      ),
    );
  }
}

class MyDataTextField extends StatelessWidget {
  const MyDataTextField({
    super.key,
    required this.controller,
    required this.icon,
    this.hint,
    this.validator,
    this.enabled = true,
    this.keyboardType,
    this.textDirection,
    this.inputFormatters,
  });

  final TextEditingController controller;
  final IconData icon;
  final String? hint;
  final FormFieldValidator<String>? validator;
  final bool enabled;
  final TextInputType? keyboardType;

  /// للإيميل والموبايل: الكتابة LTR حتى لو الصفحة عربي.
  final TextDirection? textDirection;
  final List<TextInputFormatter>? inputFormatters;

  @override
  Widget build(BuildContext context) {
    return TextFormField(
      controller: controller,
      enabled: enabled,
      validator: validator,
      keyboardType: keyboardType,
      textDirection: textDirection,
      textAlign: TextAlign.right,
      inputFormatters: inputFormatters,
      autovalidateMode: AutovalidateMode.onUserInteraction,
      onTapOutside: (_) => FocusScope.of(context).unfocus(),
      style: _valueStyle,
      decoration: _decoration(icon: icon, hint: hint),
    );
  }
}

/// قايمة اختيار. [items]: القيمة اللي بتتبعت للـ API → النص اللي بيظهر.
class MyDataDropdown extends StatelessWidget {
  const MyDataDropdown({
    super.key,
    required this.icon,
    required this.items,
    required this.onChanged,
    this.value,
    this.hint,
    this.enabled = true,
  });

  final IconData icon;
  final Map<String, String> items;
  final String? value;
  final String? hint;
  final bool enabled;
  final ValueChanged<String?> onChanged;

  @override
  Widget build(BuildContext context) {
    return DropdownButtonFormField<String>(
      // لو القيمة مش في الليستة نعرض الـ hint بدل ما يحصل assertion error.
      initialValue: items.containsKey(value) ? value : null,
      isExpanded: true,
      icon: const Icon(
        Icons.keyboard_arrow_down_rounded,
        color: AppColors.blackColor,
      ),
      menuMaxHeight: 320,
      borderRadius: BorderRadius.circular(12),
      dropdownColor: Colors.white,
      style: _valueStyle,
      decoration: _decoration(icon: icon, hint: hint),
      onChanged: enabled ? onChanged : null,
      items: items.entries
          .map(
            (entry) => DropdownMenuItem<String>(
              value: entry.key,
              child: Text(entry.value, overflow: TextOverflow.ellipsis),
            ),
          )
          .toList(),
    );
  }
}

/// صورة البروفايل وعليها زرار الكاميرا تحت على الشمال.
class MyDataAvatar extends StatelessWidget {
  const MyDataAvatar({
    super.key,
    required this.avatarUrl,
    required this.radius,
    required this.onCameraTap,
    this.uploading = false,
  });

  final String? avatarUrl;
  final double radius;
  final VoidCallback? onCameraTap;
  final bool uploading;

  @override
  Widget build(BuildContext context) {
    final hasAvatar = avatarUrl != null && avatarUrl!.isNotEmpty;

    return SizedBox(
      width: radius * 2,
      height: radius * 2,
      child: Stack(
        children: [
          CircleAvatar(
            radius: radius,
            backgroundColor: AppColors.activeBgNavBarColor,
            backgroundImage: hasAvatar ? NetworkImage(avatarUrl!) : null,
            child: hasAvatar
                ? null
                : Icon(
                    Icons.person_outline,
                    color: AppColors.blueColor,
                    size: radius * 1.1,
                  ),
          ),
          if (uploading)
            Positioned.fill(
              child: Container(
                decoration: const BoxDecoration(
                  color: Color(0x66FFFFFF),
                  shape: BoxShape.circle,
                ),
                alignment: Alignment.center,
                child: const CircularProgressIndicator(),
              ),
            ),
          PositionedDirectional(
            bottom: 0,
            end: 0,
            child: Material(
              color: Colors.white,
              shape: const CircleBorder(
                side: BorderSide(color: AppColors.lightGreyColor),
              ),
              child: InkWell(
                customBorder: const CircleBorder(),
                onTap: uploading ? null : onCameraTap,
                child: Padding(
                  padding: EdgeInsets.all(radius * 0.18),
                  child: Icon(
                    Icons.camera_alt_outlined,
                    color: AppColors.blueColor,
                    size: radius * 0.32,
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
