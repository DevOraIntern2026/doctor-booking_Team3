import 'package:doctor_booking_app/l10n/app_localizations.dart';

/// قواعد التحقق من فورم "بياناتي".
/// كل function بترجع رسالة الخطأ، أو null لو القيمة سليمة.
abstract class MyDataValidators {
  static String? fullName(String? value, AppLocalizations l10n) {
    final text = value?.trim() ?? '';
    if (text.isEmpty) return l10n.required_field;
    if (text.length < 3) return l10n.invalid_full_name;
    return null;
  }

  static String? email(String? value, AppLocalizations l10n) {
    final text = value?.trim() ?? '';
    if (text.isEmpty) return l10n.required_field;
    if (!RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch(text)) {
      return l10n.invalid_email;
    }
    return null;
  }

  /// الموبايل اختياري، بس لو اتكتب لازم يكون رقم مصري صحيح (01xxxxxxxxx).
  static String? phone(String? value, AppLocalizations l10n) {
    final text = value?.trim() ?? '';
    if (text.isEmpty) return null;
    if (!RegExp(r'^01[0125]\d{8}$').hasMatch(text)) return l10n.invalid_phone;
    return null;
  }
}
