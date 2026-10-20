sealed class VerifyResetCodeEvents {}
class VerifyResetCodeUserEvent extends VerifyResetCodeEvents{
  final String email;
  final String resetCode;
  VerifyResetCodeUserEvent(this.email,this.resetCode);
}
class VerifyResetCodeClearErrorEvent extends VerifyResetCodeEvents {}