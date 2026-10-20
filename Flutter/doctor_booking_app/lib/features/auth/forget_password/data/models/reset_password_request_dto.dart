import 'package:json_annotation/json_annotation.dart';

part 'reset_password_request_dto.g.dart';

@JsonSerializable()
class ResetPasswordRequestDto {
    @JsonKey(name: "email")
    String? email;
    @JsonKey(name: "new_password")
    String? newPassword;
    @JsonKey(name: "confirm_password")
    String? confirmPassword;

    ResetPasswordRequestDto({
        this.email,
        this.newPassword,
        this.confirmPassword,
    });

    factory ResetPasswordRequestDto.fromJson(Map<String, dynamic> json) => _$ResetPasswordRequestDtoFromJson(json);

    Map<String, dynamic> toJson() => _$ResetPasswordRequestDtoToJson(this);
}
