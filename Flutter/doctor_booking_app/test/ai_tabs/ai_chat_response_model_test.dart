import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('AiChatResponseModel.fromResponse', () {
    test('documented POST response → pending job', () {
      final model = AiChatResponseModel.fromResponse({
        'success': true,
        'status': 'pending',
        'job_id': 'fc-1',
        'reply': 'Your message is being analysed.',
      });

      expect(model.isFailed, isFalse);
      expect(model.isPending, isTrue);
      expect(model.jobId, 'fc-1');
    });

    test('missing "success" is not treated as failure', () {
      final model = AiChatResponseModel.fromResponse({
        'status': 'pending',
        'job_id': 'fc-2',
      });

      expect(model.isFailed, isFalse);
      expect(model.jobId, 'fc-2');
    });

    test('job nested inside "data"', () {
      final model = AiChatResponseModel.fromResponse({
        'success': true,
        'data': {'status': 'pending', 'job_id': 'fc-3'},
      });

      expect(model.isFailed, isFalse);
      expect(model.jobId, 'fc-3');
    });

    test('JSON as a string', () {
      final model = AiChatResponseModel.fromResponse(
        '{"success":true,"status":"pending","job_id":"fc-4"}',
      );

      expect(model.jobId, 'fc-4');
    });

    test('immediate answer without job_id → complete with result', () {
      final model = AiChatResponseModel.fromResponse({
        'success': true,
        'reply': 'x',
        'ai': {
          'specialty': {'id': 'cardiology', 'reason': 'r'},
        },
      });

      expect(model.isFailed, isFalse);
      expect(model.isComplete, isTrue);
      expect(model.jobId, isEmpty);
      expect(model.result?.specialtyId, 'cardiology');
    });

    test('explicit failure keeps the server message', () {
      final model = AiChatResponseModel.fromResponse({
        'success': false,
        'message': 'Message is required',
      });

      expect(model.isFailed, isTrue);
      expect(model.message, 'Message is required');
    });
  });
}
