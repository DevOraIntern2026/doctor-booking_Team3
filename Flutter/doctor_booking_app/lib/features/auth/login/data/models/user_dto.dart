import 'package:doctor_booking_app/features/auth/register/domain/entities/user_entity.dart';
import 'package:json_annotation/json_annotation.dart';
part 'user_dto.g.dart';
@JsonSerializable()
class UserDto {
    @JsonKey(name: "id")
    String? id;
    @JsonKey(name: "full_name")
    String? fullName;
    @JsonKey(name: "email")
    String? email;
    @JsonKey(name: "role")
    String? role;

    UserDto({
        this.id,
        this.fullName,
        this.email,
        this.role,
    });

    factory UserDto.fromJson(Map<String, dynamic> json) => _$UserDtoFromJson(json);

    Map<String, dynamic> toJson() => _$UserDtoToJson(this);
    UserEntity toEntity(){
      return UserEntity(
        id: id,
        username: fullName,
        email: email
      );
    }
}