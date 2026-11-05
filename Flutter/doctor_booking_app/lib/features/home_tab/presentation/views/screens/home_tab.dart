import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class HomeTab extends StatefulWidget {
  const HomeTab({super.key});

  @override
  State<HomeTab> createState() => _HomeTabState();
}

class _HomeTabState extends State<HomeTab> {
  @override
  Widget build(BuildContext context) {
    return Center(
          child: Text(
            AppLocalizations.of(context)!.home,
            style: Theme.of(context).textTheme.bodyLarge,
          ),
        );
  }
}