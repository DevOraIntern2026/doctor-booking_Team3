/// البيانات اللي المستخدم بيدخلها في صفحة إضافة التأمين.
/// التحويل لشكل الـ API (MM/YY و YYYY-MM-DD و آخر ٤ أرقام) بيحصل في الـ DTO.
class AddInsuranceRequestEntity {
  final String company;
  final String cardNumber;
  final DateTime birthDate;
  final DateTime expiryDate;

  const AddInsuranceRequestEntity({
    required this.company,
    required this.cardNumber,
    required this.birthDate,
    required this.expiryDate,
  });
}
