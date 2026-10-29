class UserProfileEntity {
  String? id;
  String? fullName;
  String? email;
  String? phone;
  String? gender;
  String? governorate;
  String? role;
  DateTime? createdAt;
  dynamic avatar;
  UserProfileEntity({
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
}