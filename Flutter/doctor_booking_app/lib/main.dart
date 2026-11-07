import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/core/routes/route_generator.dart';
import 'package:doctor_booking_app/core/theme/app_theme.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:google_sign_in/google_sign_in.dart';

void main() async{
  // لازم قبل أي plugin (زي GoogleSignIn) يتنادى قبل runApp.
  WidgetsFlutterBinding.ensureInitialized();
  configureDependencies();
  await GoogleSignIn.instance.initialize(
    serverClientId: '862251200319-4bmr1q6t8m6dpcemo2kco29gath27jr3.apps.googleusercontent.com'
  );
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      locale: const Locale('ar'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      onGenerateRoute: RouteGenerator.getRoutes,
      initialRoute: AppRoutes.splash,
      theme: AppTheme.lightTheme,
      themeMode: ThemeMode.light,
    );
  }
}
