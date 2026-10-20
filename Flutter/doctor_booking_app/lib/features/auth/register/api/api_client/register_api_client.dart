import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/register_request_dto.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/register_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'register_api_client.g.dart';
@singleton
@RestApi()
abstract class RegisterApiClient {
  @factoryMethod
  factory RegisterApiClient(Dio dio)= _RegisterApiClient;
  @POST(ApiEndPoints.signUp)
  Future<RegisterResponse> register(@Body() RegisterRequestDto request);
}