import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';
import 'package:doctor_booking_app/features/doctor_profile/api/api_client/doctor_profile_api_client.dart';
import 'package:doctor_booking_app/features/doctor_profile/data/models/book_appointment_request_dto.dart';
import 'package:doctor_booking_app/features/doctor_profile/data/models/get_doctor_schedule_response.dart';
import 'package:injectable/injectable.dart';

import '../../../data/models/doctor_profile_dto.dart';
import '../../../data/data_sources/remote/doctor_profile_remote_data_source_contract.dart';

@Injectable(as: DoctorProfileRemoteDataSourceContract)
class DoctorProfileRemoteDataSourceImpl
    implements DoctorProfileRemoteDataSourceContract {
  final DoctorProfileApiClient _apiClient;

  DoctorProfileRemoteDataSourceImpl(this._apiClient);

  @override
  Future<BaseResponse<DoctorProfileDto>> getDoctorProfile(
      String doctorId,
      ) async {
    try {
      final response = await _apiClient.getDoctorProfile(doctorId);
      final doctor = response.data;

      if (!response.success || doctor == null) {
        return ErrorResponse<DoctorProfileDto>(
          error: const RemoteException(
            message: 'Doctor profile data is unavailable',
          ),
        );
      }

      return SuccessResponse<DoctorProfileDto>(
        data: doctor,
      );
    } on Exception catch (e) {
      return ErrorResponse<DoctorProfileDto>(
        error: RemoteException.fromDioError(e),
      );
    }
  }

  @override
  Future<BaseResponse<DoctorScheduleDto>> getDoctorSchedule(
      String doctorId,
      ) async {
    try {
      final response = await _apiClient.getDoctorSchedule(doctorId);
      final schedule = response.data;

      if (!response.success || schedule == null) {
        return ErrorResponse<DoctorScheduleDto>(
          error: const RemoteException(
            message: 'Doctor schedule data is unavailable',
          ),
        );
      }

      return SuccessResponse<DoctorScheduleDto>(
        data: schedule,
      );
    } on Exception catch (e) {
      return ErrorResponse<DoctorScheduleDto>(
        error: RemoteException.fromDioError(e),
      );
    }
  }

  @override
  Future<BaseResponse<AppointmentDto>> bookAppointment(
      BookAppointmentRequestDto request,
      ) async {
    try {
      final response = await _apiClient.bookAppointment(request);
      final appointment = response.data;

      if (appointment == null) {
        return ErrorResponse<AppointmentDto>(
          error: RemoteException(
            message: response.message ?? 'Booking failed',
          ),
        );
      }

      return SuccessResponse<AppointmentDto>(
        data: appointment,
      );
    } on Exception catch (e) {
      return ErrorResponse<AppointmentDto>(
        error: RemoteException.fromDioError(e),
      );
    }
  }
}
