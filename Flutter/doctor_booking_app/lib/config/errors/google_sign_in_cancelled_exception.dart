class GoogleSignInCancelledException implements Exception{}
class GoogleSignInFailedException implements Exception {
  final String message;
  GoogleSignInFailedException(this.message);
}