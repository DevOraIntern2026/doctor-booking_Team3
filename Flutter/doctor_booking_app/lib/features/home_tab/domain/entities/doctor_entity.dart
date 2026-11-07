class DoctorEntity {
  String? doctorId;
  String? name;
  String? speciality;
  String? title;
  String? image;
  num? rating;
  String? area;
  String? governorate;
  int? consultationFee;
  int? yearsOfExperience;
  bool? worksToday;
  String? nearestSlotDate;
  String? nearestSlotTime;
  DoctorEntity({
    this.doctorId,
    this.name,
    this.speciality,
    this.title,
    this.image,
    this.rating,
    this.area,
    this.governorate,
    this.consultationFee,
    this.yearsOfExperience,
    this.worksToday,
    this.nearestSlotDate,
    this.nearestSlotTime,
  });
}