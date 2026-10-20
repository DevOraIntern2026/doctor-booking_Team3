import 'package:doctor_booking_app/features/auth/register/data/models/register_request_dto.dart';

class RegisterRequestEntity {
  final String? userName;
  final String? email;
  final String? password;
  RegisterRequestEntity({this.userName,this.email,this.password});
  RegisterRequestDto toDto(){
    return RegisterRequestDto(
      fullName: userName,
      email: email,
      password: password
    );
  }
}