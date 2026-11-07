import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/repos/home_tab_repo_contract.dart';
import 'package:doctor_booking_app/features/home_tab/domain/use_cases/get_profile_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/repos/insurance_repo_contract.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/add_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/delete_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/get_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/use_cases/update_insurance_use_case.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_events.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/create_insurance_view_model.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_events.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_states.dart';
import 'package:doctor_booking_app/features/medical_insurance/presentation/view_model/insurance_view_model.dart';
import 'package:flutter_test/flutter_test.dart';

const _insurance = InsuranceEntity(
  id: '1',
  company: 'DevOra',
  cardNumber: '1234567890123456',
  cardLast4: '3456',
  coveragePercentage: 70,
  status: 'active',
);

class _FakeInsuranceRepo implements InsuranceRepoContract {
  BaseResponse<InsuranceEntity?> getResult = SuccessResponse(data: _insurance);
  BaseResponse<void> deleteResult = SuccessResponse<void>(data: null);
  BaseResponse<InsuranceEntity> saveResult = SuccessResponse(data: _insurance);

  final List<String> calls = [];
  AddInsuranceRequestEntity? lastRequest;

  @override
  Future<BaseResponse<InsuranceEntity?>> getInsurance() async {
    calls.add('get');
    return getResult;
  }

  @override
  Future<BaseResponse<InsuranceEntity>> addInsurance(
    AddInsuranceRequestEntity request,
  ) async {
    calls.add('add');
    lastRequest = request;
    return saveResult;
  }

  @override
  Future<BaseResponse<InsuranceEntity>> updateInsurance(
    AddInsuranceRequestEntity request,
  ) async {
    calls.add('update');
    lastRequest = request;
    return saveResult;
  }

  @override
  Future<BaseResponse<void>> deleteInsurance() async {
    calls.add('delete');
    return deleteResult;
  }
}

class _FakeHomeRepo implements HomeTabRepoContract {
  @override
  Future<BaseResponse<UserProfileEntity>> getProfile() async =>
      SuccessResponse(data: UserProfileEntity(fullName: 'Mohamed'));

  @override
  Future<BaseResponse<List<DoctorEntity>>> getAvailableDoctors() async =>
      SuccessResponse(data: <DoctorEntity>[]);

  @override
  Future<BaseResponse<List<SpecialityEntity>>> getSpecialities() async =>
      SuccessResponse(data: <SpecialityEntity>[]);
}

ErrorResponse<T> _error<T>(String message) =>
    ErrorResponse<T>(error: RemoteException(message: message));

