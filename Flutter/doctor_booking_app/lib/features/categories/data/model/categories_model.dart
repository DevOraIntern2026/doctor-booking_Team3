import 'package:json_annotation/json_annotation.dart';

part 'categories_model.g.dart';

@JsonSerializable()
class CategoriesModel {
  @JsonKey(name: 'success')
  bool? success;
  @JsonKey(name: 'count')
  int? count;
  @JsonKey(name: 'data')
  List<CategoryModel>? data;

  CategoriesModel({
    this.success,
    this.count,
    this.data,
  });

  factory CategoriesModel.fromJson(Map<String, dynamic> json) =>
      _$CategoriesModelFromJson(json);

  Map<String, dynamic> toJson() => _$CategoriesModelToJson(this);
}

@JsonSerializable()
class CategoryModel {
  @JsonKey(name: '_id')
  String? id;
  @JsonKey(name: 'name')
  String? name;
  @JsonKey(name: 'icon')
  String? icon;
  @JsonKey(name: 'description')
  String? description;
  @JsonKey(name: 'active_status')
  bool? activeStatus;
  @JsonKey(name: 'doctors_count')
  int? doctorsCount;

  CategoryModel({
    this.id,
    this.name,
    this.icon,
    this.description,
    this.activeStatus,
    this.doctorsCount,
  });

  factory CategoryModel.fromJson(Map<String, dynamic> json) =>
      _$CategoryModelFromJson(json);

  Map<String, dynamic> toJson() => _$CategoryModelToJson(this);
}
