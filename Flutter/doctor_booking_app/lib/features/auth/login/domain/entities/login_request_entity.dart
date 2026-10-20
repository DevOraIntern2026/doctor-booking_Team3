import 'package:doctor_booking_app/features/auth/login/data/models/login_request_dto.dart';

class LoginRequestEntity {
  final String? email;
  final String? password;
  LoginRequestEntity({this.email,this.password});
  LoginRequestDto toDto(){
    return LoginRequestDto(
      email: email,
      password: password
    );
  }
}