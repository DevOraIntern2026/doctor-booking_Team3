import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/config/errors/google_sign_in_cancelled_exception.dart';
import 'package:doctor_booking_app/features/auth/login/data/data_sources/remote/google_auth_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/login/data/data_sources/remote/login_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/user_dto.dart';
import 'package:doctor_booking_app/features/auth/login/domain/entities/login_request_entity.dart';
import 'package:doctor_booking_app/features/auth/login/domain/repos/login_repo_contract.dart';
import 'package:doctor_booking_app/features/auth/register/domain/entities/user_entity.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: LoginRepoContract)
class LoginRepoImpl implements LoginRepoContract{
  final LoginRemoteDataSourceContract _dataSourceContract;
  final GoogleAuthDataSourceContract _googleAuthDataSourceContract;
  LoginRepoImpl(this._dataSourceContract,this._googleAuthDataSourceContract);
  @override
  Future<BaseResponse<UserEntity>> login(LoginRequestEntity request) async{
    final response=await _dataSourceContract.login(request.toDto());
    switch(response){
      
      case SuccessResponse<UserDto>():
        return SuccessResponse<UserEntity>(data: response.data.toEntity());
      case ErrorResponse<UserDto>():
        return ErrorResponse<UserEntity>(error: response.error);
    }
  }

  @override
  Future<BaseResponse<UserEntity>> loginWithGoogle() async{
    try {
      final idToken = await _googleAuthDataSourceContract.getIdToken();
      final response = await _dataSourceContract.loginWithGoogle(idToken);

      switch (response) {
        case SuccessResponse<UserDto>():
          return SuccessResponse<UserEntity>(data: response.data.toEntity());
        case ErrorResponse<UserDto>():
          return ErrorResponse<UserEntity>(error: response.error);
      }
    } on GoogleSignInCancelledException {
      return ErrorResponse<UserEntity>(
        error: RemoteException(message: 'Google sign-in was cancelled'),
      );
    } on GoogleSignInFailedException catch (e) {
      return ErrorResponse<UserEntity>(
        error: RemoteException(message: e.message),
      );
    } catch (e) {
      return ErrorResponse<UserEntity>(
        error: RemoteException(message: 'Google sign-in failed: $e'),
      );
    }
  }

  

}