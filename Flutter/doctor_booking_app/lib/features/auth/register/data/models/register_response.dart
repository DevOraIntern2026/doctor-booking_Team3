import 'package:doctor_booking_app/features/auth/register/data/models/user_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'register_response.g.dart';
@JsonSerializable()
class RegisterResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;
    @JsonKey(name: "data")
    UserDto? data;

    RegisterResponse({
        this.success,
        this.message,
        this.data,
    });

    factory RegisterResponse.fromJson(Map<String, dynamic> json) => _$RegisterResponseFromJson(json);

    Map<String, dynamic> toJson() => _$RegisterResponseToJson(this);
}


