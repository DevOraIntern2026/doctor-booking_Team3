import 'dart:io';

import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/my_data/data/data_sources/remote/my_data_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/my_data/data/models/upload_avatar_response.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/edit_profile_request_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/upload_avatar_response_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/repos/my_data_repo_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: MyDataRepoContract)
class MyDataRepoImpl implements MyDataRepoContract{
  final MyDataRemoteDataSourceContract _dataSourceContract;
  MyDataRepoImpl(this._dataSourceContract);
  @override
  Future<BaseResponse<UserProfileEntity>> editProfile(EditProfileRequestEntity request) async{
    final res=await _dataSourceContract.editProfile(request.toDto());
    switch(res){
      
      case SuccessResponse<UserProfileDto>():
        return SuccessResponse<UserProfileEntity>(data: res.data.toEntity());
      case ErrorResponse<UserProfileDto>():
        return ErrorResponse<UserProfileEntity>(error: res.error);
    }
  }

  @override
  Future<BaseResponse<UploadAvatarResponseEntity>> uploadAvatar(File avatar) async{
    final res=await _dataSourceContract.uploadAvatar(avatar);
    switch(res){
      
      case SuccessResponse<UploadAvatarResponse>():
        return SuccessResponse<UploadAvatarResponseEntity>(data: res.data.toEntity());
      case ErrorResponse<UploadAvatarResponse>():
        return ErrorResponse<UploadAvatarResponseEntity>(error: res.error);
    }
  }

}