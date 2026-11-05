import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:flutter/material.dart';

/// ألوان وخطوط شاشات المساعد (من الديزاين).
abstract class AiStyle {
  static const Color background = AppColors.whiteColor;
  static const Color title = Color(0xFF1A4A4A);
  static const Color heading = AppColors.blackColor;
  static const Color subtitle = Color(0xFF525A6A);
  static const Color hint = Color(0xFF98A2B3);
  static const Color border = Color(0xFFDDE3EA);
  static const Color teal = Color(0xFF39C0B8);
  static const Color tealLight = Color(0xFFE3F5F3);
  static const Color tealText = Color(0xFF2E9E97);
  static const Color warningBg = Color(0xFFFFF4E3);
  static const Color warningBorder = Color(0xFFFFDDA8);
  static const Color warningIcon = Color(0xFFF59E0B);
  static const Color successBg = Color(0xFFE3F6E1);
  static const Color success = Color(0xFF43B649);
  static const Color dangerBg = Color(0xFFFDECEC);
  static const Color dangerBorder = Color(0xFFF5B5B5);
  static const Color danger = Color(0xFFD92D20);

  static const TextStyle headingText = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 18,
    fontWeight: FontWeight.bold,
    color: heading,
  );

  static const TextStyle subtitleText = TextStyle(
    fontFamily: 'Cairo',
    fontSize: 12,
    height: 1.6,
    color: subtitle,
  );

  static BoxDecoration card = BoxDecoration(
    color: Colors.white,
    borderRadius: BorderRadius.circular(16),
    border: Border.all(color: border),
    boxShadow: [
      BoxShadow(
        color: const Color(0xFF101828).withValues(alpha: 0.04),
        blurRadius: 12,
        offset: const Offset(0, 4),
      ),
    ],
  );
}

/// AppBar فاضي فيه سهم الرجوع بس (زي الديزاين).
PreferredSizeWidget aiAppBar(BuildContext context) {
  return AppBar(
    backgroundColor: AiStyle.background,
    surfaceTintColor: Colors.transparent,
    elevation: 0,
    leading: IconButton(
      icon: const Icon(Icons.arrow_back, color: AppColors.blackColor),
      onPressed: () => Navigator.of(context).maybePop(),
    ),
  );
}

/// الكارت البرتقالي (أو الأحمر في حالة الطوارئ) بالتنبيه.
class AiNoticeCard extends StatelessWidget {
  const AiNoticeCard({
    super.key,
    required this.text,
    this.boldPrefix,
    this.icon = Icons.warning_amber_rounded,
    this.danger = false,
  });

  final String text;
  final String? boldPrefix;
  final IconData icon;
  final bool danger;

  @override
  Widget build(BuildContext context) {
    final color = danger ? AiStyle.danger : AiStyle.warningIcon;
    const textStyle = TextStyle(
      fontFamily: 'Cairo',
      fontSize: 11,
      height: 1.6,
      color: AiStyle.subtitle,
    );

    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
      decoration: BoxDecoration(
        color: danger ? AiStyle.dangerBg : AiStyle.warningBg,
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: danger ? AiStyle.dangerBorder : AiStyle.warningBorder,
        ),
      ),
      child: Row(
        textDirection: TextDirection.rtl,
        children: [
          Icon(icon, color: color, size: 26),
          const SizedBox(width: 12),
          Expanded(
            child: Text.rich(
              TextSpan(
                children: [
                  if (boldPrefix != null)
                    TextSpan(
                      text: '$boldPrefix ',
                      style: textStyle.copyWith(
                        fontWeight: FontWeight.bold,
                        color: AiStyle.heading,
                      ),
                    ),
                  TextSpan(text: text),
                ],
              ),
              textDirection: TextDirection.rtl,
              style: textStyle,
            ),
          ),
        ],
      ),
    );
  }
}

/// الزرار التيل الكبير.
class AiPrimaryButton extends StatelessWidget {
  const AiPrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.loading = false,
  });

  final String label;
  final VoidCallback? onPressed;
  final bool loading;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: 48,
      width: double.infinity,
      child: FilledButton(
        onPressed: loading ? null : onPressed,
        style: FilledButton.styleFrom(
          backgroundColor: AiStyle.teal,
          disabledBackgroundColor: AiStyle.teal.withValues(alpha: 0.5),
          foregroundColor: AiStyle.title,
          disabledForegroundColor: AiStyle.title.withValues(alpha: 0.6),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(12),
          ),
        ),
        child: loading
            ? const SizedBox(
                width: 22,
                height: 22,
                child: CircularProgressIndicator(
                  strokeWidth: 2.5,
                  color: AiStyle.title,
                ),
              )
            : Text(
                label,
                style: const TextStyle(
                  fontFamily: 'Cairo',
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                ),
              ),
      ),
    );
  }
}

/// Shimmer effect: بيلمّع أي ShimmerBox جواه.
class AiShimmer extends StatefulWidget {
  const AiShimmer({super.key, required this.child});

  final Widget child;

  @override
  State<AiShimmer> createState() => _AiShimmerState();
}

class _AiShimmerState extends State<AiShimmer>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(milliseconds: 1400),
  )..repeat();

  static const Color _base = Color(0xFFE4E9F0);
  static const Color _highlight = Color(0xFFF7F9FC);

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _controller,
      child: widget.child,
      builder: (context, child) {
        return ShaderMask(
          blendMode: BlendMode.srcATop,
          shaderCallback: (bounds) => LinearGradient(
            begin: const Alignment(-1, -0.3),
            end: const Alignment(1, 0.3),
            colors: const [_base, _highlight, _base],
            stops: const [0.35, 0.5, 0.65],
            transform: _SlideGradient(_controller.value),
          ).createShader(bounds),
          child: child,
        );
      },
    );
  }
}

class _SlideGradient extends GradientTransform {
  const _SlideGradient(this.percent);

  final double percent;

  @override
  Matrix4? transform(Rect bounds, {TextDirection? textDirection}) {
    // من اليمين للشمال عشان الصفحة عربي.
    return Matrix4.translationValues(bounds.width * (1 - percent * 2), 0, 0);
  }
}

/// مستطيل رمادي جوه الـ shimmer.
class ShimmerBox extends StatelessWidget {
  const ShimmerBox({
    super.key,
    this.width,
    required this.height,
    this.radius = 8,
    this.circle = false,
  });

  final double? width;
  final double height;
  final double radius;
  final bool circle;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: width,
      height: height,
      decoration: BoxDecoration(
        color: const Color(0xFFE4E9F0),
        shape: circle ? BoxShape.circle : BoxShape.rectangle,
        borderRadius: circle ? null : BorderRadius.circular(radius),
      ),
    );
  }
}
