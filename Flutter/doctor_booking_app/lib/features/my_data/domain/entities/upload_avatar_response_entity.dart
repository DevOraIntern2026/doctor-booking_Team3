import 'package:doctor_booking_app/features/my_data/domain/entities/avatar_data_entity.dart';

class UploadAvatarResponseEntity {
  bool? success;
  String? message;
  AvatarDataEntity? avatarDataEntity;
  UploadAvatarResponseEntity({this.success,this.message,this.avatarDataEntity});
}