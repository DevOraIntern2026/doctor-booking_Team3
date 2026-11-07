import 'package:doctor_booking_app/core/localization/specialty_localization.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/ai_tabs/data/ai_chat_repository.dart';
import 'package:doctor_booking_app/features/ai_tabs/data/models/ai_chat_response_model.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/cubit/ai_response_cubit.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/cubit/ai_response_states.dart';
import 'package:doctor_booking_app/features/ai_tabs/presentation/widgets/ai_widgets.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

/// صفحة رد المساعد:
/// ١. shimmer على الصفحة كلها ٥ ثواني.
/// ٢. الصفحة تظهر ومكان الرد loading، وإحنا بنعمل polling كل ثانية ونص.
/// ٣. أول ما الـ AI يخلص بنعرض التخصص المقترح.
class AiResponse extends StatelessWidget {
  const AiResponse({
    super.key,
    required this.jobId,
    this.initialResponse,
    this.repository,
  });

  final String jobId;

  /// الرد لو وصل على طول من غير job_id.
  final AiChatResponseModel? initialResponse;
  final AiChatRepository? repository;

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => AiResponseCubit(
        jobId: jobId,
        initialResponse: initialResponse,
        repository: repository,
      )..start(),
      child: const _AiResponseView(),
    );
  }
}

class _AiResponseView extends StatelessWidget {
  const _AiResponseView();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AiStyle.background,
      appBar: aiAppBar(context),
      body: SafeArea(
        top: false,
        child: BlocBuilder<AiResponseCubit, AiResponseStates>(
          builder: (context, state) {
            return AnimatedSwitcher(
              duration: const Duration(milliseconds: 300),
              child: switch (state) {
                AiResponseIntroState() => const _IntroSkeleton(),
                AiResponseWaitingState(:final reply) => _WaitingView(
                  reply: reply,
                ),
                AiResponseSuccessState(:final reply, :final result) =>
                  _ResultView(reply: reply, result: result),
                AiResponseErrorState(:final message, :final canRetry) =>
                  _ErrorView(message: message, canRetry: canRetry),
              },
            );
          },
        ),
      ),
    );
  }
}

/// الهيكل المشترك للصفحة: أيقونة + عنوان + وصف + كارت + تنبيه + أزرار.
class _PageLayout extends StatelessWidget {
  const _PageLayout({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.card,
    required this.notice,
    required this.primary,
    this.showResearch = true,
  });

