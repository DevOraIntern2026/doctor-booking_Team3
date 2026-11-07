class InsuranceEntity {
  final String id;
  final String company;
  final String cardNumber;
  final String cardLast4;
  final DateTime? expiryDate;
  final DateTime? birthDate;
  final String? cardImage;
  final num? coveragePercentage;

  /// active / ...
  final String? status;
  final bool isExpired;

  const InsuranceEntity({
    required this.id,
    required this.company,
    required this.cardNumber,
    required this.cardLast4,
    this.expiryDate,
    this.birthDate,
    this.cardImage,
    this.coveragePercentage,
    this.status,
    this.isExpired = false,
  });
}
