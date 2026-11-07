import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/ai_tabs/data/ai_chat_repository.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/cubit/ai_chat_cubit.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/cubit/ai_chat_states.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/widgets/ai_widgets.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

/// المستخدم بيكتب الأعراض، ومع "متابعة" بنبعتها للـ AI
/// وبنروح لصفحة الرد بالـ job_id.
class AiChat extends StatelessWidget {
  const AiChat({super.key, this.repository});

  final AiChatRepository? repository;

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => AiChatCubit(repository),
      child: const _AiChatView(),
    );
  }
}

class _AiChatView extends StatefulWidget {
  const _AiChatView();

  @override
  State<_AiChatView> createState() => _AiChatViewState();
}

class _AiChatViewState extends State<_AiChatView> {
  final TextEditingController _messageController = TextEditingController();
  final FocusNode _focusNode = FocusNode();

  @override
  void initState() {
    super.initState();
    // عشان زرار "متابعة" يتفعّل أول ما يكتب.
    _messageController.addListener(() => setState(() {}));
  }

  @override
  void dispose() {
    _messageController.dispose();
    _focusNode.dispose();
    super.dispose();
  }

  void _submit() {
    _focusNode.unfocus();
    context.read<AiChatCubit>().sendMessage(_messageController.text);
  }

  @override
  Widget build(BuildContext context) {
    return BlocConsumer<AiChatCubit, AiChatStates>(
      listener: (context, state) async {
        switch (state) {
          case AiChatSentState(:final jobId, :final immediate):
            final cubit = context.read<AiChatCubit>();
            // arguments: الـ job_id، أو الرد نفسه لو وصل على طول.
            await Navigator.of(context).pushNamed(
              AppRoutes.aiResponse,
              arguments: jobId.isNotEmpty ? jobId : immediate,
            );
            cubit.reset();
          case AiChatErrorState(:final message):
            ScaffoldMessenger.of(context)
              ..hideCurrentSnackBar()
              ..showSnackBar(
                SnackBar(
                  content: Text(
                    message,
                    textDirection: TextDirection.rtl,
                    style: const TextStyle(fontFamily: 'Cairo'),
                  ),
                ),
              );
          default:
            break;
        }
      },
      builder: (context, state) {
        // Sent كمان: لحد ما صفحة الرد تفتح، عشان ميتبعتش طلب تاني.
        final loading = state is AiChatLoadingState || state is AiChatSentState;
        final canSend = _messageController.text.trim().isNotEmpty;

        return Scaffold(
          backgroundColor: AiStyle.background,
          appBar: aiAppBar(context),
          body: SafeArea(
            top: false,
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text(
                    'احكي لنا إيه اللي حاسس بيه',
                    textAlign: TextAlign.center,
                    textDirection: TextDirection.rtl,
                    style: AiStyle.headingText,
                  ),
                  const SizedBox(height: 6),
                  const Text(
                    'صِف الأعراض أو الشكوى التي تريد معرفة التخصص المناسب لها.',
                    textAlign: TextAlign.center,
                    textDirection: TextDirection.rtl,
                    style: AiStyle.subtitleText,
                  ),
                  const SizedBox(height: 20),
                  _inputCard(enabled: !loading),
                  const SizedBox(height: 24),
                  const AiNoticeCard(
                    text:
                        'إذا كانت الأعراض شديدة أو مفاجئة، توجه فورًا لأقرب قسم طوارئ دون انتظار.',
                  ),
                  const SizedBox(height: 40),
                  AiPrimaryButton(
                    label: 'متابعة',
                    loading: loading,
                    onPressed: canSend ? _submit : null,
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }

  Widget _inputCard({required bool enabled}) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: AiStyle.card,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            controller: _messageController,
            focusNode: _focusNode,
            enabled: enabled,
            textDirection: TextDirection.rtl,
            textAlign: TextAlign.right,
            keyboardType: TextInputType.multiline,
            minLines: 5,
            maxLines: 8,
            maxLength: 1000,
            onTapOutside: (_) => _focusNode.unfocus(),
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 14,
              height: 1.5,
              color: AiStyle.title,
            ),
            decoration: InputDecoration(
              hintText:
                  'مثال: عندى ألم فى الصدر وضيق تنفس من 3 أيام. مع تعب عام............',
              hintMaxLines: 3,
              hintTextDirection: TextDirection.rtl,
              hintStyle: const TextStyle(
                fontFamily: 'Cairo',
                fontSize: 12,
                height: 1.5,
                color: AiStyle.hint,
              ),
              counterText: '',
              filled: true,
              fillColor: Colors.white,
              contentPadding: const EdgeInsets.all(12),
              border: _inputBorder(AiStyle.border),
              enabledBorder: _inputBorder(AiStyle.border),
              disabledBorder: _inputBorder(AiStyle.border),
              focusedBorder: _inputBorder(AiStyle.teal),
            ),
          ),
          const SizedBox(height: 14),
          const Row(
            textDirection: TextDirection.rtl,
            children: [
              Icon(
                Icons.lock_outline_rounded,
                color: AiStyle.subtitle,
                size: 22,
              ),
              SizedBox(width: 8),
              Expanded(
                child: Text(
                  'لا تشارك اسمك أو رقم هاتفك أو أي معلومات شخصية هنا.',
                  textDirection: TextDirection.rtl,
                  style: TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 11,
                    color: AiStyle.heading,
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  OutlineInputBorder _inputBorder(Color color) {
    return OutlineInputBorder(
      borderRadius: BorderRadius.circular(10),
      borderSide: BorderSide(color: color),
    );
  }
}
