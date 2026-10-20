import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/google_sign_in_request_dto.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/google_sign_in_response.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/login_request_dto.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/login_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'login_api_client.g.dart';
@singleton
@RestApi()
abstract class LoginApiClient {
  @factoryMethod
  factory LoginApiClient(Dio dio)=_LoginApiClient;
  @POST(ApiEndPoints.login)
  Future<LoginResponse> login(@Body() LoginRequestDto request);
  @POST(ApiEndPoints.googleLogin)
  Future<GoogleSignInResponse> loginWithGoogle(@Body() GoogleSignInRequestDto request);
}