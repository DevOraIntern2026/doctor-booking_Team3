import 'package:doctor_booking_app/features/appointments_tab/data/models/appointment_dto.dart';
import 'package:doctor_booking_app/features/appointments_tab/data/models/meta_dto.dart';
import 'package:json_annotation/json_annotation.dart';

part 'get_user_appointments_response.g.dart';
@JsonSerializable()
class GetUserAppointmentsResponse {
    @JsonKey(name: "success")
    bool? success;
    @JsonKey(name: "data")
    List<AppointmentDto>? data;
    @JsonKey(name: "meta")
    MetaDto? meta;

    GetUserAppointmentsResponse({
        this.success,
        this.data,
        this.meta,
    });

    factory GetUserAppointmentsResponse.fromJson(Map<String, dynamic> json) => _$GetUserAppointmentsResponseFromJson(json);

    Map<String, dynamic> toJson() => _$GetUserAppointmentsResponseToJson(this);
}

