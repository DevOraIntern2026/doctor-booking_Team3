import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_response.dart';

abstract class ForgetPasswordRemoteDataSourceContract {
  Future<BaseResponse<ForgetPasswordResponse>> forgetPassword(ForgetPasswordRequestDto request);
  Future<BaseResponse<VerifyResetCodeResponse>> sendOtp(VerifyResetCodeRequestDto request);
  Future<BaseResponse<ResetPasswordResponse>> resetPassword(ResetPasswordRequestDto request);
}