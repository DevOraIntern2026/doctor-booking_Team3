import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

import '../../../domain/entities/doctor_profile_entity.dart';

class BookingDetailsScreen extends StatefulWidget {
  final DoctorProfileEntity doctor;
  final String date;
  final String time;

  const BookingDetailsScreen({
    super.key,
    required this.doctor,
    required this.date,
    required this.time,
  });

  @override
  State<BookingDetailsScreen> createState() => _BookingDetailsScreenState();
}

class _BookingDetailsScreenState extends State<BookingDetailsScreen> {
  final TextEditingController _notesController = TextEditingController();

  @override
  void dispose() {
    _notesController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10 = AppLocalizations.of(context);
    final doctor = widget.doctor;

    return Scaffold(
      appBar: AppBar(title: Text(l10!.booking_details_title)),

      body: ListView(
        padding: EdgeInsets.all(16),
        children: [
          Container(
            padding: EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: AppColors.activeBgNavBarColor,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  doctor.name,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                SizedBox(height: 4),
                Text(doctor.speciality),
                SizedBox(height: 16),
                Text(
                  MaterialLocalizations.of(
                    context,
                  ).formatFullDate(DateTime.parse(widget.date)),
                ),
                SizedBox(height: 8),
                Text(widget.time, textDirection: TextDirection.ltr),
                SizedBox(height: 8),
                Text(
                  [
                        doctor.clinicName,
                        doctor.clinicAddress,
                        doctor.area,
                        doctor.governorate,
                      ]
                      .whereType<String>()
                      .where((value) => value.trim().isNotEmpty)
                      .join('، '),
                ),
                SizedBox(height: 12),
                Text(
                  '${l10.doctor_profile_fee}: '
                  '${doctor.consultationFee} ${l10.egp}',
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          Text(
            l10.booking_notes_label,
            style: Theme.of(context).textTheme.titleMedium,
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _notesController,
            minLines: 4,
            maxLines: 6,
            maxLength: 500,
            decoration: InputDecoration(hintText: l10.booking_notes_hint),
          ),
        ],
      ),
    );
  }
}
