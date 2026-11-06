import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/profile_tab/domain/repos/profile_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class LogoutUseCase {
  final ProfileTabRepoContract _repoContract;
  LogoutUseCase(this._repoContract);
  Future<BaseResponse<void>> call() async {
    return _repoContract.logout();
  }
}