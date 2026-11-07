import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';

sealed class AiChatStates {
  const AiChatStates();
}

class AiChatInitialState extends AiChatStates {
  const AiChatInitialState();
}

class AiChatLoadingState extends AiChatStates {
  const AiChatLoadingState();
}

/// الرسالة اتبعتت → نروح لصفحة الرد.
/// يا إما رجعلنا [jobId] نعمل عليه polling،
/// يا إما الرد جه على طول في [immediate].
class AiChatSentState extends AiChatStates {
  const AiChatSentState({required this.jobId, this.immediate});

  final String jobId;
  final AiChatResponseModel? immediate;
}

class AiChatErrorState extends AiChatStates {
  const AiChatErrorState({required this.message});

  final String message;
}
