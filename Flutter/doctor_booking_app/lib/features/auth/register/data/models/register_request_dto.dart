import 'package:json_annotation/json_annotation.dart';

part 'register_request_dto.g.dart';


@JsonSerializable()
class RegisterRequestDto {
    @JsonKey(name: "full_name")
    String? fullName;
    @JsonKey(name: "email")
    String? email;
    @JsonKey(name: "password")
    String? password;
    RegisterRequestDto({
        this.fullName,
        this.email,
        this.password,
    });

    factory RegisterRequestDto.fromJson(Map<String, dynamic> json) => _$RegisterRequestDtoFromJson(json);

    Map<String, dynamic> toJson() => _$RegisterRequestDtoToJson(this);
}
