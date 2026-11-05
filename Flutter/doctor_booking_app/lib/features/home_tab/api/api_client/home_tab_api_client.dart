import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/get_available_doctors_response.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/get_profile_response.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/get_specialities_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'home_tab_api_client.g.dart';
@singleton
@RestApi()
abstract class HomeTabApiClient {
  @factoryMethod
  factory HomeTabApiClient(Dio dio) = _HomeTabApiClient;
  @GET(ApiEndPoints.availableDoctors)
  Future<GetAvailableDoctorsResponse> getAvailableDoctors();
  @GET(ApiEndPoints.getProfile)
  Future<GetProfileResponse> getProfile();
  @GET(ApiEndPoints.getSpecialities)
  Future<GetSpecialitiesResponse> getSpecialities();
}