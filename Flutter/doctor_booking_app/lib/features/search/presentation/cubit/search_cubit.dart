import 'package:dio/dio.dart';
import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/search/data/models/search_result_model.dart';
import 'package:doctor_booking_app/features/search/presentation/cubit/search_states.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class SearchCubit extends Cubit<SearchStates> {
  SearchCubit() : super(const SearchInitialState());

  /// بيمنع رد قديم إنه يكتب فوق نتيجة أحدث (race condition).
  int _latestRequest = 0;

  Future<void> search(String rawQuery) async {
    final query = rawQuery.trim();

    if (query.isEmpty) {
      _latestRequest++;
      emit(const SearchInitialState());
      return;
    }

    final requestId = ++_latestRequest;
    emit(const SearchLoadingState());

    try {
      final response = await getIt<Dio>().get(
        ApiEndPoints.searchDoctors, // doctors/mainsearch
        queryParameters: {'search': query},
      );
      if (isClosed || requestId != _latestRequest) return;

      // الرد المتوقع:
      // { "success": true,
      //   "data": { "doctors": [...], "specialties": [...] } }
      final result = SearchResultModel.fromResponse(response.data);

      emit(SearchSuccessState(query: query, result: result));
    } catch (e, s) {
      if (isClosed || requestId != _latestRequest) return;
      debugPrint('SearchCubit error: $e\n$s');
      emit(SearchErrorState(query: query, message: _messageFor(e)));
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
          return 'تم إلغاء البحث.';
        case DioExceptionType.badCertificate:
        case DioExceptionType.unknown:
          return 'حصل خطأ، جرّب تاني.';
      }
    }
    return 'حصل خطأ، جرّب تاني.';
  }
}
