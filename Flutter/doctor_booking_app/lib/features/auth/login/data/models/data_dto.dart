import 'package:doctor_booking_app/features/auth/login/data/models/user_dto.dart';
import 'package:json_annotation/json_annotation.dart';
part 'data_dto.g.dart';
@JsonSerializable()
class DataDto {
    @JsonKey(name: "token")
    String? token;
    @JsonKey(name: "user")
    UserDto? user;

    DataDto({
        this.token,
        this.user,
    });

    factory DataDto.fromJson(Map<String, dynamic> json) => _$DataDtoFromJson(json);

    Map<String, dynamic> toJson() => _$DataDtoToJson(this);
}