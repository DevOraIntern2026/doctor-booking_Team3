import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/login_request_dto.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/user_dto.dart';

abstract class LoginRemoteDataSourceContract {
  Future<BaseResponse<UserDto>> login(LoginRequestDto request);
  Future<BaseResponse<UserDto>> loginWithGoogle(String idToken); 
}