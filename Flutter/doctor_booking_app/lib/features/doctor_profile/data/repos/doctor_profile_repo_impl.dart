import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/data/models/book_appointment_request_dto.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/repos/doctor_profile_repo_contract.dart';
import 'package:injectable/injectable.dart';
import '../../domain/entities/doctor_schedule_entity.dart';
import '../data_sources/remote/doctor_profile_remote_data_source_contract.dart';
import '../models/doctor_profile_dto.dart';
import '../models/get_doctor_schedule_response.dart';

@Injectable(as: DoctorProfileRepoContract)
class DoctorProfileRepoImpl implements DoctorProfileRepoContract {
  final DoctorProfileRemoteDataSourceContract _remoteDataSource;

  DoctorProfileRepoImpl(this._remoteDataSource);

  @override
  Future<BaseResponse<DoctorProfileEntity>> getDoctorProfile(
      String doctorId,
      ) async {
    final response = await _remoteDataSource.getDoctorProfile(doctorId);

    switch (response) {
      case SuccessResponse<DoctorProfileDto>():
        return SuccessResponse<DoctorProfileEntity>(
          data: response.data.toEntity(),
        );

      case ErrorResponse<DoctorProfileDto>():
        return ErrorResponse<DoctorProfileEntity>(
          error: response.error,
        );
    }
  }

  @override
  Future<BaseResponse<DoctorScheduleEntity>> getDoctorSchedule(
      String doctorId,
      ) async {
    final response = await _remoteDataSource.getDoctorSchedule(doctorId);

    switch (response) {
      case SuccessResponse<DoctorScheduleDto>():
        return SuccessResponse<DoctorScheduleEntity>(
          data: response.data.toEntity(),
        );

      case ErrorResponse<DoctorScheduleDto>():
        return ErrorResponse<DoctorScheduleEntity>(
          error: response.error,
        );
    }
  }

  @override
  Future<BaseResponse<AppointmentEntity>> bookAppointment({
    required String doctorId,
    required String appointmentDate,
    required String appointmentTime,
    String? notes,
    bool useInsurance = false,
  }) async {
    final request = BookAppointmentRequestDto(
      doctorId: doctorId,
      appointmentDate: appointmentDate,
      appointmentTime: appointmentTime,
      notes: notes,
      useInsurance: useInsurance,
    );

    final response = await _remoteDataSource.bookAppointment(request);

    switch (response) {
      case SuccessResponse<AppointmentDto>():
        return SuccessResponse<AppointmentEntity>(
          data: response.data.toEntity(),
        );

      case ErrorResponse<AppointmentDto>():
        return ErrorResponse<AppointmentEntity>(
          error: response.error,
        );
    }
  }
}
