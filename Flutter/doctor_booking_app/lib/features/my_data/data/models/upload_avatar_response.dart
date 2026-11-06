import 'package:doctor_booking_app/features/my_data/data/models/avatar_data_dto.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/upload_avatar_response_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'upload_avatar_response.g.dart';

@JsonSerializable()
class UploadAvatarResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "message")
    String? message;
    @JsonKey(name: "data")
    AvatarDataDto? data;

    UploadAvatarResponse({
        this.success,
        this.message,
        this.data,
    });

    factory UploadAvatarResponse.fromJson(Map<String, dynamic> json) => _$UploadAvatarResponseFromJson(json);

    Map<String, dynamic> toJson() => _$UploadAvatarResponseToJson(this);
    UploadAvatarResponseEntity toEntity(){
      return UploadAvatarResponseEntity(
        success: success,
        message: message,
        avatarDataEntity: data?.toEntity()
      );
    }
}


