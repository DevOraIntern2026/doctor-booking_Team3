import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/auth/register/api/api_client/register_api_client.dart';
import 'package:doctor_booking_app/features/auth/register/data/data_sources/remote/register_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/register_request_dto.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/register_response.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/user_dto.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: RegisterRemoteDataSourceContract)
class RegisterRemoteDataSourceImpl implements RegisterRemoteDataSourceContract{
  final RegisterApiClient _apiClient;
  RegisterRemoteDataSourceImpl(this._apiClient);
  @override
  Future<BaseResponse<UserDto>> register(RegisterRequestDto request) async{
    try{
      RegisterResponse response=await _apiClient.register(request);
      return SuccessResponse<UserDto>(data: response.data!);
    }catch(e){
      return ErrorResponse<UserDto>(error: RemoteException.fromDioError(e as Exception));
    }
  }

}