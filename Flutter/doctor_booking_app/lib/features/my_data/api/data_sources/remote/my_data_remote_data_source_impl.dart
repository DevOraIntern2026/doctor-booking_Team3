import 'dart:io';

import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:doctor_booking_app/features/my_data/api/api_client/my_data_api_client.dart';
import 'package:doctor_booking_app/features/my_data/data/data_sources/remote/my_data_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/my_data/data/models/edit_profile_request_dto.dart';
import 'package:doctor_booking_app/features/my_data/data/models/upload_avatar_response.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: MyDataRemoteDataSourceContract)
class MyDataRemoteDataSourceImpl implements MyDataRemoteDataSourceContract{
  final MyDataApiClient _apiClient;
  MyDataRemoteDataSourceImpl(this._apiClient);
  @override
  Future<BaseResponse<UserProfileDto>> editProfile(EditProfileRequestDto request) async{
    try{
      final res=await _apiClient.editProfile(request);
      final user=res.data;
      if(res.success==false || user==null){
        return ErrorResponse<UserProfileDto>(
          error: RemoteException(message: res.message ?? 'Could not update profile'),
        );
      }
      return SuccessResponse<UserProfileDto>(data: user);
    } on Exception catch(e){
      return ErrorResponse<UserProfileDto>(error: RemoteException.fromDioError(e));
    }
  }

  @override
  Future<BaseResponse<UploadAvatarResponse>> uploadAvatar(File avatar) async{
    try{
      final res=await _apiClient.uploadUserAvatar(avatar);
      return SuccessResponse<UploadAvatarResponse>(data: res);
    } on Exception catch(e){
      return ErrorResponse<UploadAvatarResponse>(error: RemoteException.fromDioError(e));
    }
  }

}