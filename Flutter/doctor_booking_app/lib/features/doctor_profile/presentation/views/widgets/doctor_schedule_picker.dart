import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_schedule_entity.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class DoctorSchedulePicker extends StatefulWidget {
  final DoctorScheduleEntity schedule;
  final void Function(String date, String? time) onSelectionChanged;

  const DoctorSchedulePicker({
    super.key,
    required this.schedule,
    required this.onSelectionChanged,
  });

  @override
  State<DoctorSchedulePicker> createState() => _DoctorSchedulePickerState();
}

class _DoctorSchedulePickerState extends State<DoctorSchedulePicker> {
  DoctorScheduleDayEntity? _selectedDay;
  String? _selectedTime;

  void _selectDay(DoctorScheduleDayEntity day) {
    setState(() {
      _selectedDay = day;
      _selectedTime = null;
    });

    widget.onSelectionChanged(day.date, null);
  }

  void _selectTime(String time) {
    final day = _selectedDay;
    if (day == null) return;

    setState(() {
      _selectedTime = time;
    });

    widget.onSelectionChanged(day.date, time);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final days = widget.schedule.days;
    final selectedDay = _selectedDay;

    if (days.isEmpty) {
      return Text(l10n.booking_no_days);
    }

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          l10n.booking_choose_day,
          style: Theme.of(context).textTheme.titleLarge,
        ),
        const SizedBox(height: 12),
        SizedBox(
          height: 60,
          child: ListView.separated(
            scrollDirection: Axis.horizontal,
            itemCount: days.length,
            separatorBuilder: (_, index) => const SizedBox(width: 8),
            itemBuilder: (context, index) {
              final day = days[index];
              final date = DateTime.parse(day.date);

              return ChoiceChip(
                label: Text(
                  MaterialLocalizations.of(context).formatMediumDate(date),
                ),
                selected: selectedDay?.date == day.date,
                selectedColor: AppColors.activeBgNavBarColor,
                onSelected: (_) => _selectDay(day),
              );
            },
          ),
        ),
        if (selectedDay != null) ...[
          const SizedBox(height: 16),
          Text(
            l10n.booking_choose_time,
            style: Theme.of(context).textTheme.titleLarge,
          ),
          const SizedBox(height: 12),
          if (selectedDay.slots.isEmpty)
            Text(l10n.booking_no_slots)
          else
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: selectedDay.slots.map((time) {
                return ChoiceChip(
                  label: Text(
                    time,
                    textDirection: TextDirection.ltr,
                  ),
                  selected: _selectedTime == time,
                  selectedColor: AppColors.shadyBgGreenColor,
                  onSelected: (_) => _selectTime(time),
                );
              }).toList(),
            ),
        ],
      ],
    );
  }
}