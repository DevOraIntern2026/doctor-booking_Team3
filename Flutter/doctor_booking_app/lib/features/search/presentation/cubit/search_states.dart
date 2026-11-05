import 'package:doctor_booking_app/features/search/data/models/search_result_model.dart';

/// sealed عشان الـ switch يبقى exhaustive ومش محتاج default.
sealed class SearchStates {
  const SearchStates();
}

class SearchInitialState extends SearchStates {
  const SearchInitialState();
}

class SearchLoadingState extends SearchStates {
  const SearchLoadingState();
}

class SearchSuccessState extends SearchStates {
  const SearchSuccessState({required this.query, required this.result});

  final String query;
  final SearchResultModel result;

  bool get isEmpty => result.isEmpty;
}

class SearchErrorState extends SearchStates {
  const SearchErrorState({required this.query, required this.message});

  final String query;
  final String message;
}
