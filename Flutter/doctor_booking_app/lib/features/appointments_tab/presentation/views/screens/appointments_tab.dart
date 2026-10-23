import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class AppointmentsTab extends StatefulWidget {
  const AppointmentsTab({super.key});

  @override
  State<AppointmentsTab> createState() => _AppointmentsTabState();
}

class _AppointmentsTabState extends State<AppointmentsTab> {
  @override
  Widget build(BuildContext context) {
    return Center(
      child: Text(
        AppLocalizations.of(context)!.appointments,
        style: Theme.of(context).textTheme.bodyLarge,
      ),
    );
  }
}