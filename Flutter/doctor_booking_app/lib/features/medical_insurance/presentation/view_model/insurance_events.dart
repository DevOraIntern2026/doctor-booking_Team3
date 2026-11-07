import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';

sealed class InsuranceEvents {}

/// بيجيب التأمين المسجل (GET). بيتنادى أول ما الصفحة تفتح.
class LoadInsuranceEvent extends InsuranceEvents {}

/// بيمسح التأمين (DELETE).
class DeleteInsuranceEvent extends InsuranceEvents {}

/// صفحة الإضافة/التعديل رجّعت التأمين بعد الحفظ.
class InsuranceSavedEvent extends InsuranceEvents {
  final InsuranceEntity insurance;

  InsuranceSavedEvent(this.insurance);
}

class DismissBannerEvent extends InsuranceEvents {}
