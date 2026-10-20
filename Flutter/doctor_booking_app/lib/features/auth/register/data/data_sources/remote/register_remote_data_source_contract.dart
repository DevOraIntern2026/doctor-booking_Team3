import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/register_request_dto.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/user_dto.dart';

abstract class RegisterRemoteDataSourceContract {
  Future<BaseResponse<UserDto>> register(RegisterRequestDto request);
}