sealed class RegisterEvents {}
class RegisterUserEvent extends RegisterEvents{
  final String name;
  final String email;
  final String password;
  RegisterUserEvent(this.name,this.email,this.password);
}
class TogglePasswordVisibilityEvent extends RegisterEvents{}
class ToggleConfirmPasswordVisibilityEvent extends RegisterEvents{}
class ToggleAgreementCheckboxEvent extends RegisterEvents {}
class GoogleSigninUserEvent extends RegisterEvents{}