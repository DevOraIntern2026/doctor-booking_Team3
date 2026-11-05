import 'package:doctor_booking_app/l10n/app_localizations.dart';

/// تحويل أسماء التخصصات الجاية من الـ API (إنجليزي) إلى النص المترجم.
///
/// الاستخدام:
/// ```dart
/// final l10n = AppLocalizations.of(context);
/// Text(l10n?.specialtyName('Cardiology') ?? 'Cardiology');
/// ```
///
/// ملاحظة: الـ API بيرجع الأسماء دي بالإنجليزي:
/// Rheumatology, Pulmonology, Psychiatry, Endocrinology, Urology, ENT,
/// Obstetrics & Gynecology, Neurology, Ophthalmology, Dermatology,
/// Orthopedics, Pediatrics, Gastroenterology, Dentistry, Cardiology
///
/// أي اسم مش موجود في القائمة بيرجع زي ما هو (بدل ما يختفي من الشاشة).
extension SpecialtyLocalization on AppLocalizations {
  String specialtyName(String? apiName) {
    final name = apiName?.trim() ?? '';
    if (name.isEmpty) return '';

    switch (name.toLowerCase()) {
      case 'rheumatology':
        return specialty_rheumatology;
      case 'pulmonology':
        return specialty_pulmonology;
      case 'psychiatry':
        return specialty_psychiatry;
      case 'endocrinology':
        return specialty_endocrinology;
      case 'urology':
        return specialty_urology;
      case 'ent':
        return specialty_ent;
      case 'obstetrics & gynecology':
      case 'obstetrics and gynecology':
        return specialty_obstetrics_gynecology;
      case 'neurology':
        return specialty_neurology;
      case 'ophthalmology':
        return specialty_ophthalmology;
      case 'dermatology':
        return specialty_dermatology;
      case 'orthopedics':
        return specialty_orthopedics;
      case 'pediatrics':
        return specialty_pediatrics;
      case 'gastroenterology':
        return specialty_gastroenterology;
      case 'dentistry':
        return specialty_dentistry;
      case 'cardiology':
        return specialty_cardiology;
      default:
        return name;
    }
  }
}
