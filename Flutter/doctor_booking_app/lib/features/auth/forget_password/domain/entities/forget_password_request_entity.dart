import 'package:doctor_booking_app/features/auth/forget_password/data/models/forget_password_request_dto.dart';

class ForgetPasswordRequestEntity {
  String? email;
  ForgetPasswordRequestEntity({this.email});
  ForgetPasswordRequestDto toDto(){
    return ForgetPasswordRequestDto(
      email: email
    );
  }
}