void main() {
  group('InsuranceViewModel', () {
    late _FakeInsuranceRepo repo;
    late InsuranceViewModel viewModel;

    setUp(() {
      repo = _FakeInsuranceRepo();
      viewModel = InsuranceViewModel(
        GetInsuranceUseCase(repo),
        DeleteInsuranceUseCase(repo),
      );
    });

    tearDown(() => viewModel.close());

    Future<void> settle() => Future<void>.delayed(Duration.zero);

    test('starts in loading state', () {
      expect(viewModel.state.isLoading, isTrue);
    });

    test('load → shows the insurance', () async {
      viewModel.doIntent(LoadInsuranceEvent());
      await settle();

      expect(viewModel.state.isLoading, isFalse);
      expect(viewModel.state.hasInsurance, isTrue);
      expect(viewModel.state.hasError, isFalse);
    });

    test('load with no insurance → empty state, not an error', () async {
      repo.getResult = SuccessResponse<InsuranceEntity?>(data: null);

      viewModel.doIntent(LoadInsuranceEvent());
      await settle();

      expect(viewModel.state.isLoading, isFalse);
      expect(viewModel.state.hasInsurance, isFalse);
      expect(viewModel.state.hasError, isFalse);
    });

    test('load failure → error with the message', () async {
      repo.getResult = _error<InsuranceEntity?>('boom');

      viewModel.doIntent(LoadInsuranceEvent());
      await settle();

      expect(viewModel.state.hasError, isTrue);
      expect(viewModel.state.getState.errorMessage, 'boom');
    });

    test('delete success → empty state and "deleted" banner', () async {
      viewModel.doIntent(LoadInsuranceEvent());
      await settle();

      viewModel.doIntent(DeleteInsuranceEvent());
      await settle();

      expect(repo.calls, ['get', 'delete']);
      expect(viewModel.state.hasInsurance, isFalse);
      expect(viewModel.state.banner, InsuranceBanner.deleted);
      expect(viewModel.state.isDeleting, isFalse);
    });

    test(
      'delete failure → keeps the insurance and exposes the error',
      () async {
        viewModel.doIntent(LoadInsuranceEvent());
        await settle();
        repo.deleteResult = _error<void>('cannot delete');

        viewModel.doIntent(DeleteInsuranceEvent());
        await settle();

        expect(viewModel.state.hasInsurance, isTrue);
        expect(viewModel.state.banner, isNull);
        expect(viewModel.state.deleteState.errorMessage, 'cannot delete');
      },
    );

    test('delete without an insurance does nothing', () async {
      repo.getResult = SuccessResponse<InsuranceEntity?>(data: null);
      viewModel.doIntent(LoadInsuranceEvent());
      await settle();

      viewModel.doIntent(DeleteInsuranceEvent());
      await settle();

      expect(repo.calls, ['get']);
    });

    test('saved → shows the insurance with the "saved" banner', () async {
      repo.getResult = SuccessResponse<InsuranceEntity?>(data: null);
      viewModel.doIntent(LoadInsuranceEvent());
      await settle();

      viewModel.doIntent(InsuranceSavedEvent(_insurance));

      expect(viewModel.state.hasInsurance, isTrue);
      expect(viewModel.state.banner, InsuranceBanner.saved);
    });

    test('banner can be dismissed', () async {
      viewModel.doIntent(InsuranceSavedEvent(_insurance));
      viewModel.doIntent(DismissBannerEvent());

      expect(viewModel.state.banner, isNull);
      expect(viewModel.state.hasInsurance, isTrue);
    });
  });

  group('CreateInsuranceViewModel', () {
    late _FakeInsuranceRepo repo;
    late CreateInsuranceViewModel viewModel;

    setUp(() {
      repo = _FakeInsuranceRepo();
      viewModel = CreateInsuranceViewModel(
        AddInsuranceUseCase(repo),
        UpdateInsuranceUseCase(repo),
        GetProfileUseCase(_FakeHomeRepo()),
      );
    });

    tearDown(() => viewModel.close());

    Future<void> settle() => Future<void>.delayed(Duration.zero);

    InsuranceEntity existing() => InsuranceEntity(
      id: '1',
      company: 'DevOra',
      cardNumber: '1234567890123456',
      cardLast4: '3456',
      birthDate: DateTime.utc(2004, 6, 30),
      expiryDate: DateTime.utc(2099, 12),
    );

    test('prefill fills the form and switches to edit mode', () {
      viewModel.doIntent(PrefillInsuranceEvent(existing()));

      expect(viewModel.state.isEditing, isTrue);
      expect(viewModel.state.company, 'DevOra');
      expect(viewModel.state.cardNumber, '1234567890123456');
      expect(viewModel.state.isValid, isTrue);
    });

    test('submitting an empty form shows errors and sends nothing', () async {
      viewModel.doIntent(SubmitInsuranceEvent());
      await settle();

      expect(repo.calls, isEmpty);
      expect(viewModel.state.showErrors, isTrue);
      expect(viewModel.state.companyError, isNotNull);
    });

    test('new insurance → POST', () async {
      viewModel
        ..doIntent(CompanyChangedEvent('DevOra'))
        ..doIntent(CardNumberChangedEvent('1234 5678 9012'))
        ..doIntent(BirthDateChangedEvent(DateTime(2000, 1, 1)))
        ..doIntent(ExpiryDateChangedEvent(DateTime(2099, 12)));

      viewModel.doIntent(SubmitInsuranceEvent());
      await settle();

      expect(repo.calls, ['add']);
      expect(repo.lastRequest?.cardNumber, '123456789012');
      expect(viewModel.state.submitState.data, isNotNull);
    });

    test('edit mode → PUT, never POST', () async {
      viewModel.doIntent(PrefillInsuranceEvent(existing()));

      viewModel.doIntent(SubmitInsuranceEvent());
      await settle();

      expect(repo.calls, ['update']);
      expect(viewModel.state.submitState.data, isNotNull);
    });

    test('save failure keeps the data and exposes the message', () async {
      viewModel.doIntent(PrefillInsuranceEvent(existing()));
      repo.saveResult = _error<InsuranceEntity>('server said no');

      viewModel.doIntent(SubmitInsuranceEvent());
      await settle();

      expect(viewModel.state.submitState.errorMessage, 'server said no');
      expect(viewModel.state.company, 'DevOra');
    });
  });
}
