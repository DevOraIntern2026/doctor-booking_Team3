import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/view/ai_chat.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/view/ai_response.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/view/ai_screen1.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/views/screens/appointment_details_screen.dart';
import 'package:doctor_booking_app/features/auth/login/presentation/views/screens/login_screen.dart';
import 'package:doctor_booking_app/features/auth/forget_password/presentation/forget_password/views/screens/forget_password_screen.dart';
import 'package:doctor_booking_app/features/auth/forget_password/presentation/reset_password/views/screens/reset_password_screen.dart';
import 'package:doctor_booking_app/features/auth/forget_password/presentation/verify_otp/views/screens/verify_reset_code_screen.dart';
import 'package:doctor_booking_app/features/auth/register/presentation/views/screens/register_screen.dart';
import 'package:doctor_booking_app/features/categories/presentation/cubit/categories_cubit.dart';
import 'package:doctor_booking_app/features/categories/presentation/screens/categories.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/views/screens/doctor_profile_screen.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/screens/doctors_tab.dart';
import 'package:doctor_booking_app/features/home/presentation/views/screens/home_screen.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view/create_insurance_screen.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view/insurance_screen.dart';
import 'package:doctor_booking_app/features/on_boarding/views/screens/on_boarding_screen.dart';
import 'package:doctor_booking_app/features/search/presentation/screens/search_screen.dart';
import 'package:doctor_booking_app/features/splash/splash_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class RouteGenerator {
  static Route<dynamic> getRoutes(RouteSettings settings) {
    switch (settings.name) {
      case AppRoutes.splash:
        return MaterialPageRoute(builder: (context) => const SplashScreen());
      case AppRoutes.onBoarding:
        return MaterialPageRoute(
          builder: (context) => const OnBoardingScreen(),
        );
      case AppRoutes.login:
        return MaterialPageRoute(builder: (context) => const LoginScreen());
      case AppRoutes.register:
        return MaterialPageRoute(builder: (context) => const RegisterScreen());
      case AppRoutes.forgetPassword:
        return MaterialPageRoute(
          builder: (context) => const ForgetPasswordScreen(),
          settings: settings,
        );
      case AppRoutes.verifyOtp:
        return MaterialPageRoute(
          builder: (context) => const VerifyResetCodeScreen(),
          settings: settings,
        );
      case AppRoutes.resetPassword:
        return MaterialPageRoute(
          builder: (context) => const ResetPasswordScreen(),
          settings: settings,
        );
      case AppRoutes.home:
        return MaterialPageRoute(builder: (context) => const HomeScreen());
      case AppRoutes.aiScreen:
        return MaterialPageRoute(builder: (context) => const AiScreen());
      case AppRoutes.aiChat:
        return MaterialPageRoute(builder: (context) => const AiChat());
      case AppRoutes.aiResponse:
        // arguments: الـ job_id اللي رجع من POST ai/chat،
        // أو الرد نفسه (AiChatResponseModel) لو وصل على طول.
        final aiArgs = settings.arguments;
        return MaterialPageRoute(
          builder: (context) => AiResponse(
            jobId: aiArgs is String ? aiArgs : '',
            initialResponse: aiArgs is AiChatResponseModel ? aiArgs : null,
          ),
        );
      case AppRoutes.categories:
        return MaterialPageRoute(
          builder: (context) => BlocProvider(
            create: (context) => CategoriesCubit(),
            child: const Categories(),
          ),
        );
      case AppRoutes.search:
        return MaterialPageRoute(builder: (context) => const SearchScreen());
      case AppRoutes.doctors:
        return MaterialPageRoute(
          builder: (context) => DoctorsTab(
            initialSpecialty: _specialtyArgument(settings.arguments),
          ),
        );
      case AppRoutes.doctorProfile:
        final doctorId = settings.arguments;
        if (doctorId is! String || doctorId.trim().isEmpty) {
          return unDefinedRoute();
        }
        return MaterialPageRoute(
          builder: (_) => DoctorProfileScreen(doctorId: doctorId),
        );
      case AppRoutes.appointmentDetails:
        final appointment = settings.arguments;
        if (appointment is! AppointmentEntity) {
          return unDefinedRoute();
        }
        return MaterialPageRoute(
          builder: (_) => AppointmentDetailsScreen(appointment: appointment),
        );
      case AppRoutes.insurance:
        return MaterialPageRoute(builder: (_) => const InsuranceScreen());
      case AppRoutes.createInsurance:
        // arguments: التأمين الحالي (InsuranceEntity) لو الصفحة للتعديل.
        final insuranceArg = settings.arguments;
        return MaterialPageRoute<InsuranceEntity>(
          builder: (_) => CreateInsuranceScreen(
            insurance: insuranceArg is InsuranceEntity ? insuranceArg : null,
          ),
        );
      default:
        return MaterialPageRoute(builder: (context) => const HomeScreen());
    }
  }

  /// arguments جاية من صفحة التخصصات: اسم التخصص كـ String.
  static String? _specialtyArgument(Object? arguments) {
    if (arguments is String && arguments.trim().isNotEmpty) {
      return arguments.trim();
    }
    return null;
  }

  static Route<dynamic> unDefinedRoute() {
    return MaterialPageRoute(
      builder: (_) => Scaffold(
        appBar: AppBar(title: const Text('No Route Found')),
        body: const Center(child: Text('No Route Found')),
      ),
    );
  }
}
