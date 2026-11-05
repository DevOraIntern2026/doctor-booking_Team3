class DoctorProfileEntity {
  final String id;
  final String name;
  final String speciality;
  final String? title;
  final String? image;
  final String? bio;
  final String? educationAndQualifications;
  final String? clinicName;
  final String? clinicAddress;
  final String? area;
  final String? governorate;
  final num consultationFee;
  final double ratingAverage;
  final int ratingCount;
  final int? yearsOfExperience;

  const DoctorProfileEntity({
    required this.id,
    required this.name,
    required this.speciality,
    required this.consultationFee,
    required this.ratingAverage,
    required this.ratingCount,
    this.title,
    this.image,
    this.bio,
    this.educationAndQualifications,
    this.clinicName,
    this.clinicAddress,
    this.area,
    this.governorate,
    this.yearsOfExperience,
  });
}