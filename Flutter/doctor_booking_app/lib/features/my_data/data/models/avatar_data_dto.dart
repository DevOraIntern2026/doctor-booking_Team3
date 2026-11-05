import 'package:doctor_booking_app/features/my_data/domain/entities/avatar_data_entity.dart';
import 'package:json_annotation/json_annotation.dart';
part 'avatar_data_dto.g.dart';
@JsonSerializable()
class AvatarDataDto {
    @JsonKey(name: "avatar_url")
    String? avatarUrl;

    AvatarDataDto({
        this.avatarUrl,
    });

    factory AvatarDataDto.fromJson(Map<String, dynamic> json) => _$AvatarDataDtoFromJson(json);

    Map<String, dynamic> toJson() => _$AvatarDataDtoToJson(this);
    AvatarDataEntity toEntity(){
      return AvatarDataEntity(
        avatarUrl: avatarUrl
      );
    }
}