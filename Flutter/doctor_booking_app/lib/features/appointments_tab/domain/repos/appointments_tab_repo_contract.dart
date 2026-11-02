import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';

abstract class AppointmentsTabRepoContract {
  Future<BaseResponse<List<AppointmentEntity>>> getAppointments({String? tab});
}