import 'package:dio/dio.dart';
import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/medical_insurance/api/api_client/insurance_api_client.dart';
import 'package:injectable/injectable.dart';

import '../../../data/data_sources/remote/insurance_remote_data_source_contract.dart';
import '../../../data/models/add_insurance_request_dto.dart';
import '../../../data/models/insurance_dto.dart';
import '../../../data/models/insurance_response.dart';

@Injectable(as: InsuranceRemoteDataSourceContract)
class InsuranceRemoteDataSourceImpl
    implements InsuranceRemoteDataSourceContract {
  final InsuranceApiClient _apiClient;

  InsuranceRemoteDataSourceImpl(this._apiClient);

  @override
  Future<BaseResponse<InsuranceDto?>> getInsurance() async {
    try {
      final response = await _apiClient.getInsurance();
      // نجاح من غير data = المستخدم معندوش تأمين لسه.
      return SuccessResponse<InsuranceDto?>(data: response.data);
    } on DioException catch (e) {
      // السيرفر ممكن يرد 404 لما مفيش تأمين، وده مش خطأ بالنسبة لينا.
      if (e.response?.statusCode == 404) {
        return SuccessResponse<InsuranceDto?>(data: null);
      }
      return ErrorResponse<InsuranceDto?>(
        error: RemoteException.fromDioError(e),
      );
    } catch (e) {
      return ErrorResponse<InsuranceDto?>(
        error: RemoteException.fromDioError(e),
      );
    }
  }

  @override
  Future<BaseResponse<InsuranceDto>> addInsurance(
    AddInsuranceRequestDto request,
  ) {
    return _save(() => _apiClient.addInsurance(request), 'add');
  }

  @override
  Future<BaseResponse<InsuranceDto>> updateInsurance(
    AddInsuranceRequestDto request,
  ) {
    return _save(() => _apiClient.updateInsurance(request), 'update');
  }

  @override
  Future<BaseResponse<void>> deleteInsurance() async {
    try {
      final body = await _apiClient.deleteInsurance();
      // لو السيرفر رجّع success:false بنعتبرها فشل حتى لو الـ status 200.
      if (body is Map && body['success'] == false) {
        return ErrorResponse<void>(
          error: RemoteException(
            message:
                body['message']?.toString() ?? 'Could not delete insurance',
          ),
        );
      }
      return SuccessResponse<void>(data: null);
    } catch (e) {
      return ErrorResponse<void>(error: RemoteException.fromDioError(e));
    }
  }

  /// الإضافة والتعديل ليهم نفس الـ body ونفس شكل الرد.
  Future<BaseResponse<InsuranceDto>> _save(
    Future<InsuranceResponse> Function() request,
    String action,
  ) async {
    try {
      final response = await request();
      final insurance = response.data;

      if (!response.success || insurance == null) {
        return ErrorResponse<InsuranceDto>(
          error: RemoteException(
            message: response.message ?? 'Could not $action insurance',
          ),
        );
      }

      return SuccessResponse<InsuranceDto>(data: insurance);
    } catch (e) {
      return ErrorResponse<InsuranceDto>(
        error: RemoteException.fromDioError(e),
      );
    }
  }
}
