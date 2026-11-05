import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/repos/home_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class GetProfileUseCase {
  final HomeTabRepoContract _homeTabRepoContract;

  GetProfileUseCase(this._homeTabRepoContract);
  Future<BaseResponse<UserProfileEntity>> call() async {
    return _homeTabRepoContract.getProfile();
  }
}