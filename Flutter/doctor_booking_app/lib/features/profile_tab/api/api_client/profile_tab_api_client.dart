import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/profile_tab/data/models/logout_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'profile_tab_api_client.g.dart';
@injectable
@RestApi()
abstract class ProfileTabApiClient {
  @factoryMethod
  factory ProfileTabApiClient(Dio dio)=_ProfileTabApiClient;
  @POST(ApiEndPoints.logout)
  Future<LogoutResponse> logout();
}