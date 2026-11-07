import 'package:doctor_booking_app/config/base_response/base_response.dart';

import '../../models/add_insurance_request_dto.dart';
import '../../models/insurance_dto.dart';

abstract class InsuranceRemoteDataSourceContract {
  /// بيرجع `null` في النجاح لو المستخدم معندوش تأمين متسجل.
  Future<BaseResponse<InsuranceDto?>> getInsurance();

  Future<BaseResponse<InsuranceDto>> addInsurance(
    AddInsuranceRequestDto request,
  );

  Future<BaseResponse<InsuranceDto>> updateInsurance(
    AddInsuranceRequestDto request,
  );

  Future<BaseResponse<void>> deleteInsurance();
}
