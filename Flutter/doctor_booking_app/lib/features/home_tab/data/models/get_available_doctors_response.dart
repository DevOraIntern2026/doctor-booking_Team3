import 'package:doctor_booking_app/features/home_tab/data/models/doctor_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'get_available_doctors_response.g.dart';
@JsonSerializable()
class GetAvailableDoctorsResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "count")
    int? count;
    @JsonKey(name: "data")
    List<DoctorDto>? data;

    GetAvailableDoctorsResponse({
        this.success,
        this.count,
        this.data,
    });

    factory GetAvailableDoctorsResponse.fromJson(Map<String, dynamic> json) => _$GetAvailableDoctorsResponseFromJson(json);

    Map<String, dynamic> toJson() => _$GetAvailableDoctorsResponseToJson(this);
}


