import 'dart:io';

import 'package:doctor_booking_app/features/my_data/domain/entities/edit_profile_request_entity.dart';

sealed class MyDataEvents {}
class EditProfileEvent extends MyDataEvents{
  final EditProfileRequestEntity request;
  EditProfileEvent(this.request);
}
class UploadAvatarEvent extends MyDataEvents{
  final File avatar;
  UploadAvatarEvent(this.avatar);
}
class GetProfileEvent extends MyDataEvents{}