import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/auth/register/data/data_sources/remote/register_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/auth/register/data/models/user_dto.dart';
import 'package:doctor_booking_app/features/auth/register/domain/entities/register_request_entity.dart';
import 'package:doctor_booking_app/features/auth/register/domain/entities/user_entity.dart';
import 'package:doctor_booking_app/features/auth/register/domain/repos/register_repo_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: RegisterRepoContract)
class RegisterRepoImpl implements RegisterRepoContract{
  final RegisterRemoteDataSourceContract _dataSourceContract;
  RegisterRepoImpl(this._dataSourceContract);
  @override
  Future<BaseResponse<UserEntity>> register(RegisterRequestEntity request) async{
    final response=await _dataSourceContract.register(request.toDto());
    switch(response){
      
      case SuccessResponse<UserDto>():
        return SuccessResponse<UserEntity>(data: response.data.toEntity());
      case ErrorResponse<UserDto>():
        return ErrorResponse<UserEntity>(error: response.error);
    }
  }

}