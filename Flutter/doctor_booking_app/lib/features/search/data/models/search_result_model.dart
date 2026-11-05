// موديل نتيجة البحث.
//
// مفيش json_serializable هنا عن قصد:
// - الرد ممكن ييجي Map أو List
// - الأسماء مختلفة: specialty / speciality و specialties / specialities
// - أي حقل ممكن يكون null أو نوعه مختلف
// كل التحويل دفاعي ومستحيل يرمي parsing error.
//
// التحويل:
//   SearchResultModel.fromResponse(response.data)  ← الـ fromJson
//   SearchDoctorModel.fromMap(...)                  ← لكل دكتور
//   SearchSpecialtyModel.fromMap(...)               ← لكل تخصص
//   AvailableSlotModel.fromValue(...)               ← للميعاد
//
// مفيش toJson لأن الموديل ده للقراءة بس (مش بنبعت بيانات للسيرفر).

class SearchResultModel {
  const SearchResultModel({
    this.success = true,
    this.doctors = const <SearchDoctorModel>[],
    this.specialties = const <SearchSpecialtyModel>[],
  });

  final bool success;
  final List<SearchDoctorModel> doctors;
  final List<SearchSpecialtyModel> specialties;

  bool get isEmpty => doctors.isEmpty && specialties.isEmpty;

  int get totalCount => doctors.length + specialties.length;

  SearchResultModel copyWith({
    bool? success,
    List<SearchDoctorModel>? doctors,
    List<SearchSpecialtyModel>? specialties,
  }) {
    return SearchResultModel(
      success: success ?? this.success,
      doctors: doctors ?? this.doctors,
      specialties: specialties ?? this.specialties,
    );
  }

  /// يستقبل `response.data` زي ما هو، بأي شكل:
  /// - `{success: true, data: {doctors: [], specialties: []}}`
  /// - `{success: true, count: 2, data: [...أطباء...]}`
  /// - `[{success: true, data: {...}}]`
  factory SearchResultModel.fromResponse(dynamic raw) {
    if (raw is List) {
      if (raw.isEmpty) return const SearchResultModel();
      if (raw.length == 1 && raw.first is Map) {
        return SearchResultModel.fromResponse(raw.first);
      }
      // ليستة أطباء مباشرة
      return SearchResultModel(doctors: SearchDoctorModel.listFrom(raw));
    }

    final root = _asMap(raw);
    if (root == null) return const SearchResultModel();

    dynamic data = root['data'];

    // حالة الـ wrapper: [ { "doctors": [...], "specialties": [...] } ]
    if (data is List &&
        data.length == 1 &&
        data.first is Map &&
        ((data.first as Map).containsKey('doctors') ||
            (data.first as Map).containsKey('specialties') ||
            (data.first as Map).containsKey('specialities'))) {
      data = data.first;
    }

    // حالة { "data": { "data": {...} } }
    if (data is Map && data['data'] is Map) {
      data = data['data'];
    }

    dynamic doctorsRaw;
    dynamic specialtiesRaw;

    if (data is Map) {
      doctorsRaw = data['doctors'];
      specialtiesRaw = data['specialties'] ?? data['specialities'];
    } else if (data is List) {
      // /api/doctors?search= → data: [ ...doctor... ]
      doctorsRaw = data;
    } else {
      doctorsRaw = root['doctors'];
      specialtiesRaw = root['specialties'] ?? root['specialities'];
    }

    return SearchResultModel(
      success: _asBool(root['success'], fallback: true),
      doctors: SearchDoctorModel.listFrom(doctorsRaw),
      specialties: SearchSpecialtyModel.listFrom(specialtiesRaw),
    );
  }

  /// توافق مع convention: `SearchResultModel.fromJson(json)`
  factory SearchResultModel.fromJson(dynamic json) =>
      SearchResultModel.fromResponse(json);

  /// للكاش فقط (مش مستخدم حاليًا).
  Map<String, dynamic> toJson() => <String, dynamic>{
        'success': success,
        'data': <String, dynamic>{
          'doctors': doctors.map((e) => e.toJson()).toList(),
          'specialties': specialties.map((e) => e.toJson()).toList(),
        },
      };
}

