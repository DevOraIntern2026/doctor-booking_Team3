import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/auth/login/domain/repos/login_repo_contract.dart';
import 'package:doctor_booking_app/features/auth/register/domain/entities/user_entity.dart';
import 'package:injectable/injectable.dart';
@injectable
class GoogleLoginUseCase {
  final LoginRepoContract _contract;
  GoogleLoginUseCase(this._contract);
  Future<BaseResponse<UserEntity>> call() async{
    return _contract.loginWithGoogle();
  }
}