import 'package:doctor_booking_app/config/base_response/base_response.dart';

abstract class ProfileTabRepoContract {
  Future<BaseResponse<void>> logout();
}