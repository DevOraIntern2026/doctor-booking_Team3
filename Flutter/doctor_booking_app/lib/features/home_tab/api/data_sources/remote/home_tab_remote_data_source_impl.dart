import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/home_tab/api/api_client/home_tab_api_client.dart';
import 'package:doctor_booking_app/features/home_tab/data/data_sources/remote/home_tab_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/doctor_dto.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/speciality_dto.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: HomeTabRemoteDataSourceContract)
class HomeTabRemoteDataSourceImpl implements HomeTabRemoteDataSourceContract {
  final HomeTabApiClient _apiClient;
  HomeTabRemoteDataSourceImpl(this._apiClient);
  @override
  Future<BaseResponse<List<DoctorDto>>> getAvailableDoctors() async {
    try{
      final response=await _apiClient.getAvailableDoctors();
      return SuccessResponse<List<DoctorDto>>(data: response.data!);
    }catch(e){
      return ErrorResponse<List<DoctorDto>>(error: RemoteException.fromDioError(e as Exception));
    }
  }

  @override
  Future<BaseResponse<UserProfileDto>> getProfile() async {
    try{
      final response=await _apiClient.getProfile();
      return SuccessResponse<UserProfileDto>(data: response.data!);
    }catch(e){
      return ErrorResponse<UserProfileDto>(error: RemoteException.fromDioError(e as Exception));
    }
  }

  @override
  Future<BaseResponse<List<SpecialityDto>>> getSpecialities() async {
    try{
      final response=await _apiClient.getSpecialities();
      return SuccessResponse<List<SpecialityDto>>(data: response.data!);
    }catch(e){
      return ErrorResponse<List<SpecialityDto>>(error: RemoteException.fromDioError(e as Exception));
    }
  }
} 