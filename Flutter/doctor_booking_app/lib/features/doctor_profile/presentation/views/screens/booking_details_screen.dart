import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

import '../../../domain/entities/doctor_profile_entity.dart';
import '../widgets/booking_doctor_card.dart';
import '../widgets/booking_step_indicator.dart';
import 'booking_confirmation.dart';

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
    final l10 = AppLocalizations.of(context)!;
    final doctor = widget.doctor;

    return Scaffold(
      appBar: AppBar(
        title: Text(l10.booking_details_title),
      ),
      body: ListView(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        children: [
          const BookingStepIndicator(currentStep: 1),
          const SizedBox(height: 12),
          BookingDoctorCard(
            doctor: doctor,
            date: widget.date,
            time: widget.time,
            fee: doctor.consultationFee,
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
            decoration: InputDecoration(
              hintText: l10.booking_notes_hint,
              border: OutlineInputBorder(
                borderRadius: BorderRadius.circular(12),
              ),
            ),
          ),
          const SizedBox(height: 32),
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              onPressed: () {
                final notes = _notesController.text.trim();
                Navigator.of(context).push(
                  MaterialPageRoute(
                    builder: (_) => BookingConfirmation(
                      doctor: doctor,
                      date: widget.date,
                      time: widget.time,
                      notes: notes.isEmpty ? null : notes,
                    ),
                  ),
                );
              },
              child: Text(l10.booking_confirm_button),
            ),
          ),
          const SizedBox(height: 16),
        ],
      ),
    );
  }
}
