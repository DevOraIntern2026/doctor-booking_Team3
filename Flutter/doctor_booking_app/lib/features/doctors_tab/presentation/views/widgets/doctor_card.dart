import 'package:doctor_booking_app/core/localization/specialty_localization.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

/// كارت الطبيب في شاشة "الأطباء".
class DoctorCard extends StatelessWidget {
  const DoctorCard({
    super.key,
    required this.doctor,
    this.onViewProfile,
    this.onQuickBook,
  });

  final DoctorModel doctor;
  final VoidCallback? onViewProfile;
  final VoidCallback? onQuickBook;

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 14),
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withValues(alpha: 0.05),
            blurRadius: 14,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _Photo(doctor: doctor),
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.center,
              children: [
                Text(
                  _displayName(doctor),
                  textAlign: TextAlign.center,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: AppColors.blackColor,
                  ),
                ),
                if (doctor.specialty.isNotEmpty) ...[
                  const SizedBox(height: 6),
                  _SpecialtyChip(label: doctor.specialty),
                ],
                const SizedBox(height: 10),
                Row(
                  textDirection: TextDirection.rtl,
                  children: [
                    Expanded(
                      child: _InfoItem(
                        icon: Icons.schedule_rounded,
                        text: doctor.hasSlot
                            ? 'أقرب ميعاد: ${_formatTime(doctor.nearestAvailableSlot)}'
                            : 'مفيش مواعيد متاحة',
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: _InfoItem(
                        icon: Icons.location_on_outlined,
                        text: _location(doctor),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  doctor.consultationFee > 0
                      ? 'يبدأ من ${_formatMoney(doctor.consultationFee)} جنيه'
                      : 'الكشف بالاتفاق',
                  textDirection: TextDirection.rtl,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: AppColors.blackColor,
                  ),
                ),
                const SizedBox(height: 12),
                Row(
                  textDirection: TextDirection.rtl,
                  children: [
                    Expanded(
                      flex: 2,
                      child: SizedBox(
                        height: 44,
                        child: OutlinedButton(
                          onPressed: onViewProfile,
                          style: OutlinedButton.styleFrom(
                            foregroundColor: AppColors.blueColor,
                            side: const BorderSide(color: AppColors.blueColor),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(10),
                            ),
                          ),
                          child: const Text(
                            'عرض الملف',
                            style: TextStyle(
                              fontFamily: 'Cairo',
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      flex: 3,
                      child: SizedBox(
                        height: 44,
                        child: FilledButton(
                          onPressed: onQuickBook,
                          style: FilledButton.styleFrom(
                            backgroundColor: AppColors.blueColor,
                            foregroundColor: Colors.white,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(10),
                            ),
                          ),
                          child: const Text(
                            'حجز سريع',
                            style: TextStyle(
                              fontFamily: 'Cairo',
                              fontSize: 13,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _Photo extends StatelessWidget {
  const _Photo({required this.doctor});

  final DoctorModel doctor;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 190,
      child: Stack(
        fit: StackFit.expand,
        children: [
          _image(),
          // الصورة واضحة من فوق، وكل ما تنزل الأبيض يغطي عليها
          // لحد ما تدخل في خلفية الكارت من غير خط فاصل.
          const DecoratedBox(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topCenter,
                end: Alignment.bottomCenter,
                colors: [
                  Color(0x00FFFFFF),
                  Color(0x00FFFFFF),
                  Color(0xB3FFFFFF),
                  Color(0xFFFFFFFF),
                ],
                stops: [0.0, 0.35, 0.75, 1.0],
              ),
            ),
          ),
          if (doctor.worksToday)
            const Positioned(top: 10, left: 10, child: _AvailabilityBadge()),
          Positioned(top: 10, right: 10, child: _RatingBadge(doctor: doctor)),
        ],
      ),
    );
  }

  Widget _image() {
    if (doctor.imageUrl.isEmpty) return const _PhotoFallback();

    return Image.network(
      doctor.imageUrl,
      fit: BoxFit.cover,
      loadingBuilder: (context, child, progress) {
        if (progress == null) return child;
        return const _PhotoFallback(showLoader: true);
      },
      errorBuilder: (_, _, _) => const _PhotoFallback(),
    );
  }
}

class _RatingBadge extends StatelessWidget {
  const _RatingBadge({required this.doctor});

  final DoctorModel doctor;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(color: Colors.black.withValues(alpha: 0.08), blurRadius: 6),
        ],
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            doctor.hasRating ? doctor.rating.toStringAsFixed(1) : 'جديد',
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 12,
              fontWeight: FontWeight.bold,
              color: AppColors.blackColor,
            ),
          ),
          const SizedBox(width: 4),
          const Icon(Icons.star_rounded, size: 16, color: Color(0xFFF5A623)),
        ],
      ),
    );
  }
}

class _AvailabilityBadge extends StatelessWidget {
  const _AvailabilityBadge();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
      decoration: BoxDecoration(
        color: const Color(0xFFE7F7EC),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 6,
            height: 6,
            decoration: const BoxDecoration(
              color: Color(0xFF2E9E5B),
              shape: BoxShape.circle,
            ),
          ),
          const SizedBox(width: 5),
          const Text(
            'متاح اليوم',
            style: TextStyle(
              fontFamily: 'Cairo',
              fontSize: 11,
              fontWeight: FontWeight.w600,
              color: Color(0xFF2E9E5B),
            ),
          ),
        ],
      ),
    );
  }
}

