import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/get_user_appointments_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'appointments_tab_api_client.g.dart';
@singleton
@RestApi()
abstract class AppointmentsTabApiClient {
  @factoryMethod
  factory AppointmentsTabApiClient(Dio dio) = _AppointmentsTabApiClient;
  @GET(ApiEndPoints.getUserAppointments)
  Future<GetUserAppointmentsResponse> getAppointments(@Query('tab') String? tab);
}