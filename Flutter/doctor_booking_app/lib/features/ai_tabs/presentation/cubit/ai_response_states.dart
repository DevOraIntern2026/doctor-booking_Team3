import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';

sealed class AiResponseStates {
  const AiResponseStates();
}

/// أول ٥ ثواني: shimmer على الصفحة كلها.
class AiResponseIntroState extends AiResponseStates {
  const AiResponseIntroState();
}

/// الصفحة ظاهرة، ومكان الرد loading لحد ما الـ AI يخلص.
class AiResponseWaitingState extends AiResponseStates {
  const AiResponseWaitingState({this.reply = ''});

  /// رسالة السيرفر وهو بيحلل (زي "جاري تحليل رسالتك...").
  final String reply;
}

class AiResponseSuccessState extends AiResponseStates {
  const AiResponseSuccessState({required this.reply, this.result});

  final String reply;
  final AiResultModel? result;
}

class AiResponseErrorState extends AiResponseStates {
  const AiResponseErrorState({required this.message, this.canRetry = true});

  final String message;

  /// false لما المحاولة تاني على نفس الـ job مش هتفرق
  /// (الـ AI فشل في التحليل) → المستخدم يرجع يكتب تاني.
  final bool canRetry;
}
