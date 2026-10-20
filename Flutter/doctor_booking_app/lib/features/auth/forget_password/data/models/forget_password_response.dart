import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/forget_password_response_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'forget_password_response.g.dart';
@JsonSerializable()
class ForgetPasswordResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;

    ForgetPasswordResponse({
        this.success,
        this.message,
    });

    factory ForgetPasswordResponse.fromJson(Map<String, dynamic> json) => _$ForgetPasswordResponseFromJson(json);

    Map<String, dynamic> toJson() => _$ForgetPasswordResponseToJson(this);
    ForgetPasswordResponseEntity toEntity(){
      return ForgetPasswordResponseEntity(
        success: success,
        message: message
      );
    }
}
