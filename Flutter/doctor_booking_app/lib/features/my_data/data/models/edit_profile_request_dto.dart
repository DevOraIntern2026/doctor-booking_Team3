import 'package:json_annotation/json_annotation.dart';

part 'edit_profile_request_dto.g.dart';



// includeIfNull: false عشان الخانات الفاضية (زي الموبايل) متتبعتش null وتمسح القيمة.
@JsonSerializable(includeIfNull: false)
class EditProfileRequestDto {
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

    EditProfileRequestDto({
        this.fullName,
        this.email,
        this.phone,
        this.gender,
        this.governorate,
    });

    factory EditProfileRequestDto.fromJson(Map<String, dynamic> json) => _$EditProfileRequestDtoFromJson(json);

    Map<String, dynamic> toJson() => _$EditProfileRequestDtoToJson(this);
}
