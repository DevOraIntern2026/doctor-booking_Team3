import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:doctor_booking_app/features/home_tab/domain/repos/home_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@injectable
class GetSpecialitiesUseCase {
  final HomeTabRepoContract _homeTabRepo;

  GetSpecialitiesUseCase(this._homeTabRepo);
  Future<BaseResponse<List<SpecialityEntity>>> call() async {
    return _homeTabRepo.getSpecialities();
  }
}