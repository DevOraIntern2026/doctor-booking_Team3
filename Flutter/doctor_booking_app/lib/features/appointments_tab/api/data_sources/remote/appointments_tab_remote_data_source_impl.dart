import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/appointments_tab/api/api_client/appointments_tab_api_client.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/data_sources/remote/appointments_tab_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: AppointMentsTabRemoteDataSourceContract)
class AppointmentsTabRemoteDataSourceImpl implements AppointMentsTabRemoteDataSourceContract {
  final AppointmentsTabApiClient _apiClient;
  AppointmentsTabRemoteDataSourceImpl(this._apiClient);
  @override
  Future<BaseResponse<List<AppointmentDto>>> getAppointments({String? tab}) async {
    try{
      final response = await _apiClient.getAppointments(tab);
      return SuccessResponse<List<AppointmentDto>>(data: response.data!);
    }catch(e){
      return ErrorResponse<List<AppointmentDto>>(error: RemoteException.fromDioError(e as Exception));
    }
  }
}