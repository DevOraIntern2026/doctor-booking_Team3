import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/repos/insurance_repo_contract.dart';
import 'package:injectable/injectable.dart';

@injectable
class GetInsuranceUseCase {
  final InsuranceRepoContract _repository;

  GetInsuranceUseCase(this._repository);

  /// النجاح بـ `null` معناه إن المستخدم معندوش تأمين.
  Future<BaseResponse<InsuranceEntity?>> call() => _repository.getInsurance();
}
