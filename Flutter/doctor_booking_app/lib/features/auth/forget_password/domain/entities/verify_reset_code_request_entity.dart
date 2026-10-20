import 'package:doctor_booking_app/features/auth/forget_password/data/models/verify_reset_code_request_dto.dart';

class VerifyResetCodeRequestEntity {
  String? email;
  String? resetCode;
  VerifyResetCodeRequestEntity({this.email,this.resetCode});
  VerifyResetCodeRequestDto toDto(){
    return VerifyResetCodeRequestDto(
      email: email,
      otp: resetCode
    );
  }
}