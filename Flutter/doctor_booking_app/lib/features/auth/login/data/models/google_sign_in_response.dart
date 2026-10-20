import 'package:doctor_booking_app/features/auth/login/data/models/data_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'google_sign_in_response.g.dart';
@JsonSerializable()
class GoogleSignInResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;
    @JsonKey(name: "data")
    DataDto? data;
    GoogleSignInResponse({
        this.success,
        this.message,
        this.data
    });

    factory GoogleSignInResponse.fromJson(Map<String, dynamic> json) => _$GoogleSignInResponseFromJson(json);
}
