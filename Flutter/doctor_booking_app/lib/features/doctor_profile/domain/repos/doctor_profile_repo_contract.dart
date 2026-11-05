import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';

import '../entities/doctor_schedule_entity.dart';

abstract class DoctorProfileRepoContract {
  Future<BaseResponse<DoctorProfileEntity>> getDoctorProfile(
      String doctorId,
      );
  Future<BaseResponse<DoctorScheduleEntity>> getDoctorSchedule(
      String doctorId,
      );
}