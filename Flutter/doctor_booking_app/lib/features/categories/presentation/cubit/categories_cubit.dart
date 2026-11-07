import 'package:dio/dio.dart';
import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/api_end_points/api_end_points.dart';
import 'package:doctor_booking_app/features/categories/data/model/categories_model.dart';
import 'package:doctor_booking_app/features/categories/presentation/cubit/categories_states.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class CategoriesCubit extends Cubit<CategoriesStates> {
  CategoriesCubit() : super(CategoriesInitialState());

  Future<void> getCategories() async {
    emit(CategoriesLoadingState());
    try {
      // نفس نسخة Dio اللي فيها baseUrl + الـ interceptors (مش Dio() فاضي)
      final response = await getIt<Dio>().get(ApiEndPoints.categories);
      // لو المستخدم خرج من الصفحة قبل ما الرد يوصل.
      if (isClosed) return;

      final data = response.data;
      if (data is! Map<String, dynamic>) {
        throw Exception('Unexpected response type: ${data.runtimeType}');
      }

      final model = CategoriesModel.fromJson(data);
      emit(CategoriesSuccessState(categories: model));
    } catch (e, s) {
      if (isClosed) return;
      debugPrint('CategoriesCubit error: $e\n$s');
      emit(CategoriesErrorState(error: e.toString()));
    }
  }
}
