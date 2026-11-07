import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';

/// الـ home بيعرض نفس كارت شاشة الأطباء، والكارت بياخد [DoctorModel].
/// بنعدّي من `fromMap` عشان نستخدم نفس التحويل الدفاعي (الموعد، الأرقام...).
extension DoctorEntityMapper on DoctorEntity {
  DoctorModel toCardModel() {
    return DoctorModel.fromMap({
      'doctor_id': doctorId,
      'name': name,
      'speciality': speciality,
      'title': title,
      'image': image,
      'rating': rating,
      'years_of_experience': yearsOfExperience,
      'area': area,
      'governorate': governorate,
      'consultation_fee': consultationFee,
      'works_today': worksToday,
      'nearest_available_slot': nearestSlotDate == null
          ? null
          : {'date': nearestSlotDate, 'time': nearestSlotTime},
    });
  }
}
