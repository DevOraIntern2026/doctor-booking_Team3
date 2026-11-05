/// أسماء المحافظات زي ما الـ API بيرسلها (إنجليزي) → الاسم العربي.
const Map<String, String> governoratesArabic = {
  'cairo': 'القاهرة',
  'giza': 'الجيزة',
  'alexandria': 'الإسكندرية',
  'qalyubia': 'القليوبية',
  'sharqia': 'الشرقية',
  'dakahlia': 'الدقهلية',
  'gharbia': 'الغربية',
  'monufia': 'المنوفية',
  'beheira': 'البحيرة',
  'kafr el sheikh': 'كفر الشيخ',
  'damietta': 'دمياط',
  'port said': 'بورسعيد',
  'ismailia': 'الإسماعيلية',
  'suez': 'السويس',
  'north sinai': 'شمال سيناء',
  'south sinai': 'جنوب سيناء',
  'beni suef': 'بني سويف',
  'faiyum': 'الفيوم',
  'minya': 'المنيا',
  'asyut': 'أسيوط',
  'sohag': 'سوهاج',
  'qena': 'قنا',
  'luxor': 'الأقصر',
  'aswan': 'أسوان',
  'red sea': 'البحر الأحمر',
  'new valley': 'الوادي الجديد',
  'matrouh': 'مطروح',
};

/// بيرجع الاسم العربي لو معروف، وإلا بيرجّع الاسم زي ما هو (بحرف كبير).
String governorateLabel(String? value) {
  final raw = value?.trim() ?? '';
  if (raw.isEmpty) return '';
  return governoratesArabic[raw.toLowerCase()] ?? _capitalize(raw);
}

String _capitalize(String value) {
  if (value.isEmpty) return value;
  return value[0].toUpperCase() + value.substring(1);
}
