import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';

import '../../models/book_appointment_request_dto.dart';
import '../../models/doctor_profile_dto.dart';
import '../../models/get_doctor_schedule_response.dart';

abstract class DoctorProfileRemoteDataSourceContract {
  Future<BaseResponse<DoctorProfileDto>> getDoctorProfile(
      String doctorId,
      );
  Future<BaseResponse<DoctorScheduleDto>> getDoctorSchedule(
      String doctorId,
      );
  Future<BaseResponse<AppointmentDto>> bookAppointment(
      BookAppointmentRequestDto request,
      );
}
