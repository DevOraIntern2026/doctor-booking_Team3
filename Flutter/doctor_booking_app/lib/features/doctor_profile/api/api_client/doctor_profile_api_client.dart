import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';

import '../../data/models/book_appointment_request_dto.dart';
import '../../data/models/book_appointment_response.dart';
import '../../data/models/get_doctor_profile_response.dart';
import '../../data/models/get_doctor_schedule_response.dart';

part 'doctor_profile_api_client.g.dart';

@singleton
@RestApi()
abstract class DoctorProfileApiClient {
  @factoryMethod
  factory DoctorProfileApiClient(Dio dio) = _DoctorProfileApiClient;

  @GET(ApiEndPoints.doctorProfile)
  Future<GetDoctorProfileResponse> getDoctorProfile(
      @Path('id') String doctorId,
      );

  @GET(ApiEndPoints.doctorSchedule)
  Future<GetDoctorScheduleResponse> getDoctorSchedule(
      @Path('id') String doctorId,
      );

  @POST(ApiEndPoints.bookAppointment)
  Future<BookAppointmentResponse> bookAppointment(
      @Body() BookAppointmentRequestDto request,
      );
}
