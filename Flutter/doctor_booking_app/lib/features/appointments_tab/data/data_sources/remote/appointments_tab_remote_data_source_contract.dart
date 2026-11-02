import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';

abstract class AppointMentsTabRemoteDataSourceContract {
  Future<BaseResponse<List<AppointmentDto>>> getAppointments({String? tab});
}