import 'package:doctor_booking_app/features/home_tab/data/models/user_profile_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'get_profile_response.g.dart';
@JsonSerializable()
class GetProfileResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "data")
    UserProfileDto? data;

    GetProfileResponse({
        this.success,
        this.data,
    });

    factory GetProfileResponse.fromJson(Map<String, dynamic> json) => _$GetProfileResponseFromJson(json);

    Map<String, dynamic> toJson() => _$GetProfileResponseToJson(this);
}