class _PhotoFallback extends StatelessWidget {
  const _PhotoFallback({this.showLoader = false});

  final bool showLoader;

  @override
  Widget build(BuildContext context) {
    return ColoredBox(
      color: const Color(0xFFE9F1FA),
      child: Center(
        child: showLoader
            ? const SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(strokeWidth: 2),
              )
            : const Icon(
                Icons.person_rounded,
                size: 64,
                color: Color(0xFF9FB3C8),
              ),
      ),
    );
  }
}

class _SpecialtyChip extends StatelessWidget {
  const _SpecialtyChip({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    // اسم التخصص جاي من الـ API بالإنجليزي → بنعرضه مترجم
    final l10n = AppLocalizations.of(context);
    final localized = l10n?.specialtyName(label) ?? label;

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: const Color(0xFFEAF1FB),
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(
        localized,
        textDirection: TextDirection.rtl,
        maxLines: 1,
        overflow: TextOverflow.ellipsis,
        style: const TextStyle(
          fontFamily: 'Cairo',
          fontSize: 11,
          fontWeight: FontWeight.w600,
          color: AppColors.blueColor,
        ),
      ),
    );
  }
}

class _InfoItem extends StatelessWidget {
  const _InfoItem({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Icon(icon, size: 15, color: AppColors.greyColor),
        const SizedBox(width: 4),
        Flexible(
          child: Text(
            text,
            textDirection: TextDirection.rtl,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 11,
              color: AppColors.greyColor,
            ),
          ),
        ),
      ],
    );
  }
}

// ---------- formatting ----------

const Map<String, String> _governoratesAr = {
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

String _displayName(DoctorModel doctor) {
  final name = doctor.name.trim();
  if (name.isEmpty) return 'طبيب';
  if (name.startsWith('د.')) return name;
  return 'د. $name';
}

String _location(DoctorModel doctor) {
  final parts = <String>[];

  if (doctor.area.trim().isNotEmpty) {
    parts.add(_capitalize(doctor.area.trim()));
  }

  if (doctor.governorate.trim().isNotEmpty) {
    final key = doctor.governorate.trim().toLowerCase();
    parts.add(_governoratesAr[key] ?? _capitalize(doctor.governorate.trim()));
  }

  return parts.isEmpty ? 'العنوان غير متاح' : parts.join(' • ');
}

String _capitalize(String value) {
  if (value.isEmpty) return value;
  return value[0].toUpperCase() + value.substring(1);
}

String _formatTime(DateTime? value) {
  if (value == null) return '—';
  final hour24 = value.hour;
  final hour12 = hour24 % 12 == 0 ? 12 : hour24 % 12;
  final period = hour24 >= 12 ? 'م' : 'ص';
  final minute = value.minute.toString().padLeft(2, '0');
  return '$hour12:$minute $period';
}

String _formatMoney(double value) {
  if (value == value.roundToDouble()) return value.toStringAsFixed(0);
  return value.toStringAsFixed(2);
}
