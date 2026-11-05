import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/repos/doctor_profile_repo_contract.dart';
import 'package:injectable/injectable.dart';

@injectable
class GetDoctorProfileUseCase {
  final DoctorProfileRepoContract _repository;

  GetDoctorProfileUseCase(this._repository);

  Future<BaseResponse<DoctorProfileEntity>> call(String doctorId) {
    return _repository.getDoctorProfile(doctorId);
  }
}