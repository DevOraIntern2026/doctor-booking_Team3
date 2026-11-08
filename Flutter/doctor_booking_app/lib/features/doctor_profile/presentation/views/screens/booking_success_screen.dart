import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/views/screens/appointment_details_screen.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

import '../widgets/booking_doctor_card.dart';
import '../widgets/booking_step_indicator.dart';

class BookingSuccessScreen extends StatelessWidget {
  final DoctorProfileEntity doctor;
  final String date;
  final String time;
  final AppointmentEntity appointment;

  const BookingSuccessScreen({
    super.key,
    required this.doctor,
    required this.date,
    required this.time,
    required this.appointment,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final doctorDisplayName = doctor.name.startsWith('د.')
        ? doctor.name.substring(2).trim()
        : doctor.name.trim();

    return Scaffold(
      appBar: AppBar(
        title: Text(l10n.booking_details_title),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const BookingStepIndicator(currentStep: 3),
            const SizedBox(height: 16),
            Center(
              child: Container(
                width: 80,
                height: 80,
                decoration: const BoxDecoration(
                  color: Color(0xFFDCFCE7),
                  shape: BoxShape.circle,
                ),
                child: const Icon(
                  Icons.check,
                  size: 48,
                  color: Color(0xFF16A34A),
                ),
              ),
            ),
            const SizedBox(height: 16),
            Text(
              l10n.booking_success_title,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                    fontWeight: FontWeight.bold,
                    fontSize: 20,
                  ),
            ),
            const SizedBox(height: 6),
            Text(
              l10n.booking_success_subtitle(doctorDisplayName),
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                    color: AppColors.greyColor,
                    fontSize: 14,
                  ),
            ),
            const SizedBox(height: 20),
            BookingDoctorCard(
              doctor: doctor,
              date: date,
              time: time,
            ),
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: AppColors.activeBgNavBarColor,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                children: [
                  const Icon(
                    Icons.info_outline,
                    color: AppColors.blueColor,
                    size: 22,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      l10n.appointment_reminder_banner,
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: AppColors.secondaryTextBlackColor,
                            fontSize: 12,
                            height: 1.4,
                          ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 28),
            ElevatedButton(
              onPressed: () {
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => AppointmentDetailsScreen(
                      appointment: appointment,
                    ),
                  ),
                );
              },
              child: Text(l10n.view_appointment_details),
            ),
            const SizedBox(height: 12),
            TextButton(
              onPressed: () {
                Navigator.pushNamedAndRemoveUntil(
                  context,
                  AppRoutes.home,
                  (route) => false,
                );
              },
              child: Text(
                l10n.back_to_home,
                style: const TextStyle(
                  color: AppColors.greyColor,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
            const SizedBox(height: 16),
          ],
        ),
      ),
    );
  }
}
