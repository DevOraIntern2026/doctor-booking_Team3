import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/repos/doctor_profile_repo_contract.dart';
import 'package:injectable/injectable.dart';

@injectable
class BookAppointmentUseCase {
  final DoctorProfileRepoContract _repository;

  BookAppointmentUseCase(this._repository);

  Future<BaseResponse<AppointmentEntity>> call({
    required String doctorId,
    required String appointmentDate,
    required String appointmentTime,
    String? notes,
    bool useInsurance = false,
  }) {
    return _repository.bookAppointment(
      doctorId: doctorId,
      appointmentDate: appointmentDate,
      appointmentTime: appointmentTime,
      notes: notes,
      useInsurance: useInsurance,
    );
  }
}
