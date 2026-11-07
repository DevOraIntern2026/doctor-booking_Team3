// موديلات المساعد الذكي.
//
// POST /ai/chat  { "message": "..." }
//   → { "success": true, "status": "pending", "job_id": "fc-...", "reply": "..." }
//
// GET /ai/chat/{job_id}
//   لسه بيفكر → { "success": true, "status": "pending", "job_id": "...", "reply": "..." }
//   خلص      → { "success": true, "status": "complete", "reply": "...", "ai": { ... } }
//
// كل التحويل دفاعي: أي حقل ناقص أو null ميوقفش الشاشة.

import 'dart:convert';

class AiChatResponseModel {
  const AiChatResponseModel({
    this.success = false,
    this.status = '',
    this.jobId = '',
    this.reply = '',
    this.message = '',
    this.result,
  });

  final bool success;
  final String status;
  final String jobId;
  final String reply;

  /// رسالة السيرفر (بتفيد في حالة الخطأ).
  final String message;
  final AiResultModel? result;

  bool get isPending =>
      status == 'pending' || status == 'processing' || status == 'queued';

  bool get isComplete => status == 'complete' || status == 'completed';

  bool get isFailed => !success || status == 'failed' || status == 'error';

  factory AiChatResponseModel.fromResponse(dynamic raw) {
    // لو الرد وصل نص مش JSON متفكك.
    if (raw is String) {
      try {
        raw = jsonDecode(raw);
      } catch (_) {
        return AiChatResponseModel(message: raw);
      }
    }

    // ساعات الرد بييجي جوه ليستة: [{ ... }]
    if (raw is List && raw.isNotEmpty) {
      return AiChatResponseModel.fromResponse(raw.first);
    }

    final root = _asMap(raw);
    if (root == null) return const AiChatResponseModel();

    // ساعات البيانات بتبقى جوه "data": { "job_id": ..., "status": ... }
    final data = _asMap(root['data']);
    final body = data != null && _looksLikeJob(data)
        ? <String, dynamic>{...root, ...data}
        : root;

    final ai = _asMap(body['ai']);
    final jobId = _asString(body['job_id'] ?? body['jobId'] ?? body['id']);

    var status = _asString(body['status']).toLowerCase();
    if (status.isEmpty) {
      // من غير status: لو فيه رد AI يبقى خلص، لو فيه job_id يبقى لسه بيفكر.
      if (ai != null) {
        status = 'complete';
      } else if (jobId.isNotEmpty) {
        status = 'pending';
      }
    }

    return AiChatResponseModel(
      // لو السيرفر مبعتش "success" أصلًا والطلب نجح (2xx) نعتبره نجاح.
      success: body.containsKey('success') ? _asBool(body['success']) : true,
      status: status,
      jobId: jobId,
      reply: _asString(body['reply'] ?? body['message']),
      message: _asString(body['message'] ?? body['error']),
      result: ai == null ? null : AiResultModel.fromMap(ai),
    );
  }

  static bool _looksLikeJob(Map<String, dynamic> map) =>
      map.containsKey('job_id') ||
      map.containsKey('jobId') ||
      map.containsKey('status') ||
      map.containsKey('ai');
}

class AiResultModel {
  const AiResultModel({
    this.summary = '',
    this.explanation = '',
    this.advice = const <String>[],
    this.redFlags = const <String>[],
    this.whenToSeekCare = '',
    this.urgency = '',
    this.emergency = false,
    this.specialtyId = '',
    this.specialtyReason = '',
    this.recommendedDoctors = const <AiRecommendedDoctorModel>[],
  });

  final String summary;
  final String explanation;
  final List<String> advice;
  final List<String> redFlags;
  final String whenToSeekCare;

  /// low / medium / high
  final String urgency;
  final bool emergency;

  /// زي `cardiology` أو `internal_medicine`
  final String specialtyId;
  final String specialtyReason;

  final List<AiRecommendedDoctorModel> recommendedDoctors;

  bool get hasSpecialty => specialtyId.isNotEmpty;

  /// اسم التخصص بالشكل اللي بيرجعه /doctors (زي `Cardiology`)
  /// عشان نفلتر بيه شاشة الأطباء.
  String get specialtyApiName {
    for (final doctor in recommendedDoctors) {
      if (doctor.specialtyName.isNotEmpty) return doctor.specialtyName;
    }
    return specialtyId
        .split(RegExp(r'[_\s]+'))
        .where((part) => part.isNotEmpty)
        .map((part) => part[0].toUpperCase() + part.substring(1))
        .join(' ');
  }

  factory AiResultModel.fromMap(Map<String, dynamic> map) {
    final content = _asMap(map['content']) ?? const <String, dynamic>{};
    final medical = _asMap(map['medical']) ?? const <String, dynamic>{};
    final specialty = _asMap(map['specialty']) ?? const <String, dynamic>{};
    final doctors = map['recommended_doctors'];

    return AiResultModel(
      summary: _asString(content['summary']),
      explanation: _asString(content['explanation']),
      advice: _asStringList(content['advice']),
      redFlags: _asStringList(content['red_flags']),
      whenToSeekCare: _asString(content['when_to_seek_care']),
      urgency: _asString(medical['urgency']).toLowerCase(),
      emergency: _asBool(medical['emergency']),
      specialtyId: _asString(specialty['id']),
      specialtyReason: _asString(specialty['reason']),
      recommendedDoctors: doctors is List
          ? doctors
                .whereType<Map>()
                .map(
                  (e) => AiRecommendedDoctorModel.fromMap(
                    Map<String, dynamic>.from(e),
                  ),
                )
                .toList()
          : const <AiRecommendedDoctorModel>[],
    );
  }
}

class AiRecommendedDoctorModel {
  const AiRecommendedDoctorModel({
    this.id = '',
    this.name = '',
    this.specialtyName = '',
  });

  final String id;
  final String name;
  final String specialtyName;

  factory AiRecommendedDoctorModel.fromMap(Map<String, dynamic> map) {
    return AiRecommendedDoctorModel(
      id: _asString(map['doctor_id'] ?? map['id']),
      name: _asString(map['name']),
      specialtyName: _asString(map['specialty_name'] ?? map['speciality']),
    );
  }
}

// ---------- helpers ----------

Map<String, dynamic>? _asMap(dynamic value) {
  if (value is Map<String, dynamic>) return value;
  if (value is Map) return Map<String, dynamic>.from(value);
  return null;
}

String _asString(dynamic value) {
  if (value == null) return '';
  if (value is String) return value.trim();
  return value.toString();
}

bool _asBool(dynamic value, {bool fallback = false}) {
  if (value is bool) return value;
  if (value is num) return value != 0;
  if (value is String) return value.toLowerCase() == 'true';
  return fallback;
}

List<String> _asStringList(dynamic value) {
  if (value is! List) return const <String>[];
  return value.map(_asString).where((item) => item.isNotEmpty).toList();
}
