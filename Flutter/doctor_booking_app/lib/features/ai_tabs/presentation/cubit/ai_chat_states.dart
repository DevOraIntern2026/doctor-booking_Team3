sealed class AiChatStates {
  const AiChatStates();
}

class AiChatInitialState extends AiChatStates {
  const AiChatInitialState();
}

class AiChatLoadingState extends AiChatStates {
  const AiChatLoadingState();
}

/// الرسالة اتبعتت ورجعلنا job_id → نروح لصفحة الرد.
class AiChatSentState extends AiChatStates {
  const AiChatSentState({required this.jobId});

  final String jobId;
}

class AiChatErrorState extends AiChatStates {
  const AiChatErrorState({required this.message});

  final String message;
}
