import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'edit_profile_response.g.dart';


@JsonSerializable()
class EditProfileResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;
    @JsonKey(name: "data")
    UserProfileDto? data;

    EditProfileResponse({
        this.success,
        this.message,
        this.data,
    });

    factory EditProfileResponse.fromJson(Map<String, dynamic> json) => _$EditProfileResponseFromJson(json);

    Map<String, dynamic> toJson() => _$EditProfileResponseToJson(this);
}