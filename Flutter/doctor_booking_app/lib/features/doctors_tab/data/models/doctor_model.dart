// موديل الطبيب لشاشة "الأطباء".
//
// الرد المتوقع من /doctors:
// { "success": true, "count": 2,
//   "data": [ { "doctor_id": "...", "name": "...", "speciality": "Dentistry",
//               "title": "...", "image": "...", "rating": 0,
//               "years_of_experience": 2, "area": "ainshams",
//               "governorate": "cairo", "consultation_fee": 200,
//               "works_today": true,
//               "nearest_available_slot": { "date": "2026-11-04", "time": "09:00" } } ] }
//
// كل التحويل دفاعي: أي حقل ناقص أو بنوع مختلف أو null ميوقفش الشاشة.

class DoctorModel {
  const DoctorModel({
    this.id = '',
    this.name = '',
    this.specialty = '',
    this.title = '',
    this.imageUrl = '',
    this.rating = 0,
    this.yearsOfExperience = 0,
    this.area = '',
    this.governorate = '',
    this.consultationFee = 0,
    this.worksToday = false,
    this.nearestAvailableSlot,
  });

  final String id;
  final String name;

  /// الـ API بيرسلها `speciality` (بـ i) في /doctors، و`specialty` في /mainsearch
  final String specialty;

  final String title;
  final String imageUrl;
  final double rating;
  final int yearsOfExperience;
  final String area;
  final String governorate;
  final double consultationFee;
  final bool worksToday;

  /// محسوبة من `nearest_available_slot` (date + time)
  final DateTime? nearestAvailableSlot;

  bool get hasSlot => nearestAvailableSlot != null;

  bool get hasRating => rating > 0;

  factory DoctorModel.fromMap(Map<String, dynamic> map) {
    return DoctorModel(
      id: _asString(map['doctor_id'] ?? map['id'] ?? map['_id']),
      name: _asString(map['name'] ?? map['full_name']),
      specialty: _asString(
        map['speciality'] ?? map['specialty'] ?? map['specialization'],
      ),
      title: _asString(map['title']),
      imageUrl: _asString(map['image'] ?? map['image_url'] ?? map['photo']),
      rating: _asDouble(map['rating']),
      yearsOfExperience:
          _asInt(map['years_of_experience'] ?? map['yearsOfExperience']),
      area: _asString(map['area']),
      governorate: _asString(map['governorate'] ?? map['city']),
      consultationFee:
          _asDouble(map['consultation_fee'] ?? map['consultationFee']),
      worksToday: _asBool(map['works_today'] ?? map['worksToday']),
      nearestAvailableSlot: _parseSlot(
        map['nearest_available_slot'] ?? map['nearestAvailableSlot'],
      ),
    );
  }

  static List<DoctorModel> listFrom(dynamic value) {
    if (value is! List) return const <DoctorModel>[];
    return value
        .whereType<Map>()
        .map((e) => DoctorModel.fromMap(Map<String, dynamic>.from(e)))
        .toList();
  }

  Map<String, dynamic> toJson() => <String, dynamic>{
        'doctor_id': id,
        'name': name,
        'speciality': specialty,
        'title': title,
        'image': imageUrl,
        'rating': rating,
        'years_of_experience': yearsOfExperience,
        'area': area,
        'governorate': governorate,
        'consultation_fee': consultationFee,
        'works_today': worksToday,
        'nearest_available_slot': nearestAvailableSlot == null
            ? null
            : <String, dynamic>{
                'date': _formatDate(nearestAvailableSlot!),
                'time': _formatTime24(nearestAvailableSlot!),
              },
      };
}

class DoctorsResponseModel {
  const DoctorsResponseModel({
    this.success = true,
    this.count = 0,
    this.doctors = const <DoctorModel>[],
  });

  final bool success;
  final int count;
  final List<DoctorModel> doctors;

  bool get isEmpty => doctors.isEmpty;

  factory DoctorsResponseModel.fromResponse(dynamic raw) {
    // [{ "success": true, "data": [...] }]
    if (raw is List) {
      if (raw.isEmpty) return const DoctorsResponseModel();
      if (raw.length == 1 &&
          raw.first is Map &&
          (raw.first as Map).containsKey('data')) {
        return DoctorsResponseModel.fromResponse(raw.first);
      }

      // ليستة أطباء مباشرة
      final doctors = DoctorModel.listFrom(raw);
      return DoctorsResponseModel(
        count: doctors.length,
        doctors: doctors,
      );
    }

    final root = _asMap(raw);
    if (root == null) return const DoctorsResponseModel();

    final data = root['data'];
    final doctors = DoctorModel.listFrom(
      data is List ? data : root['doctors'],
    );

    final parsedCount = _asInt(root['count']);

    return DoctorsResponseModel(
      success: _asBool(root['success'], fallback: true),
      count: parsedCount == 0 ? doctors.length : parsedCount,
      doctors: doctors,
    );
  }
}

// ---------- helpers ----------

DateTime? _parseSlot(dynamic value) {
  if (value is Map) {
    final date = _asString(value['date']);
    final time = _asString(value['time']);
    if (date.isEmpty) return null;
    return DateTime.tryParse('$date $time'.trim()) ?? DateTime.tryParse(date);
  }
  final text = _asString(value);
  return text.isEmpty ? null : DateTime.tryParse(text);
}

Map<String, dynamic>? _asMap(dynamic value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) return Map<String, dynamic>.from(value);
  return null;
}

String _asString(dynamic value) {
  if (value == null) return '';
  if (value is String) return value;
  return value.toString();
}

int _asInt(dynamic value) {
  if (value is int) return value;
  if (value is num) return value.toInt();
  return int.tryParse(_asString(value)) ?? 0;
}

double _asDouble(dynamic value) {
  if (value is double) return value;
  if (value is num) return value.toDouble();
  return double.tryParse(_asString(value)) ?? 0;
}

bool _asBool(dynamic value, {bool fallback = false}) {
  if (value is bool) return value;
  if (value is num) return value != 0;
  if (value is String) return value.toLowerCase() == 'true';
  return fallback;
}

String _formatDate(DateTime value) =>
    '${value.year.toString().padLeft(4, '0')}-'
    '${value.month.toString().padLeft(2, '0')}-'
    '${value.day.toString().padLeft(2, '0')}';

String _formatTime24(DateTime value) =>
    '${value.hour.toString().padLeft(2, '0')}:'
    '${value.minute.toString().padLeft(2, '0')}';
