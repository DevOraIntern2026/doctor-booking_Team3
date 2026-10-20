import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/auth/login/api/api_client/login_api_client.dart';
import 'package:doctor_booking_app/features/auth/login/data/data_sources/remote/login_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/google_sign_in_request_dto.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/login_request_dto.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/login_response.dart';
import 'package:doctor_booking_app/features/auth/login/data/models/user_dto.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: LoginRemoteDataSourceContract)
class LoginRemoteDataSourceImpl implements LoginRemoteDataSourceContract{
  final LoginApiClient _apiClient;
  LoginRemoteDataSourceImpl(this._apiClient);
  @override
  Future<BaseResponse<UserDto>> login(LoginRequestDto request) async{
    try{
      LoginResponse response=await _apiClient.login(request);
      return SuccessResponse<UserDto>(data: response.data!.user!);
    }catch(e){
      return ErrorResponse<UserDto>(error: RemoteException.fromDioError(e as Exception));
    }
  }

  @override
  Future<BaseResponse<UserDto>> loginWithGoogle(String idToken) async{
    try {
      final response = await _apiClient.loginWithGoogle(
        GoogleSignInRequestDto(idToken: idToken),
      );
      return SuccessResponse<UserDto>(data: response.data!.user!);
    } catch (e) {
      return ErrorResponse<UserDto>(error: RemoteException.fromDioError(e as Exception));
    } 
  }
}