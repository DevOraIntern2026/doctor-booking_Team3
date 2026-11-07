/// قواعد التحقق من فورم إضافة التأمين.
/// كل function بترجع رسالة الخطأ، أو null لو القيمة سليمة.
abstract class InsuranceValidators {
  static const int minCardLength = 6;
  static const int maxCardLength = 20;

  static String? company(String value) {
    if (value.trim().isEmpty) return 'يرجى ادخال إضافة التأمين الطبي';
    return null;
  }

  static String? birthDate(DateTime? value, {DateTime? now}) {
    if (value == null) return 'يرجى ادخال تاريخ الميلاد';
    final today = _dateOnly(now ?? DateTime.now());
    if (value.isAfter(today)) return 'تاريخ الميلاد مينفعش يكون في المستقبل';
    return null;
  }

  static String? cardNumber(String value) {
    final normalized = normalizeCardNumber(value);
    if (normalized.isEmpty) return 'يرجى ادخال رقم بطاقة التأمين';
    // أرقام وحروف إنجليزي وشرطة (زي INS-12345678) لأن أرقام بعض الشركات فيها حروف.
    if (!RegExp(r'^[A-Za-z0-9-]+$').hasMatch(normalized)) {
      return 'رقم البطاقة لازم يكون أرقام وحروف إنجليزي بس';
    }
    if (normalized.length < minCardLength ||
        normalized.length > maxCardLength) {
      return 'رقم البطاقة لازم يكون من $minCardLength لـ $maxCardLength خانة';
    }
    return null;
  }

  /// التأمين لازم يكون لسه ساري (الشهر الحالي أو بعده).
  static String? expiryDate(DateTime? value, {DateTime? now}) {
    if (value == null) return 'يرجى ادخال تاريخ انتهاء التأمين';
    final current = now ?? DateTime.now();
    final thisMonth = DateTime(current.year, current.month);
    if (DateTime(value.year, value.month).isBefore(thisMonth)) {
      return 'التأمين ده منتهي، اختار تاريخ انتهاء صحيح';
    }
    return null;
  }

  /// بنشيل المسافات. والشرطات بنشيلها بس لو الرقم كله أرقام
  /// (1234-5678 → 12345678)، لكن "INS-123" بتفضل زي ما هي عشان قيمتها متتغيرش.
  static String normalizeCardNumber(String value) {
    final noSpaces = value.replaceAll(RegExp(r'\s'), '');
    final withoutDashes = noSpaces.replaceAll('-', '');
    return RegExp(r'^\d+$').hasMatch(withoutDashes) ? withoutDashes : noSpaces;
  }

  static DateTime _dateOnly(DateTime value) =>
      DateTime(value.year, value.month, value.day);
}
