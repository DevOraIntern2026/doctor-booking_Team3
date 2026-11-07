import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/repos/insurance_repo_contract.dart';
import 'package:injectable/injectable.dart';

@injectable
class DeleteInsuranceUseCase {
  final InsuranceRepoContract _repository;

  DeleteInsuranceUseCase(this._repository);

  Future<BaseResponse<void>> call() => _repository.deleteInsurance();
}
