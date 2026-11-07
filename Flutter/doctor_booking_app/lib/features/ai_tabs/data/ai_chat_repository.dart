import 'package:dio/dio.dart';
import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';

/// الكلام مع الـ API بتاع المساعد.
/// التوكن (Bearer) بيتحط لوحده من `AuthInterceptor` اللي على الـ Dio.
class AiChatRepository {
  AiChatRepository([Dio? dio]) : _dio = dio ?? getIt<Dio>();

  final Dio _dio;

  /// بيبعت الأعراض وبيرجع الـ job_id اللي هنعمل عليه polling.
  Future<AiChatResponseModel> sendMessage(String message) async {
    final response = await _dio.post(
      ApiEndPoints.aiChat,
      data: {'message': message},
    );
    return AiChatResponseModel.fromResponse(response.data);
  }

  Future<AiChatResponseModel> getJob(String jobId) async {
    final response = await _dio.get(ApiEndPoints.aiChatJob(jobId));
    return AiChatResponseModel.fromResponse(response.data);
  }

  static String messageFor(Object error) {
    if (error is DioException) {
      switch (error.type) {
        case DioExceptionType.connectionTimeout:
        case DioExceptionType.sendTimeout:
        case DioExceptionType.receiveTimeout:
        case DioExceptionType.transformTimeout:
          return 'الاتصال بطيء، جرّب تاني.';
        case DioExceptionType.connectionError:
          return 'مفيش اتصال بالإنترنت.';
        case DioExceptionType.badResponse:
          final code = error.response?.statusCode;
          if (code == 401 || code == 403) {
            return 'لازم تسجّل دخول الأول عشان تستخدم المساعد.';
          }
          // رسالة السيرفر نفسها بتوضح السبب (زي خطأ في الـ body).
          final data = error.response?.data;
          final serverMessage = data is Map
              ? data['message']?.toString()
              : null;
          if (serverMessage != null && serverMessage.trim().isNotEmpty) {
            return serverMessage;
          }
          return 'السيرفر مش قادر يرد دلوقتي ($code).';
        case DioExceptionType.cancel:
          return 'تم إلغاء الطلب.';
        case DioExceptionType.badCertificate:
        case DioExceptionType.unknown:
          return 'حصل خطأ، جرّب تاني.';
      }
    }
    return 'حصل خطأ، جرّب تاني.';
  }
}
