import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/repos/appointments_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class GetPastAppointmentsUseCase {
  final AppointmentsTabRepoContract _appointmentsTabRepo;
  GetPastAppointmentsUseCase(this._appointmentsTabRepo);
  Future<BaseResponse<List<AppointmentEntity>>> call() async {
    return _appointmentsTabRepo.getAppointments(tab: 'past');
  }
}