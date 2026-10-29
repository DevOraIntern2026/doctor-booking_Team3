import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';

abstract class HomeTabRepoContract {
  Future<BaseResponse<List<DoctorEntity>>> getAvailableDoctors();
  Future<BaseResponse<UserProfileEntity>> getProfile();
  Future<BaseResponse<List<SpecialityEntity>>> getSpecialities();
}