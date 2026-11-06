import 'package:doctor_booking_app/features/my_data/data/models/edit_profile_request_dto.dart';

class EditProfileRequestEntity {
  String? fullName;
  String? email;
  String? phone;
  String? gender;
  String? governorate;
  EditProfileRequestEntity({this.fullName,this.email,this.phone,this.gender,this.governorate});
  EditProfileRequestDto toDto(){
    return EditProfileRequestDto(
      fullName: fullName,
      email: email,
      phone: phone,
      gender: gender,
      governorate: governorate
    );
  }
}