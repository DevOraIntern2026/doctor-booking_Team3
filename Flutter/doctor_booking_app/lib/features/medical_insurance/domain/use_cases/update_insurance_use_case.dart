import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/repos/insurance_repo_contract.dart';
import 'package:injectable/injectable.dart';

@injectable
class UpdateInsuranceUseCase {
  final InsuranceRepoContract _repository;

  UpdateInsuranceUseCase(this._repository);

  Future<BaseResponse<InsuranceEntity>> call(
    AddInsuranceRequestEntity request,
  ) {
    return _repository.updateInsurance(request);
  }
}
