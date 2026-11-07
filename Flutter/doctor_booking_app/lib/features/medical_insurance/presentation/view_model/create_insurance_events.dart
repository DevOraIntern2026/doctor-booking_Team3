import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';

sealed class CreateInsuranceEvents {}

/// بيملا الفورم ببيانات تأمين موجود، وبيحوّل الصفحة لوضع التعديل.
class PrefillInsuranceEvent extends CreateInsuranceEvents {
  final InsuranceEntity insurance;

  PrefillInsuranceEvent(this.insurance);
}

/// أول ما الصفحة تفتح: بنجيب اسم المستخدم من البروفايل.
class InitCreateInsuranceEvent extends CreateInsuranceEvents {}

class CompanyChangedEvent extends CreateInsuranceEvents {
  final String company;

  CompanyChangedEvent(this.company);
}

class BirthDateChangedEvent extends CreateInsuranceEvents {
  final DateTime birthDate;

  BirthDateChangedEvent(this.birthDate);
}

class CardNumberChangedEvent extends CreateInsuranceEvents {
  final String cardNumber;

  CardNumberChangedEvent(this.cardNumber);
}

class ExpiryDateChangedEvent extends CreateInsuranceEvents {
  final DateTime expiryDate;

  ExpiryDateChangedEvent(this.expiryDate);
}

class SubmitInsuranceEvent extends CreateInsuranceEvents {}
