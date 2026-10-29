import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/repos/home_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class GetAvailableDoctorsUseCase {
  final HomeTabRepoContract _homeTabRepoContract;

  GetAvailableDoctorsUseCase(this._homeTabRepoContract);
  Future<BaseResponse<List<DoctorEntity>>> call() async {
    return _homeTabRepoContract.getAvailableDoctors();
  }
}