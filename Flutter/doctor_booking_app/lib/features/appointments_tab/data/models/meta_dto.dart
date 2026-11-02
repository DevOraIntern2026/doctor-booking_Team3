import 'package:doctor_booking_app/features/appointments_tab/domain/entities/meta_entity.dart';
import 'package:json_annotation/json_annotation.dart';

part 'meta_dto.g.dart';

@JsonSerializable()
class MetaDto {
    @JsonKey(name: "page")
    int? page;
    @JsonKey(name: "limit")
    int? limit;
    @JsonKey(name: "total")
    int? total;
    @JsonKey(name: "total_pages")
    int? totalPages;

    MetaDto({
        this.page,
        this.limit,
        this.total,
        this.totalPages,
    });

    factory MetaDto.fromJson(Map<String, dynamic> json) => _$MetaDtoFromJson(json);

    Map<String, dynamic> toJson() => _$MetaDtoToJson(this);
    MetaEntity toEntity() {
      return MetaEntity(
        page: page,
        limit: limit,
        total: total,
        totalPages: totalPages,
      );
    }
}
