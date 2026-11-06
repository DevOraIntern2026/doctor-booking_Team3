import 'dart:io';

import 'package:dio/dio.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/my_data/data/models/edit_profile_request_dto.dart';
import 'package:doctor_booking_app/features/my_data/data/models/edit_profile_response.dart';
import 'package:doctor_booking_app/features/my_data/data/models/upload_avatar_response.dart';
import 'package:injectable/injectable.dart';
import 'package:retrofit/retrofit.dart';
part 'my_data_api_client.g.dart';
@injectable
@RestApi()
abstract class MyDataApiClient {
  @factoryMethod
  factory MyDataApiClient(Dio dio)=_MyDataApiClient;
  @PUT(ApiEndPoints.editProfile)
  Future<EditProfileResponse> editProfile(@Body() EditProfileRequestDto request);
  @PUT(ApiEndPoints.uploadAvatar)
  @MultiPart()
  Future<UploadAvatarResponse> uploadUserAvatar(@Part(name: 'avatar') File avatar);
}