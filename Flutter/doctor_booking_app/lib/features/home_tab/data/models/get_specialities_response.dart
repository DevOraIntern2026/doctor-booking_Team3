import 'package:doctor_booking_app/features/home_tab/data/models/speciality_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'get_specialities_response.g.dart';
@JsonSerializable()
class GetSpecialitiesResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "count")
    int? count;
    @JsonKey(name: "data")
    List<SpecialityDto>? data;

    GetSpecialitiesResponse({
        this.success,
        this.count,
        this.data,
    });

    factory GetSpecialitiesResponse.fromJson(Map<String, dynamic> json) => _$GetSpecialitiesResponseFromJson(json);

    Map<String, dynamic> toJson() => _$GetSpecialitiesResponseToJson(this);
}


