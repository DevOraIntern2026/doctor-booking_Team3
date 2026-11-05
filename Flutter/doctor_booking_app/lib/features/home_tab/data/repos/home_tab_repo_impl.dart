import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/data/data_sources/remote/home_tab_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/doctor_dto.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/speciality_dto.dart';
import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/repos/home_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: HomeTabRepoContract)
class HomeTabRepoImpl implements HomeTabRepoContract {
  final HomeTabRemoteDataSourceContract _remoteDataSource;

  HomeTabRepoImpl(this._remoteDataSource);

  @override
  Future<BaseResponse<List<DoctorEntity>>> getAvailableDoctors() async {
    final res=await _remoteDataSource.getAvailableDoctors();
    switch(res){
      
      case SuccessResponse<List<DoctorDto>>():
        final entities=res.data.map((dto) => dto.toEntity()).toList();
        return SuccessResponse<List<DoctorEntity>>(data: entities);
      case ErrorResponse<List<DoctorDto>>():
        return ErrorResponse<List<DoctorEntity>>(error: res.error);
    }
  }

  @override
  Future<BaseResponse<UserProfileEntity>> getProfile() async {
    final res=await _remoteDataSource.getProfile();
    switch(res){
      
      case SuccessResponse<UserProfileDto>():
        return SuccessResponse<UserProfileEntity>(data: res.data.toEntity());
      case ErrorResponse<UserProfileDto>():
        return ErrorResponse<UserProfileEntity>(error: res.error);
    }
  }

  @override
  Future<BaseResponse<List<SpecialityEntity>>> getSpecialities() async {
    final res=await _remoteDataSource.getSpecialities();
    switch(res){
      
      case SuccessResponse<List<SpecialityDto>>():
        final entities=res.data.map((dto) => dto.toEntity()).toList();
        return SuccessResponse<List<SpecialityEntity>>(data: entities);
      case ErrorResponse<List<SpecialityDto>>():
        return ErrorResponse<List<SpecialityEntity>>(error: res.error);
    }
  }
}