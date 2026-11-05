import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/doctor_dto.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/speciality_dto.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';

abstract class HomeTabRemoteDataSourceContract {
  Future<BaseResponse<List<DoctorDto>>> getAvailableDoctors();
  Future<BaseResponse<UserProfileDto>> getProfile();
  Future<BaseResponse<List<SpecialityDto>>> getSpecialities();
}