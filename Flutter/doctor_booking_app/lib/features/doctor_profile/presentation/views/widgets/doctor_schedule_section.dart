import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_schedule_events.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_schedule_states.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_schedule_view_model.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/views/widgets/doctor_schedule_picker.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../../../domain/entities/doctor_profile_entity.dart';
import '../screens/booking_details_screen.dart';

class DoctorScheduleSection extends StatefulWidget {
  final DoctorProfileEntity doctor;

  const DoctorScheduleSection({
    super.key,
    required this.doctor,
  });

  @override
  State<DoctorScheduleSection> createState() =>
      _DoctorScheduleSectionState();
}

class _DoctorScheduleSectionState extends State<DoctorScheduleSection> {
  String? _selectedDate;
  String? _selectedTime;

  @override
  Widget build(BuildContext context) {
    return BlocProvider<DoctorScheduleViewModel>(
      create: (_) => getIt<DoctorScheduleViewModel>()
        ..doIntent(GetDoctorScheduleEvent(widget.doctor.id)),
      child: BlocBuilder<DoctorScheduleViewModel, DoctorScheduleStates>(
        builder: (context, state) {
          final scheduleState = state.scheduleState;
          final schedule = scheduleState.data;
          final error = scheduleState.errorMessage;

          if (scheduleState.isLoading == true) {
            return const Padding(
              padding: EdgeInsets.all(24),
              child: Center(child: CircularProgressIndicator()),
            );
          }

          if (error != null) {
            return Column(
              children: [
                Text(error, textAlign: TextAlign.center),
                const SizedBox(height: 8),
                ElevatedButton(
                  onPressed: () {
                    setState(() {
                      _selectedDate = null;
                      _selectedTime = null;
                    });

                    context.read<DoctorScheduleViewModel>().doIntent(
                      GetDoctorScheduleEvent(widget.doctor.id),
                    );
                  },
                  child: Text(
                    AppLocalizations.of(context)!.doctor_profile_retry,
                  ),
                ),
              ],
            );
          }

          if (schedule == null) {
            return const SizedBox.shrink();
          }

          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              DoctorSchedulePicker(
                key: ValueKey(schedule),
                schedule: schedule,
                onSelectionChanged: (date, time) {
                  setState(() {
                    _selectedDate = date;
                    _selectedTime = time;
                  });
                },
              ),
              if (_selectedDate != null && _selectedTime != null) ...[
                const SizedBox(height: 16),
                Text(
                  '$_selectedDate — $_selectedTime',
                  textAlign: TextAlign.center,
                  textDirection: TextDirection.ltr,
                  style: Theme.of(context).textTheme.bodyMedium,
                ),
              ],
              const SizedBox(height: 16),
              ElevatedButton(
                onPressed: _selectedDate == null || _selectedTime == null
                    ? null
                    : () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => BookingDetailsScreen(
                        doctor: widget.doctor,
                        date: _selectedDate!,
                        time: _selectedTime!,
                      ),
                    ),
                  );
                },
                child: Text(
                  AppLocalizations.of(context)!.booking_continue,
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}