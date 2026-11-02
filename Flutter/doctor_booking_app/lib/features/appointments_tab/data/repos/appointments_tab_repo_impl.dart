import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/data_sources/remote/appointments_tab_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/repos/appointments_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: AppointmentsTabRepoContract)
class AppointmentsTabRepoImpl implements AppointmentsTabRepoContract {
  final AppointMentsTabRemoteDataSourceContract _remoteDataSource;

  AppointmentsTabRepoImpl(this._remoteDataSource);

  @override
  Future<BaseResponse<List<AppointmentEntity>>> getAppointments({String? tab}) async {
    final response = await _remoteDataSource.getAppointments(tab: tab);
    switch(response){
      case SuccessResponse<List<AppointmentDto>> successResponse:
        final appointments = successResponse.data.map((dto) => dto.toEntity()).toList();
        return SuccessResponse<List<AppointmentEntity>>(data: appointments);
      case ErrorResponse<List<AppointmentDto>> errorResponse:
        return ErrorResponse<List<AppointmentEntity>>(error: errorResponse.error);
    }
  }

}