import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_response.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_request_dto.dart';
import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'forget_password_api_client.g.dart';
@singleton
@RestApi()
abstract class ForgetPasswordApiClient {
  @factoryMethod
  factory ForgetPasswordApiClient(Dio dio)=_ForgetPasswordApiClient;
  @POST(ApiEndPoints.forgotPassword)
  Future<ForgetPasswordResponse> forgetPassword(@Body() ForgetPasswordRequestDto request);
  @POST(ApiEndPoints.verifyEmail)
  Future<VerifyResetCodeResponse> verifyEmail(@Body() VerifyResetCodeRequestDto request);
  @POST(ApiEndPoints.resetPassword)
  Future<ResetPasswordResponse> resetPassword(@Body() ResetPasswordRequestDto request);
}