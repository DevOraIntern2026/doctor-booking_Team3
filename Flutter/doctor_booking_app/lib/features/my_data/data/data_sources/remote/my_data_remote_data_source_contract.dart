import 'dart:io';

import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:doctor_booking_app/features/my_data/data/models/edit_profile_request_dto.dart';
import 'package:doctor_booking_app/features/my_data/data/models/upload_avatar_response.dart';

abstract class MyDataRemoteDataSourceContract {
  Future<BaseResponse<UserProfileDto>> editProfile(EditProfileRequestDto request);
  Future<BaseResponse<UploadAvatarResponse>> uploadAvatar(File avatar);
}