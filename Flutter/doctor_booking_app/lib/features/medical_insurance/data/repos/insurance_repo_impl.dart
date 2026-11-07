import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/add_insurance_request_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/repos/insurance_repo_contract.dart';
import 'package:injectable/injectable.dart';

import '../data_sources/remote/insurance_remote_data_source_contract.dart';
import '../models/add_insurance_request_dto.dart';
import '../models/insurance_dto.dart';

@Injectable(as: InsuranceRepoContract)
class InsuranceRepoImpl implements InsuranceRepoContract {
  final InsuranceRemoteDataSourceContract _remoteDataSource;

  InsuranceRepoImpl(this._remoteDataSource);

  @override
  Future<BaseResponse<InsuranceEntity?>> getInsurance() async {
    final response = await _remoteDataSource.getInsurance();

    switch (response) {
      case SuccessResponse<InsuranceDto?>():
        return SuccessResponse<InsuranceEntity?>(
          data: response.data?.toEntity(),
        );
      case ErrorResponse<InsuranceDto?>():
        return ErrorResponse<InsuranceEntity?>(error: response.error);
    }
  }

  @override
  Future<BaseResponse<InsuranceEntity>> addInsurance(
    AddInsuranceRequestEntity request,
  ) async {
    return _toEntity(
      await _remoteDataSource.addInsurance(
        AddInsuranceRequestDto.fromEntity(request),
      ),
    );
  }

  @override
  Future<BaseResponse<InsuranceEntity>> updateInsurance(
    AddInsuranceRequestEntity request,
  ) async {
    return _toEntity(
      await _remoteDataSource.updateInsurance(
        AddInsuranceRequestDto.fromEntity(request),
      ),
    );
  }

  @override
  Future<BaseResponse<void>> deleteInsurance() {
    return _remoteDataSource.deleteInsurance();
  }

  BaseResponse<InsuranceEntity> _toEntity(BaseResponse<InsuranceDto> response) {
    switch (response) {
      case SuccessResponse<InsuranceDto>():
        return SuccessResponse<InsuranceEntity>(data: response.data.toEntity());
      case ErrorResponse<InsuranceDto>():
        return ErrorResponse<InsuranceEntity>(error: response.error);
    }
  }
}
