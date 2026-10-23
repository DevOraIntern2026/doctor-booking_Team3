import 'package:json_annotation/json_annotation.dart';

part 'google_sign_in_request_dto.g.dart';
@JsonSerializable()
class GoogleSignInRequestDto {
    @JsonKey(name: "id_token")
    String? idToken;

    GoogleSignInRequestDto({
        this.idToken,
    });

    factory GoogleSignInRequestDto.fromJson(Map<String, dynamic> json) => _$GoogleSignInRequestDtoFromJson(json);

    Map<String, dynamic> toJson() => _$GoogleSignInRequestDtoToJson(this);
}
