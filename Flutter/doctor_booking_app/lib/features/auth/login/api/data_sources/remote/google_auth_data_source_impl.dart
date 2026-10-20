import 'package:doctor_booking_app/config/errors/google_sign_in_cancelled_exception.dart';
import 'package:doctor_booking_app/features/auth/login/data/data_sources/remote/google_auth_data_source_contract.dart';
import 'package:google_sign_in/google_sign_in.dart';
import 'package:injectable/injectable.dart';
@Injectable(as: GoogleAuthDataSourceContract)
class GoogleAuthDataSourceImpl implements GoogleAuthDataSourceContract{
  @override
  Future<String> getIdToken() async{
    try {
      final account = await GoogleSignIn.instance.authenticate();
      final idToken = account.authentication.idToken;

      if (idToken == null || idToken.isEmpty) {
        throw GoogleSignInFailedException('Google id_token is null');
      }
      return idToken;
    } on GoogleSignInException catch (e) {
      if (e.code == GoogleSignInExceptionCode.canceled) {
        throw GoogleSignInCancelledException();
      }
      throw GoogleSignInFailedException(e.description ?? 'Google sign-in failed');
    }
  }

}