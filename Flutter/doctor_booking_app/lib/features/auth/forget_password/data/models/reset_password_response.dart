import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/reset_password_response_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'reset_password_response.g.dart';

@JsonSerializable()
class ResetPasswordResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;

    ResetPasswordResponse({
        this.success,
        this.message,
    });

    factory ResetPasswordResponse.fromJson(Map<String, dynamic> json) => _$ResetPasswordResponseFromJson(json);

    Map<String, dynamic> toJson() => _$ResetPasswordResponseToJson(this);
    ResetPasswordResponseEntity toEntity(){
      return ResetPasswordResponseEntity(
        success: success,
        message: message
      );
    }
}
