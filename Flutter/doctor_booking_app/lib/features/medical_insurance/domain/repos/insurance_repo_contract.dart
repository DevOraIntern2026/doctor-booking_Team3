import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';

abstract class InsuranceRepoContract {
  /// بيرجع `null` في النجاح لو المستخدم معندوش تأمين.
  Future<BaseResponse<InsuranceEntity?>> getInsurance();

  Future<BaseResponse<InsuranceEntity>> addInsurance(
    AddInsuranceRequestEntity request,
  );

  Future<BaseResponse<InsuranceEntity>> updateInsurance(
    AddInsuranceRequestEntity request,
  );

  Future<BaseResponse<void>> deleteInsurance();
}
