import 'package:doctor_booking_app/features/ai_tabs/data/ai_chat_repository.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/cubit/ai_chat_states.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class AiChatCubit extends Cubit<AiChatStates> {
  AiChatCubit([AiChatRepository? repository])
    : _repository = repository ?? AiChatRepository(),
      super(const AiChatInitialState());

  final AiChatRepository _repository;

  Future<void> sendMessage(String message) async {
    final text = message.trim();
    if (text.isEmpty ||
        state is AiChatLoadingState ||
        state is AiChatSentState) {
      return;
    }

    emit(const AiChatLoadingState());

    try {
      final response = await _repository.sendMessage(text);
      if (isClosed) return;

      if (!response.isFailed && response.jobId.isNotEmpty) {
        emit(AiChatSentState(jobId: response.jobId));
        return;
      }

      // الرد جه على طول من غير job_id (مثلًا رسالة اتسألت قبل كده).
      if (!response.isFailed && response.isComplete) {
        emit(AiChatSentState(jobId: '', immediate: response));
        return;
      }

      // بنطبع الرد عشان لو حصل تاني نعرف السيرفر رجّع إيه بالظبط.
      debugPrint(
        'AiChatCubit unexpected response: success=${response.success} '
        'status="${response.status}" job_id="${response.jobId}" '
        'message="${response.message}"',
      );
      emit(
        AiChatErrorState(
          message: response.message.isNotEmpty
              ? response.message
              : 'حصل خطأ، جرّب تاني.',
        ),
      );
    } catch (e, s) {
      if (isClosed) return;
      debugPrint('AiChatCubit error: $e\n$s');
      emit(AiChatErrorState(message: AiChatRepository.messageFor(e)));
    }
  }

  /// بعد ما نروح لصفحة الرد نرجع للحالة العادية،
  /// عشان لو رجع يعدّل الأعراض يقدر يبعت تاني.
  void reset() => emit(const AiChatInitialState());
}
