import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// عناصر فورم التأمين (تصميم بس، من غير أي logic).
abstract class InsuranceFormStyle {
  static const Color fill = Color(0xFFF4F7FB);
  static const Color border = AppColors.lightGreyColor;
  static const Color error = AppColors.redColor;
  static const Color hint = Color(0xFF98A2B3);

  static const TextStyle label = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 16,
    color: AppColors.blackColor,
  );

  // الوزن متحدد صريح عشان ثيم التطبيق بيخلي نص الـ TextField bold.
  static const TextStyle value = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 13,
    fontWeight: FontWeight.w400,
    color: AppColors.blackColor,
  );

  static const TextStyle hintText = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 12,
    fontWeight: FontWeight.w400,
    color: hint,
  );

  static OutlineInputBorder inputBorder(Color color) => OutlineInputBorder(
    borderRadius: BorderRadius.circular(10),
    borderSide: BorderSide(color: color),
  );

  static BoxDecoration box({required bool hasError}) => BoxDecoration(
    color: fill,
    borderRadius: BorderRadius.circular(10),
    border: Border.all(color: hasError ? error : border),
  );
}

/// عنوان الخانة + الخانة + رسالة الخطأ تحتها.
class InsuranceFormSection extends StatelessWidget {
  const InsuranceFormSection({
    super.key,
    required this.label,
    required this.child,
    this.error,
  });

  final String label;
  final Widget child;
  final String? error;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            label,
            textDirection: TextDirection.rtl,
            style: InsuranceFormStyle.label,
          ),
          const SizedBox(height: 8),
          child,
          if (error != null) ...[
            const SizedBox(height: 6),
            Text(
              error!,
              textDirection: TextDirection.rtl,
              style: const TextStyle(
                fontFamily: 'Cairo',
                fontSize: 12,
                color: InsuranceFormStyle.error,
              ),
            ),
          ],
        ],
      ),
    );
  }
}

/// خانة نص عادية (رقم البطاقة).
class InsuranceTextField extends StatelessWidget {
  const InsuranceTextField({
    super.key,
    required this.controller,
    required this.hint,
    required this.onChanged,
    this.hasError = false,
    this.enabled = true,
    this.allowedPattern,
    this.maxLength,
  });

  final TextEditingController controller;
  final String hint;
  final ValueChanged<String> onChanged;
  final bool hasError;
  final bool enabled;

  /// لو متحدد، أي حرف مش مطابق ليه بيتمنع من الكتابة.
  final RegExp? allowedPattern;
  final int? maxLength;

  @override
  Widget build(BuildContext context) {
    final borderColor = hasError
        ? InsuranceFormStyle.error
        : InsuranceFormStyle.border;

    return TextField(
      controller: controller,
      enabled: enabled,
      onChanged: onChanged,
      onTapOutside: (_) => FocusScope.of(context).unfocus(),
      textDirection: TextDirection.rtl,
      keyboardType: TextInputType.text,
      inputFormatters: [
        if (allowedPattern != null)
          FilteringTextInputFormatter.allow(allowedPattern!),
        if (maxLength != null) LengthLimitingTextInputFormatter(maxLength),
      ],
      style: InsuranceFormStyle.value,
      decoration: InputDecoration(
        hintText: hint,
        hintTextDirection: TextDirection.rtl,
        hintStyle: InsuranceFormStyle.hintText,
        filled: true,
        fillColor: InsuranceFormStyle.fill,
        isDense: true,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 14,
          vertical: 15,
        ),
        border: InsuranceFormStyle.inputBorder(borderColor),
        enabledBorder: InsuranceFormStyle.inputBorder(borderColor),
        disabledBorder: InsuranceFormStyle.inputBorder(borderColor),
        focusedBorder: InsuranceFormStyle.inputBorder(
          hasError ? InsuranceFormStyle.error : AppColors.blueColor,
        ),
      ),
    );
  }
}

/// خانة بتفتح اختيار (تاريخ) لما تدوس عليها، ومش بتتكتب.
class InsuranceTapField extends StatelessWidget {
  const InsuranceTapField({
    super.key,
    required this.hint,
    required this.onTap,
    this.value,
    this.hasError = false,
    this.icon,
  });

  final String hint;
  final String? value;
  final VoidCallback? onTap;
  final bool hasError;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    final hasValue = value != null && value!.isNotEmpty;

    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        height: 50,
        padding: const EdgeInsets.symmetric(horizontal: 14),
        decoration: InsuranceFormStyle.box(hasError: hasError),
        child: Row(
          textDirection: TextDirection.rtl,
          children: [
            Expanded(
              child: Text(
                hasValue ? value! : hint,
                textDirection: TextDirection.rtl,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: hasValue
                    ? InsuranceFormStyle.value
                    : InsuranceFormStyle.hintText,
              ),
            ),
            if (icon != null) Icon(icon, size: 20, color: AppColors.greyColor),
          ],
        ),
      ),
    );
  }
}

