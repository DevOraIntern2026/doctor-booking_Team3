import 'package:doctor_booking_app/config/base_response/base_response.dart';
import 'package:doctor_booking_app/config/caching_module/secure_storage_service.dart';
import 'package:doctor_booking_app/config/errors/app_exception.dart';
import 'package:doctor_booking_app/features/profile_tab/api/api_client/profile_tab_api_client.dart';
import 'package:doctor_booking_app/features/profile_tab/data/data_sources/remote/profile_tab_remote_data_source_contract.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: ProfileTabRemoteDataSourceContract)
class ProfileTabRemoteDataSourceImpl implements ProfileTabRemoteDataSourceContract{
  final ProfileTabApiClient _apiClient;
  final SecureStorageService _secureStorage;
  ProfileTabRemoteDataSourceImpl(this._apiClient,this._secureStorage);
  @override
  Future<BaseResponse<void>> logout() async{
    try {
      await _apiClient.logout();
      await _secureStorage.deleteToken();
      return SuccessResponse(data: null);
    } on Exception catch (e) {
      // حتى لو الطلب فشل بنمسح التوكن، فالمستخدم بيعتبر خرج.
      await _secureStorage.deleteToken();
      return ErrorResponse(error: RemoteException.fromDioError(e));
    }
  }

}