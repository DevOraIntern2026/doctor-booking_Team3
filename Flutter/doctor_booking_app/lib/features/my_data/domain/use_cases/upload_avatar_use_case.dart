import 'dart:io';

import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/upload_avatar_response_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/repos/my_data_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class UploadAvatarUseCase {
  final MyDataRepoContract _repoContract;
  UploadAvatarUseCase(this._repoContract);
  Future<BaseResponse<UploadAvatarResponseEntity>> call(File avatar)async{
    return _repoContract.uploadAvatar(avatar);
  }
}