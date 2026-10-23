import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/auth/forget_password/api/api_client/forget_password_api_client.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/data_sources/remote/forget_password_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_response.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: ForgetPasswordRemoteDataSourceContract)
class ForgetPasswordRemoteDataSourceImpl implements ForgetPasswordRemoteDataSourceContract{
  final ForgetPasswordApiClient _apiClient;
  ForgetPasswordRemoteDataSourceImpl(this._apiClient);
  @override
  Future<BaseResponse<ForgetPasswordResponse>> forgetPassword(ForgetPasswordRequestDto request) async{
    try{
      final response=await _apiClient.forgetPassword(request);
      return SuccessResponse<ForgetPasswordResponse>(data: response);
    }catch(e){
      return ErrorResponse<ForgetPasswordResponse>(error: RemoteException.fromDioError(e as Exception));
    }
  }

  @override
  Future<BaseResponse<VerifyResetCodeResponse>> sendOtp(VerifyResetCodeRequestDto request) async{
    try{
      final response=await _apiClient.verifyEmail(request);
      return SuccessResponse<VerifyResetCodeResponse>(data: response);
    }catch(e){
      return ErrorResponse<VerifyResetCodeResponse>(error: RemoteException.fromDioError(e as Exception));
    }
  }

  @override
  Future<BaseResponse<ResetPasswordResponse>> resetPassword(ResetPasswordRequestDto request) async{
    try{
      final response=await _apiClient.resetPassword(request);
      return SuccessResponse<ResetPasswordResponse>(data: response);
    }catch(e){
      return ErrorResponse<ResetPasswordResponse>(error: RemoteException.fromDioError(e as Exception));
    }
  }

}