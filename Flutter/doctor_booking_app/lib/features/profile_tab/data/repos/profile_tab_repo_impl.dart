import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/features/profile_tab/data/data_sources/remote/profile_tab_remote_data_source_contract.dart';
import 'package:doctor_booking_app/features/profile_tab/domain/repos/profile_tab_repo_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: ProfileTabRepoContract)
class ProfileTabRepoImpl implements ProfileTabRepoContract{
  final ProfileTabRemoteDataSourceContract _dataSourceContract;
  ProfileTabRepoImpl(this._dataSourceContract);
  @override
  Future<BaseResponse<void>> logout() async{
    return await _dataSourceContract.logout();
  }

}