  final Widget icon;
  final Widget title;
  final Widget subtitle;
  final Widget card;
  final Widget notice;
  final Widget primary;
  final bool showResearch;

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Center(child: icon),
          const SizedBox(height: 16),
          title,
          const SizedBox(height: 8),
          subtitle,
          const SizedBox(height: 24),
          card,
          const SizedBox(height: 16),
          notice,
          const SizedBox(height: 32),
          primary,
          if (showResearch) ...[
            const SizedBox(height: 12),
            Center(
              child: TextButton(
                // يرجع لصفحة كتابة الأعراض والكلام لسه موجود.
                onPressed: () => Navigator.of(context).maybePop(),
                child: const Text(
                  'إعادة البحث',
                  style: TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 14,
                    color: AiStyle.subtitle,
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

const _disclaimer = AiNoticeCard(
  icon: Icons.info_outline_rounded,
  boldPrefix: 'تنبيه مهم:',
  text:
      'هذه التوصيات للمساعدة في اختيار التخصص فقط وليست تشخيصًا طبيًا. استشر الطبيب لتقييم حالتك بشكل دقيق.',
);

// ---------------- ١. shimmer الصفحة كلها ----------------

class _IntroSkeleton extends StatelessWidget {
  const _IntroSkeleton();

  @override
  Widget build(BuildContext context) {
    return const AiShimmer(
      child: _PageLayout(
        showResearch: false,
        icon: ShimmerBox(width: 96, height: 96, circle: true),
        title: Center(child: ShimmerBox(width: 170, height: 20)),
        subtitle: Column(
          children: [
            ShimmerBox(width: double.infinity, height: 12),
            SizedBox(height: 8),
            ShimmerBox(width: 120, height: 12),
          ],
        ),
        card: _CardSkeleton(),
        notice: ShimmerBox(height: 56, radius: 14),
        primary: Column(
          children: [
            ShimmerBox(height: 48, radius: 12),
            SizedBox(height: 22),
            ShimmerBox(width: 80, height: 14),
          ],
        ),
      ),
    );
  }
}

class _CardSkeleton extends StatelessWidget {
  /// [shimmerInside]: الكارت يفضل أبيض والسطور بس هي اللي بتلمع.
  const _CardSkeleton({this.shimmerInside = false});

  final bool shimmerInside;

  @override
  Widget build(BuildContext context) {
    const lines = Column(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: [
        Row(
          textDirection: TextDirection.rtl,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            ShimmerBox(width: 90, height: 18),
            ShimmerBox(width: 72, height: 28, radius: 14),
          ],
        ),
        SizedBox(height: 14),
        ShimmerBox(width: double.infinity, height: 12),
        SizedBox(height: 8),
        ShimmerBox(width: 160, height: 12),
      ],
    );

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: AiStyle.card,
      child: shimmerInside ? const AiShimmer(child: lines) : lines,
    );
  }
}

// ---------------- ٢. مستني رد الـ AI ----------------

class _WaitingView extends StatelessWidget {
  const _WaitingView({required this.reply});

  final String reply;

  @override
  Widget build(BuildContext context) {
    return _PageLayout(
      icon: Container(
        width: 96,
        height: 96,
        alignment: Alignment.center,
        decoration: const BoxDecoration(
          color: AiStyle.tealLight,
          shape: BoxShape.circle,
        ),
        child: const SizedBox(
          width: 40,
          height: 40,
          child: CircularProgressIndicator(strokeWidth: 3, color: AiStyle.teal),
        ),
      ),
      title: const Text(
        'جاري تحليل الأعراض...',
        textAlign: TextAlign.center,
        textDirection: TextDirection.rtl,
        style: AiStyle.headingText,
      ),
      subtitle: Text(
        reply.isNotEmpty && _isArabic(reply)
            ? reply
            : 'المساعد بيراجع اللي كتبته عشان يقترح التخصص المناسب، استنى ثواني.',
        textAlign: TextAlign.center,
        textDirection: TextDirection.rtl,
        style: AiStyle.subtitleText,
      ),
      // مكان الرد: shimmer لحد ما يوصل.
      card: const _CardSkeleton(shimmerInside: true),
      notice: _disclaimer,
      primary: const AiPrimaryButton(label: 'عرض الأطباء', onPressed: null),
    );
  }
}

// ---------------- ٣. النتيجة ----------------

class _ResultView extends StatelessWidget {
  const _ResultView({required this.reply, required this.result});

  final String reply;
  final AiResultModel? result;

  @override
  Widget build(BuildContext context) {
    final result = this.result;
    final hasSpecialty = result != null && result.hasSpecialty;
    final urgent =
        result != null && (result.emergency || result.urgency == 'high');

    return _PageLayout(
      icon: Container(
        width: 96,
        height: 96,
        decoration: const BoxDecoration(
          color: AiStyle.successBg,
          shape: BoxShape.circle,
        ),
        child: const Icon(
          Icons.check_rounded,
          size: 64,
          color: AiStyle.success,
        ),
      ),
      title: Text(
        hasSpecialty ? 'التخصصات المقترحة' : 'رد المساعد',
        textAlign: TextAlign.center,
        textDirection: TextDirection.rtl,
        style: AiStyle.headingText,
      ),
      subtitle: Text(
        hasSpecialty
            ? 'بناءً على المعلومات التي أدخلتها، قد تكون هذه التخصصات مناسبة لبدء رحلة الحجز.'
            : 'المساعد مقدرش يحدد تخصص من اللي كتبته، جرّب توضّح الأعراض أكتر.',
        textAlign: TextAlign.center,
        textDirection: TextDirection.rtl,
        style: AiStyle.subtitleText,
      ),
      card: hasSpecialty
          ? _SpecialtyCard(result: result)
          : _ReplyCard(
              text: result?.summary.isNotEmpty == true
                  ? result!.summary
                  : reply,
            ),
      notice: urgent
          ? AiNoticeCard(
              danger: true,
              icon: Icons.emergency_outlined,
              boldPrefix: 'تنبيه عاجل:',
              // نص الـ AI بيرجع بلغة رسالة المستخدم؛ لو مش عربي
              // نستخدم رسالة عربي ثابتة عشان الكارت ميبقاش مخلوط.
              text:
                  result.whenToSeekCare.isNotEmpty &&
                      _isArabic(result.whenToSeekCare)
                  ? result.whenToSeekCare
                  : 'الأعراض دي محتاجة اهتمام سريع. لو الألم شديد أو بيزيد أو معاه ضيق تنفس أو دوخة، توجه فورًا لأقرب قسم طوارئ.',
            )
          : _disclaimer,
      primary: AiPrimaryButton(
        label: 'عرض الأطباء',
        onPressed: () => Navigator.of(context).pushNamed(
          AppRoutes.doctors,
          arguments: hasSpecialty ? result.specialtyApiName : null,
        ),
      ),
    );
  }
}

class _SpecialtyCard extends StatelessWidget {
  const _SpecialtyCard({required this.result});

  final AiResultModel result;

  @override
  Widget build(BuildContext context) {
    final reason = result.specialtyReason.isNotEmpty
        ? result.specialtyReason
        : result.summary;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: AiStyle.card,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            textDirection: TextDirection.rtl,
            children: [
              Expanded(
                child: Text(
                  _specialtyLabel(context, result),
                  textDirection: TextDirection.rtl,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 16,
                    fontWeight: FontWeight.bold,
                    color: AiStyle.heading,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 4,
                ),
                decoration: BoxDecoration(
                  color: AiStyle.tealLight,
                  borderRadius: BorderRadius.circular(20),
                ),
                child: const Text(
                  'مقترح',
                  style: TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 12,
                    color: AiStyle.tealText,
                  ),
                ),
              ),
            ],
          ),
          if (reason.isNotEmpty) ...[
            const SizedBox(height: 8),
            Text(
              reason,
              textDirection: _isArabic(reason)
                  ? TextDirection.rtl
                  : TextDirection.ltr,
              textAlign: TextAlign.start,
              style: AiStyle.subtitleText,
            ),
          ],
        ],
      ),
    );
  }
}

