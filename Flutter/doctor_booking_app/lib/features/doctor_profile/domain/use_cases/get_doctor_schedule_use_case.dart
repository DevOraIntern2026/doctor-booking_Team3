import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_schedule_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/repos/doctor_profile_repo_contract.dart';
import 'package:injectable/injectable.dart';

@injectable
class GetDoctorScheduleUseCase {
  final DoctorProfileRepoContract _repository;

  GetDoctorScheduleUseCase(this._repository);

  Future<BaseResponse<DoctorScheduleEntity>> call(String doctorId) {
    return _repository.getDoctorSchedule(doctorId);
  }
}