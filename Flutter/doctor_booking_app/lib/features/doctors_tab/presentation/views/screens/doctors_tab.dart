import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class DoctorsTab extends StatefulWidget {
  const DoctorsTab({super.key});

  @override
  State<DoctorsTab> createState() => _DoctorsTabState();
}

class _DoctorsTabState extends State<DoctorsTab> {
  @override
  Widget build(BuildContext context) {
    return Center(
      child: Text(
        AppLocalizations.of(context)!.doctors,
        style: Theme.of(context).textTheme.bodyLarge,
      ),
    );
  }
}