class _ReplyCard extends StatelessWidget {
  const _ReplyCard({required this.text});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: AiStyle.card,
      child: Text(
        text.isEmpty ? 'مفيش رد من المساعد.' : text,
        textDirection: _isArabic(text) || text.isEmpty
            ? TextDirection.rtl
            : TextDirection.ltr,
        style: AiStyle.subtitleText.copyWith(fontSize: 13),
      ),
    );
  }
}

// ---------------- خطأ ----------------

class _ErrorView extends StatelessWidget {
  const _ErrorView({required this.message, required this.canRetry});

  final String message;
  final bool canRetry;

  @override
  Widget build(BuildContext context) {
    return _PageLayout(
      icon: Container(
        width: 96,
        height: 96,
        decoration: const BoxDecoration(
          color: AiStyle.dangerBg,
          shape: BoxShape.circle,
        ),
        child: const Icon(
          Icons.error_outline_rounded,
          size: 52,
          color: AiStyle.danger,
        ),
      ),
      title: const Text(
        'حصلت مشكلة',
        textAlign: TextAlign.center,
        textDirection: TextDirection.rtl,
        style: AiStyle.headingText,
      ),
      subtitle: Text(
        message,
        textAlign: TextAlign.center,
        textDirection: TextDirection.rtl,
        style: AiStyle.subtitleText,
      ),
      card: const SizedBox.shrink(),
      notice: _disclaimer,
      // لو الإعادة مش هتفرق، الزرار الأساسي يرجّعه يكتب الأعراض تاني.
      showResearch: canRetry,
      primary: canRetry
          ? AiPrimaryButton(
              label: 'حاول تاني',
              onPressed: () => context.read<AiResponseCubit>().retry(),
            )
          : AiPrimaryButton(
              label: 'إعادة البحث',
              onPressed: () => Navigator.of(context).maybePop(),
            ),
    );
  }
}

// ---------------- helpers ----------------

bool _isArabic(String text) => RegExp(r'[؀-ۿ]').hasMatch(text);

/// تخصصات ممكن الـ AI يرجعها ومش موجودة في ترجمات التطبيق.
const Map<String, String> _extraSpecialtyNames = {
  'internal_medicine': 'باطنة',
  'general_medicine': 'باطنة',
  'general_practice': 'ممارس عام',
  'family_medicine': 'طب الأسرة',
  'general_surgery': 'جراحة عامة',
  'nephrology': 'الكلى',
  'oncology': 'الأورام',
  'hematology': 'أمراض الدم',
  'obstetrics_gynecology': 'النساء والتوليد',
};

String _specialtyLabel(BuildContext context, AiResultModel result) {
  final extra = _extraSpecialtyNames[result.specialtyId.toLowerCase()];
  if (extra != null) return extra;

  final apiName = result.specialtyApiName;
  return AppLocalizations.of(context)?.specialtyName(apiName) ?? apiName;
}