class SearchDoctorModel {
  const SearchDoctorModel({
    this.id = '',
    this.name = '',
    this.imageUrl = '',
    this.specialty = '',
    this.title = '',
    this.rating = 0,
    this.yearsOfExperience = 0,
    this.area = '',
    this.governorate = '',
    this.consultationFee = 0,
    this.nearestSlot,
  });

  final String id;
  final String name;
  final String imageUrl;
  final String specialty;
  final String title;
  final double rating;
  final int yearsOfExperience;
  final String area;
  final String governorate;
  final double consultationFee;
  final AvailableSlotModel? nearestSlot;

  factory SearchDoctorModel.fromMap(Map<String, dynamic> map) {
    return SearchDoctorModel(
      id: _asString(map['doctor_id'] ?? map['id'] ?? map['_id']),
      name: _asString(map['name'] ?? map['full_name']),
      imageUrl: _asString(map['image'] ?? map['image_url'] ?? map['photo']),
      specialty: _asString(
        map['specialty'] ?? map['speciality'] ?? map['specialization'],
      ),
      title: _asString(map['title']),
      rating: _asDouble(map['rating']),
      yearsOfExperience:
          _asInt(map['years_of_experience'] ?? map['yearsOfExperience']),
      area: _asString(map['area']),
      governorate: _asString(map['governorate'] ?? map['city']),
      consultationFee:
          _asDouble(map['consultation_fee'] ?? map['consultationFee']),
      nearestSlot: AvailableSlotModel.fromValue(
        map['nearest_available_slot'] ?? map['nearestAvailableSlot'],
      ),
    );
  }

  static List<SearchDoctorModel> listFrom(dynamic value) {
    if (value is! List) return const <SearchDoctorModel>[];
    return value
        .whereType<Map>()
        .map((e) => SearchDoctorModel.fromMap(Map<String, dynamic>.from(e)))
        .toList();
  }

  Map<String, dynamic> toJson() => <String, dynamic>{
        'doctor_id': id,
        'name': name,
        'image': imageUrl,
        'specialty': specialty,
        'title': title,
        'rating': rating,
        'years_of_experience': yearsOfExperience,
        'area': area,
        'governorate': governorate,
        'consultation_fee': consultationFee,
        'nearest_available_slot': nearestSlot?.toJson(),
      };
}

class SearchSpecialtyModel {
  const SearchSpecialtyModel({
    this.id = '',
    this.name = '',
    this.description = '',
    this.doctorsCount = 0,
    this.icon = '',
  });

  final String id;
  final String name;
  final String description;
  final int doctorsCount;
  final String icon;

  factory SearchSpecialtyModel.fromMap(Map<String, dynamic> map) {
    return SearchSpecialtyModel(
      id: _asString(
        map['speciality_id'] ?? map['specialty_id'] ?? map['_id'] ?? map['id'],
      ),
      name: _asString(map['name']),
      description: _asString(map['description']),
      doctorsCount: _asInt(map['doctors_count'] ?? map['doctorsCount']),
      icon: _asString(map['icon']),
    );
  }

  static List<SearchSpecialtyModel> listFrom(dynamic value) {
    if (value is! List) return const <SearchSpecialtyModel>[];
    return value
        .whereType<Map>()
        .map((e) => SearchSpecialtyModel.fromMap(Map<String, dynamic>.from(e)))
        .toList();
  }

  Map<String, dynamic> toJson() => <String, dynamic>{
        'speciality_id': id,
        'name': name,
        'description': description,
        'doctors_count': doctorsCount,
        'icon': icon,
      };
}

class AvailableSlotModel {
  const AvailableSlotModel({this.date = '', this.time = ''});

  final String date; // "2026-11-03"
  final String time; // "09:00"

  static AvailableSlotModel? fromValue(dynamic value) {
    final map = _asMap(value);
    if (map == null) return null;

    final date = _asString(map['date']);
    final time = _asString(map['time']);
    if (date.isEmpty && time.isEmpty) return null;

    return AvailableSlotModel(date: date, time: time);
  }

  DateTime? get dateTime => DateTime.tryParse('$date $time');

  Map<String, dynamic> toJson() => <String, dynamic>{
        'date': date,
        'time': time,
      };
}

// ---------- helpers (دفاعية بالكامل) ----------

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
