import 'package:json_annotation/json_annotation.dart';

part 'verify_reset_code_request_dto.g.dart';
@JsonSerializable()
class VerifyResetCodeRequestDto {
    @JsonKey(name: "email")
    String? email;
    @JsonKey(name: "otp")
    String? otp;

    VerifyResetCodeRequestDto({
        this.email,
        this.otp,
    });

    factory VerifyResetCodeRequestDto.fromJson(Map<String, dynamic> json) => _$VerifyResetCodeRequestDtoFromJson(json);

    Map<String, dynamic> toJson() => _$VerifyResetCodeRequestDtoToJson(this);
}
