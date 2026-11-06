import 'dart:io';

import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/edit_profile_request_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/upload_avatar_response_entity.dart';

abstract class MyDataRepoContract {
  Future<BaseResponse<UserProfileEntity>> editProfile(EditProfileRequestEntity request);
  Future<BaseResponse<UploadAvatarResponseEntity>> uploadAvatar(File avatar);
}