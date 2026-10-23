sealed class ResetPasswordEvents {}
class ResetPasswordUserEvent extends ResetPasswordEvents{
  final String email;
  final String newPassword;
  final String confirmNewPassword;
  ResetPasswordUserEvent(this.email,this.newPassword,this.confirmNewPassword);
}
class TogglePasswordVisibilityEvent extends ResetPasswordEvents{}
class ToggleConfirmPasswordVisibilityEvent extends ResetPasswordEvents{}