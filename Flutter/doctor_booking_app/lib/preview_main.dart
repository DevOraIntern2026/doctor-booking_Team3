// TEMP preview entry — delete after checking.
import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/routes/route_generator.dart';
import 'package:doctor_booking_app/core/theme/app_theme.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/repos/insurance_repo_contract.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view/insurance_screen.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

/// سيرفر وهمي في الذاكرة بيحاكي GET / POST / PUT / DELETE.
class _MemoryInsuranceRepo implements InsuranceRepoContract {
  InsuranceEntity? _current = InsuranceEntity(
    id: '1',
    company: 'المراسم الدولية',
    cardNumber: 'INS-12345678',
    cardLast4: '5678',
    birthDate: DateTime.utc(2004, 6, 30),
    expiryDate: DateTime.utc(2028, 12),
    coveragePercentage: 80,
    status: 'active',
  );

  Future<void> _latency() => Future<void>.delayed(
    const Duration(milliseconds: 700),
  );

  InsuranceEntity _from(AddInsuranceRequestEntity r) => InsuranceEntity(
    id: '1',
    company: r.company,
    cardNumber: r.cardNumber,
    cardLast4: r.cardNumber.substring(r.cardNumber.length - 4),
    birthDate: r.birthDate,
    expiryDate: r.expiryDate,
    coveragePercentage: 70,
    status: 'active',
  );

  @override
  Future<BaseResponse<InsuranceEntity?>> getInsurance() async {
    await _latency();
    return SuccessResponse<InsuranceEntity?>(data: _current);
  }

  @override
  Future<BaseResponse<InsuranceEntity>> addInsurance(
    AddInsuranceRequestEntity request,
  ) async {
    await _latency();
    return SuccessResponse(data: _current = _from(request));
  }

  @override
  Future<BaseResponse<InsuranceEntity>> updateInsurance(
    AddInsuranceRequestEntity request,
  ) async {
    await _latency();
    return SuccessResponse(data: _current = _from(request));
  }

  @override
  Future<BaseResponse<void>> deleteInsurance() async {
    await _latency();
    _current = null;
    return SuccessResponse<void>(data: null);
  }
}

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  configureDependencies();
  final repo = _MemoryInsuranceRepo();
  getIt.unregister<InsuranceRepoContract>();
  getIt.registerFactory<InsuranceRepoContract>(() => repo);

  runApp(
    MaterialApp(
      debugShowCheckedModeBanner: false,
      locale: const Locale('ar'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      onGenerateRoute: RouteGenerator.getRoutes,
      theme: AppTheme.lightTheme,
      home: const InsuranceScreen(),
    ),
  );
}
