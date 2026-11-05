import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';

abstract class MyDataRepoContract {
  Future<BaseResponse<UserProfileEntity>> editProfile();
}