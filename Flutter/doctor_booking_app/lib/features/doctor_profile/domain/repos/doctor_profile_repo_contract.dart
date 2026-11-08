import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';

import '../entities/doctor_schedule_entity.dart';

abstract class DoctorProfileRepoContract {
  Future<BaseResponse<DoctorProfileEntity>> getDoctorProfile(
      String doctorId,
      );
  Future<BaseResponse<DoctorScheduleEntity>> getDoctorSchedule(
      String doctorId,
      );
  Future<BaseResponse<AppointmentEntity>> bookAppointment({
    required String doctorId,
    required String appointmentDate,
    required String appointmentTime,
    String? notes,
    bool useInsurance = false,
  });
}
