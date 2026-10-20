import 'package:doctor_booking_app/features/auth/forget_password/data/models/reset_password_request_dto.dart';

class ResetPasswordRequestEntity {
  String? email;
  String? newPassword;
  String? confirmNewPassword;
  ResetPasswordRequestEntity({this.email,this.newPassword,this.confirmNewPassword});
  ResetPasswordRequestDto toDto(){
    return ResetPasswordRequestDto(
      email: email,
      newPassword: newPassword,
      confirmPassword: confirmNewPassword
    );
  }
}