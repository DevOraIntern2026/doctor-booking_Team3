import 'package:doctor_booking_app/config/base_state/base_state.dart';
import 'package:doctor_booking_app/features/auth/register/domain/entities/user_entity.dart';

class LoginStates {
  BaseState<UserEntity>? loginUserState;
  bool? isPasswordHidden;
  BaseState<UserEntity>? googleState;
  LoginStates({this.loginUserState,this.isPasswordHidden=true,this.googleState});
  LoginStates copyWith({
    BaseState<UserEntity>? loginUserState,
    bool? isPasswordHidden,
    BaseState<UserEntity>? googleState
  }){
    return LoginStates(
      loginUserState: loginUserState ?? this.loginUserState,
      isPasswordHidden: isPasswordHidden ?? this.isPasswordHidden,
      googleState: googleState ?? this.googleState
    );
  }
}