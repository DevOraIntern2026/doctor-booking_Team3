import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:json_annotation/json_annotation.dart';
part 'user_profile_dto.g.dart';
@JsonSerializable()
class UserProfileDto {
    @JsonKey(name: "id")
    String? id;
    @JsonKey(name: "full_name")
    String? fullName;
    @JsonKey(name: "email")
    String? email;
    @JsonKey(name: "phone")
    String? phone;
    @JsonKey(name: "gender")
    String? gender;
    @JsonKey(name: "governorate")
    String? governorate;
    @JsonKey(name: "role")
    String? role;
    @JsonKey(name: "created_at")
    DateTime? createdAt;
    @JsonKey(name: "avatar")
    dynamic avatar;

    UserProfileDto({
        this.id,
        this.fullName,
        this.email,
        this.phone,
        this.gender,
        this.governorate,
        this.role,
        this.createdAt,
        this.avatar,
    });

    factory UserProfileDto.fromJson(Map<String, dynamic> json) => _$UserProfileDtoFromJson(json);

    Map<String, dynamic> toJson() => _$UserProfileDtoToJson(this);
    UserProfileEntity toEntity() {
      return UserProfileEntity(
        id: id,
        fullName: fullName,
        email: email,
        phone: phone,
        gender: gender,
        governorate: governorate,
        role: role,
        createdAt: createdAt,
        avatar: avatar,
      );
    }
}