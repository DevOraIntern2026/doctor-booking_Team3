import 'package:doctor_booking_app/features/categories/data/model/categories_model.dart';

class CategoriesStates {
  const CategoriesStates();
}

class CategoriesInitialState extends CategoriesStates {
  const CategoriesInitialState();
}

class CategoriesLoadingState extends CategoriesStates {
  const CategoriesLoadingState();
}

class CategoriesSuccessState extends CategoriesStates {
  final CategoriesModel categories;
  const CategoriesSuccessState({required this.categories});
}

class CategoriesErrorState extends CategoriesStates {
  final String error;
  CategoriesErrorState({required this.error});
}