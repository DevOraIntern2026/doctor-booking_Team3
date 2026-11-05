import 'package:dio/dio.dart';
import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/cubit/doctors_states.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class DoctorsCubit extends Cubit<DoctorsStates> {
  DoctorsCubit() : super(const DoctorsInitialState());

  /// بيمنع رد قديم إنه يكتب فوق نتيجة أحدث.
  int _latestRequest = 0;

  Future<void> getDoctors() async {
    final requestId = ++_latestRequest;
    emit(const DoctorsLoadingState());

    try {
      final response = await getIt<Dio>().get(ApiEndPoints.doctors);
      if (isClosed || requestId != _latestRequest) return;

      final result = DoctorsResponseModel.fromResponse(response.data);
      emit(DoctorsSuccessState(doctors: result.doctors));
    } catch (e, s) {
      if (isClosed || requestId != _latestRequest) return;
      debugPrint('DoctorsCubit error: $e\n$s');
      emit(DoctorsErrorState(message: _messageFor(e)));
    }
  }

  String _messageFor(Object error) {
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
          return 'السيرفر مش قادر يرد دلوقتي.';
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
