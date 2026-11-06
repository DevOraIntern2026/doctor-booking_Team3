import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/edit_profile_request_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/repos/my_data_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class EditProfileUseCase {
  final MyDataRepoContract _repoContract;
  EditProfileUseCase(this._repoContract);
  Future<BaseResponse<UserProfileEntity>> call(EditProfileRequestEntity request)async{
    return _repoContract.editProfile(request);
  }
}