/// خانة "ابحث عن التأمين": بتكتب وبتطلعلك اقتراحات من [options].
class InsuranceCompanyField extends StatefulWidget {
  const InsuranceCompanyField({
    super.key,
    required this.options,
    required this.initialValue,
    required this.onChanged,
    this.hasError = false,
    this.enabled = true,
  });

  final List<String> options;
  final String initialValue;
  final ValueChanged<String> onChanged;
  final bool hasError;
  final bool enabled;

  @override
  State<InsuranceCompanyField> createState() => _InsuranceCompanyFieldState();
}

class _InsuranceCompanyFieldState extends State<InsuranceCompanyField> {
  late final TextEditingController _controller = TextEditingController(
    text: widget.initialValue,
  );
  final FocusNode _focusNode = FocusNode();

  @override
  void dispose() {
    _controller.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  Iterable<String> _filter(TextEditingValue value) {
    final query = value.text.trim().toLowerCase();
    if (query.isEmpty) return widget.options;
    return widget.options.where(
      (option) => option.toLowerCase().contains(query),
    );
  }

  @override
  Widget build(BuildContext context) {
    final borderColor = widget.hasError
        ? InsuranceFormStyle.error
        : InsuranceFormStyle.border;

    return LayoutBuilder(
      builder: (context, constraints) {
        return RawAutocomplete<String>(
          textEditingController: _controller,
          focusNode: _focusNode,
          optionsBuilder: _filter,
          onSelected: (option) {
            widget.onChanged(option);
            _focusNode.unfocus();
          },
          fieldViewBuilder: (context, controller, focusNode, onSubmitted) {
            return TextField(
              controller: controller,
              focusNode: focusNode,
              enabled: widget.enabled,
              onChanged: widget.onChanged,
              onSubmitted: (_) => onSubmitted(),
              textDirection: TextDirection.rtl,
              style: InsuranceFormStyle.value,
              decoration: InputDecoration(
                hintText: 'ابحث عن التأمين',
                hintTextDirection: TextDirection.rtl,
                hintStyle: InsuranceFormStyle.hintText,
                filled: true,
                fillColor: InsuranceFormStyle.fill,
                isDense: true,
                contentPadding: const EdgeInsets.symmetric(
                  horizontal: 14,
                  vertical: 15,
                ),
                suffixIcon: IconButton(
                  icon: const Icon(
                    Icons.keyboard_arrow_down_rounded,
                    color: AppColors.blackColor,
                  ),
                  onPressed: widget.enabled ? focusNode.requestFocus : null,
                ),
                border: InsuranceFormStyle.inputBorder(borderColor),
                enabledBorder: InsuranceFormStyle.inputBorder(borderColor),
                disabledBorder: InsuranceFormStyle.inputBorder(borderColor),
                focusedBorder: InsuranceFormStyle.inputBorder(
                  widget.hasError
                      ? InsuranceFormStyle.error
                      : AppColors.blueColor,
                ),
              ),
            );
          },
          optionsViewBuilder: (context, onSelected, options) {
            return Align(
              alignment: AlignmentDirectional.topStart,
              child: Material(
                elevation: 4,
                color: Colors.white,
                borderRadius: BorderRadius.circular(10),
                child: ConstrainedBox(
                  constraints: BoxConstraints(
                    maxHeight: 220,
                    maxWidth: constraints.maxWidth,
                  ),
                  child: ListView.builder(
                    padding: const EdgeInsets.symmetric(vertical: 6),
                    shrinkWrap: true,
                    itemCount: options.length,
                    itemBuilder: (context, index) {
                      final option = options.elementAt(index);
                      return InkWell(
                        onTap: () => onSelected(option),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 14,
                            vertical: 10,
                          ),
                          child: Text(
                            option,
                            textDirection: TextDirection.rtl,
                            style: InsuranceFormStyle.value,
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            );
          },
        );
      },
    );
  }
}

/// خانة "أضف ملفات" لصورة البطاقة.
class InsuranceUploadBox extends StatelessWidget {
  const InsuranceUploadBox({super.key, required this.onTap});

  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        height: 84,
        decoration: InsuranceFormStyle.box(hasError: false),
        child: const Row(
          mainAxisAlignment: MainAxisAlignment.center,
          textDirection: TextDirection.rtl,
          children: [
            Icon(Icons.link_rounded, color: AppColors.greyColor, size: 22),
            SizedBox(width: 10),
            Text(
              'أضف ملفات',
              style: TextStyle(
                fontFamily: 'Cairo',
                fontSize: 14,
                color: AppColors.greyColor,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
