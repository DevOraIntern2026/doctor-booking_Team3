import 'package:doctor_booking_app/features/auth/forget_password/domain/entities/verify_reset_code_response_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'verify_reset_code_response.g.dart';

@JsonSerializable()
class VerifyResetCodeResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;

    VerifyResetCodeResponse({
        this.success,
        this.message,
    });

    factory VerifyResetCodeResponse.fromJson(Map<String, dynamic> json) => _$VerifyResetCodeResponseFromJson(json);

    Map<String, dynamic> toJson() => _$VerifyResetCodeResponseToJson(this);
    VerifyResetCodeResponseEntity toEntity(){
      return VerifyResetCodeResponseEntity(
        message: message,
      );
    }
}
