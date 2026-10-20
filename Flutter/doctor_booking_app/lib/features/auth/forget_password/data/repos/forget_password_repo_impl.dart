import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/data_sources/remote/forget_password_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/forget_password_request_entity.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/forget_password_response_entity.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/reset_password_request_entity.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/reset_password_response_entity.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/verify_reset_code_request_entity.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/verify_reset_code_response_entity.dart';
import 'package:doctor_booking_app/features/auth/forget_password/domain/repos/forget_password_repo_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: ForgetPasswordRepoContract)
class ForgetPasswordRepoImpl implements ForgetPasswordRepoContract{
  final ForgetPasswordRemoteDataSourceContract _contract;
  ForgetPasswordRepoImpl(this._contract);
  @override
  Future<BaseResponse<ForgetPasswordResponseEntity>> forgetPassword(ForgetPasswordRequestEntity request) async{
    final response=await _contract.forgetPassword(request.toDto());
    switch(response){
      
      case SuccessResponse<ForgetPasswordResponse>():
        return SuccessResponse<ForgetPasswordResponseEntity>(data: response.data.toEntity());
      case ErrorResponse<ForgetPasswordResponse>():
        return ErrorResponse<ForgetPasswordResponseEntity>(error: response.error);
    }
  }

  @override
  Future<BaseResponse<ResetPasswordResponseEntity>> resetPassword(ResetPasswordRequestEntity request) async{
    final response=await _contract.resetPassword(request.toDto());
    switch(response){
      
      case SuccessResponse<ResetPasswordResponse>():
        return SuccessResponse<ResetPasswordResponseEntity>(data: response.data.toEntity());
      case ErrorResponse<ResetPasswordResponse>():
        return ErrorResponse<ResetPasswordResponseEntity>(error: response.error);
    }
  }

  @override
  Future<BaseResponse<VerifyResetCodeResponseEntity>> verifyResetCode(VerifyResetCodeRequestEntity request) async{
    final response=await _contract.sendOtp(request.toDto());
    switch(response){
      
      case SuccessResponse<VerifyResetCodeResponse>():
        return SuccessResponse<VerifyResetCodeResponseEntity>(data: response.data.toEntity());
      case ErrorResponse<VerifyResetCodeResponse>():
        return ErrorResponse<VerifyResetCodeResponseEntity>(error: response.error);
    }
  }

}