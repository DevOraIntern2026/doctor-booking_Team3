import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

import 'doctor_schedule_section.dart';

class DoctorProfileContent extends StatelessWidget {
  final DoctorProfileEntity doctor;

  const DoctorProfileContent({
    super.key,
    required this.doctor,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final imageUrl = doctor.image;
    final location = [
      doctor.clinicName,
      doctor.clinicAddress,
      doctor.area,
      doctor.governorate,
    ].whereType<String>().where((value) => value.trim().isNotEmpty).join('، ');

    return SingleChildScrollView(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          SizedBox(
            height: 260,
            child: imageUrl == null || imageUrl.trim().isEmpty
                ? const _DoctorImagePlaceholder()
                : Image.network(
              imageUrl,
              fit: BoxFit.cover,
              loadingBuilder: (context, child, progress) {
                if (progress == null) return child;
                return const Center(
                  child: CircularProgressIndicator(),
                );
              },
              errorBuilder: (context, error, stackTrace) {
                return const _DoctorImagePlaceholder();
              },
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  doctor.name,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 4),
                Text(
                  doctor.speciality,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
                if (doctor.title?.trim().isNotEmpty == true) ...[
                  const SizedBox(height: 4),
                  Text(doctor.title!),
                ],
                const SizedBox(height: 16),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    _ProfileInfoChip(
                      icon: Icons.star_outline,
                      label:
                      '${l10n.doctor_profile_rating}: '
                          '${doctor.ratingAverage.toStringAsFixed(1)} '
                          '(${doctor.ratingCount})',
                    ),
                    if (doctor.yearsOfExperience != null)
                      _ProfileInfoChip(
                        icon: Icons.work_outline,
                        label:
                        '${l10n.doctor_profile_experience}: '
                            '${doctor.yearsOfExperience}',
                      ),
                    _ProfileInfoChip(
                      icon: Icons.payments_outlined,
                      label:
                      '${l10n.doctor_profile_fee}: '
                          '${doctor.consultationFee} ${l10n.egp}',
                    ),
                  ],
                ),
                _ProfileSection(
                  title: l10n.doctor_profile_about,
                  content: doctor.bio,
                ),
                _ProfileSection(
                  title: l10n.doctor_profile_education,
                  content: doctor.educationAndQualifications,
                ),
                _ProfileSection(
                  title: l10n.doctor_profile_clinic,
                  content: location,
                ),
                const SizedBox(height: 24),
                DoctorScheduleSection(
                  key: ValueKey(doctor.id),
                  doctor: doctor,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _DoctorImagePlaceholder extends StatelessWidget {
  const _DoctorImagePlaceholder();

  @override
  Widget build(BuildContext context) {
    return const ColoredBox(
      color: AppColors.activeBgNavBarColor,
      child: Center(
        child: Icon(
          Icons.person_outline,
          size: 80,
          color: AppColors.greyColor,
        ),
      ),
    );
  }
}

class _ProfileInfoChip extends StatelessWidget {
  final IconData icon;
  final String label;

  const _ProfileInfoChip({
    required this.icon,
    required this.label,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
      decoration: BoxDecoration(
        color: AppColors.activeBgNavBarColor,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 18, color: AppColors.blueColor),
          const SizedBox(width: 6),
          Flexible(
            child: Text(
              label,
              style: Theme.of(context).textTheme.labelSmall,
            ),
          ),
        ],
      ),
    );
  }
}

class _ProfileSection extends StatelessWidget {
  final String title;
  final String? content;

  const _ProfileSection({
    required this.title,
    required this.content,
  });

  @override
  Widget build(BuildContext context) {
    final text = content;

    if (text == null || text.trim().isEmpty) {
      return const SizedBox.shrink();
    }

    return Padding(
      padding: const EdgeInsets.only(top: 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(title, style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          Text(
            text,
            style: Theme.of(context).textTheme.bodySmall?.copyWith(
              color: AppColors.greyColor,
              height: 1.6,
            ),
          ),
        ],
      ),
    );
  }
}