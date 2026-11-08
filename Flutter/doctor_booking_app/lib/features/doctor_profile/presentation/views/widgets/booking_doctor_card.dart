import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

class BookingDoctorCard extends StatelessWidget {
  final DoctorProfileEntity doctor;
  final String date;
  final String time;
  final num? fee;
  final String? bookingReference;

  const BookingDoctorCard({
    super.key,
    required this.doctor,
    required this.date,
    required this.time,
    this.fee,
    this.bookingReference,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    DateTime? parsedDate;
    try {
      parsedDate = DateTime.parse(date);
    } catch (_) {}

    final formattedDate = parsedDate != null
        ? DateFormat('EEEE d MMMM', Localizations.localeOf(context).languageCode)
            .format(parsedDate)
        : date;

    final clinicText = [
      doctor.clinicName,
      doctor.clinicAddress,
      doctor.area,
      doctor.governorate,
    ].whereType<String>().where((v) => v.trim().isNotEmpty).join('، ');

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.pinputBgWhiteColor,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.lightGreyColor),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      doctor.name.startsWith('د.') ? doctor.name : 'د. ${doctor.name}',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.bold,
                            fontSize: 16,
                          ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      doctor.speciality,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: AppColors.greyColor,
                            fontSize: 13,
                          ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: doctor.image != null && doctor.image!.trim().isNotEmpty
                    ? Image.network(
                        doctor.image!,
                        width: 60,
                        height: 60,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) => _buildPlaceholder(),
                      )
                    : _buildPlaceholder(),
              ),
            ],
          ),
          const SizedBox(height: 12),
          const Divider(color: AppColors.dividerColor, height: 1),
          const SizedBox(height: 12),
          _buildInfoRow(
            context,
            label: l10n.date,
            value: formattedDate,
          ),
          const SizedBox(height: 10),
          _buildInfoRow(
            context,
            label: l10n.time,
            value: time,
          ),
          const SizedBox(height: 10),
          _buildInfoRow(
            context,
            label: l10n.clinic,
            value: clinicText.isNotEmpty ? clinicText : (doctor.clinicAddress ?? ''),
          ),
          if (fee != null) ...[
            const SizedBox(height: 10),
            _buildInfoRow(
              context,
              label: l10n.consultation_fee_label,
              value: '$fee ${l10n.egp}',
            ),
          ],
          if (bookingReference != null && bookingReference!.isNotEmpty) ...[
            const SizedBox(height: 10),
            _buildInfoRow(
              context,
              label: l10n.booking_number,
              value: bookingReference!,
            ),
          ],
        ],
      ),
    );
  }

  Widget _buildPlaceholder() {
    return Container(
      width: 60,
      height: 60,
      color: AppColors.activeBgNavBarColor,
      child: const Icon(
        Icons.person_outline,
        size: 32,
        color: AppColors.greyColor,
      ),
    );
  }

  Widget _buildInfoRow(
    BuildContext context, {
    required String label,
    required String value,
  }) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Flexible(
          flex: 2,
          child: Text(
            value,
            textAlign: TextAlign.start,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                  fontWeight: FontWeight.w500,
                  fontSize: 14,
                ),
          ),
        ),
        const SizedBox(width: 8),
        Text(
          label,
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: AppColors.greyColor,
                fontSize: 13,
              ),
        ),
      ],
    );
  }
}
