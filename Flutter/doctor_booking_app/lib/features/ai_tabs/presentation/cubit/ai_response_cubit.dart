import 'package:doctor_booking_app/features/ai_tabs/data/ai_chat_repository.dart';
import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/cubit/ai_response_states.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class AiResponseCubit extends Cubit<AiResponseStates> {
  AiResponseCubit({
    required this.jobId,
    this.initialResponse,
    AiChatRepository? repository,
  }) : _repository = repository ?? AiChatRepository(),
       super(const AiResponseIntroState());

  final String jobId;

  /// لو الرد وصل على طول مع الـ POST (من غير job_id) بنعرضه من غير polling.
  final AiChatResponseModel? initialResponse;
  final AiChatRepository _repository;

  /// مدة الـ shimmer في الأول.
  static const Duration introDuration = Duration(seconds: 5);

  /// بنسأل السيرفر كل ثانية ونص.
  static const Duration pollInterval = Duration(milliseconds: 1500);

  /// حوالي ٣ دقايق، بعدها نقول للمستخدم يجرب تاني.
  static const int maxAttempts = 120;

  /// كام مرة ورا بعض الطلب يفشل (نت مثلاً) قبل ما نوقف.
  static const int maxConsecutiveErrors = 3;

  /// بيمنع loop قديم (قبل retry) إنه يكمّل.
  int _session = 0;

  bool _introDone = false;
  String _pendingReply = '';
  AiResponseStates? _finalState;

  Future<void> start() async {
    final immediate = initialResponse;
    if (immediate != null && immediate.isComplete) {
      final session = ++_session;
      _introDone = false;
      _finalState = _successFrom(immediate);
      emit(const AiResponseIntroState());
      Future.delayed(introDuration, () {
        if (isClosed || session != _session) return;
        _introDone = true;
        _emitCurrent();
      });
      return;
    }

    if (jobId.isEmpty) {
      emit(
        const AiResponseErrorState(
          message: 'حصل خطأ، جرّب تاني.',
          canRetry: false,
        ),
      );
      return;
    }

    final session = ++_session;
    _introDone = false;
    _finalState = null;
    _pendingReply = '';
    emit(const AiResponseIntroState());

    Future.delayed(introDuration, () {
      if (isClosed || session != _session) return;
      _introDone = true;
      _emitCurrent();
    });

    await _poll(session);
  }

  Future<void> retry() => start();

  Future<void> _poll(int session) async {
    var errors = 0;

    for (var attempt = 0; attempt < maxAttempts; attempt++) {
      if (isClosed || session != _session) return;

      try {
        final response = await _repository.getJob(jobId);
        if (isClosed || session != _session) return;
        errors = 0;

        if (response.isComplete) {
          _finish(_successFrom(response));
          return;
        }

        if (response.isFailed) {
          _finish(
            const AiResponseErrorState(
              message: 'المساعد مقدرش يحلل رسالتك، جرّب تكتبها بشكل تاني.',
              canRetry: false,
            ),
          );
          return;
        }

        _pendingReply = response.reply;
        _emitCurrent();
      } catch (e, s) {
        if (isClosed || session != _session) return;
        debugPrint('AiResponseCubit error: $e\n$s');
        if (++errors >= maxConsecutiveErrors) {
          _finish(
            AiResponseErrorState(message: AiChatRepository.messageFor(e)),
          );
          return;
        }
      }

      await Future<void>.delayed(pollInterval);
    }

    if (isClosed || session != _session) return;
    _finish(
      const AiResponseErrorState(
        message: 'الرد أخد وقت أطول من المعتاد، جرّب تاني.',
      ),
    );
  }

  AiResponseStates _successFrom(AiChatResponseModel response) {
    return AiResponseSuccessState(
      reply: response.reply,
      result: response.result,
    );
  }

  void _finish(AiResponseStates state) {
    _finalState = state;
    _emitCurrent();
  }

  /// النتيجة مش بتظهر غير بعد ما الـ ٥ ثواني بتوع الـ shimmer يخلصوا.
  void _emitCurrent() {
    if (isClosed || !_introDone) return;
    emit(_finalState ?? AiResponseWaitingState(reply: _pendingReply));
  }
}
