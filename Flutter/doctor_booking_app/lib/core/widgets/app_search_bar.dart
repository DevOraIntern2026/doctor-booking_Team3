import 'dart:async';

import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:flutter/material.dart';

/// Search bar قابلة لإعادة الاستخدام في أي شاشة.
///
/// - [readOnly] = للشكل الثابت (unfocused) اللي بيودّي لصفحة البحث.
/// - [onDebouncedChanged] = بيتنادى بعد ما المستخدم يبطّل كتابة [debounce]
///   (ده اللي يتستخدم للسيرفر عشان ميعملش load كبير).
/// - البوردر بيتحول أزرق وقت الـ focus بس.
class AppSearchBar extends StatefulWidget {
  const AppSearchBar({
    super.key,
    this.controller,
    required this.hintText,
    this.onChanged,
    this.onDebouncedChanged,
    this.debounce = const Duration(milliseconds: 450),
    this.readOnly = false,
    this.autofocus = false,
    this.onTap,
  });

  final TextEditingController? controller;
  final String hintText;

  /// بيتنادى مع كل حرف (مناسب للفلترة المحلية).
  final ValueChanged<String>? onChanged;

  /// بيتنادى مرة واحدة بعد ما المستخدم يبطّل كتابة [debounce].
  final ValueChanged<String>? onDebouncedChanged;

  final Duration debounce;

  /// true = عرض بس: الخانة متستقبلش focus، والدوسة تنفّذ [onTap].
  final bool readOnly;

  final bool autofocus;

  /// بيتنادى لما المستخدم يدوس والخانة [readOnly].
  final VoidCallback? onTap;

  @override
  State<AppSearchBar> createState() => _AppSearchBarState();
}

class _AppSearchBarState extends State<AppSearchBar> {
  TextEditingController? _ownController;
  late final FocusNode _focusNode;
  Timer? _debounceTimer;
  String? _lastSent;
  bool _isFocused = false;

  TextEditingController get _controller => widget.controller ?? _ownController!;

  @override
  void initState() {
    super.initState();
    if (widget.controller == null) {
      _ownController = TextEditingController();
    }
    _focusNode = FocusNode()..addListener(_onFocusChanged);
  }

  void _onFocusChanged() {
    if (!mounted) return;
    setState(() => _isFocused = _focusNode.hasFocus);
  }

  void _handleChanged(String value) {
    widget.onChanged?.call(value);

    _debounceTimer?.cancel();
    if (widget.onDebouncedChanged == null) return;

    _debounceTimer = Timer(widget.debounce, () {
      if (!mounted) return;
      final query = value.trim();
      if (query == _lastSent) return; // منع request مكرر
      _lastSent = query;
      widget.onDebouncedChanged!(query);
    });
  }

  void _submit() {
    _debounceTimer?.cancel();
    _focusNode.unfocus();
    final query = _controller.text.trim();
    if (query == _lastSent) return;
    _lastSent = query;
    widget.onDebouncedChanged?.call(query);
  }

  @override
  void dispose() {
    _debounceTimer?.cancel();
    _focusNode
      ..removeListener(_onFocusChanged)
      ..dispose();
    _ownController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final borderColor =
        _isFocused ? AppColors.blueColor : AppColors.lightGreyColor;

    final bar = AnimatedContainer(
      duration: const Duration(milliseconds: 180),
      height: 52,
      decoration: BoxDecoration(
        color: AppColors.whiteColor,
        borderRadius: BorderRadius.circular(30),
        border: Border.all(color: borderColor, width: 1.2),
        boxShadow: [
          BoxShadow(
            color: (_isFocused ? AppColors.blueColor : AppColors.greyColor)
                .withValues(alpha: _isFocused ? 0.18 : 0.10),
            blurRadius: _isFocused ? 14 : 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: TextField(
        controller: _controller,
        focusNode: _focusNode,
        readOnly: widget.readOnly,
        autofocus: widget.autofocus,
        showCursor: !widget.readOnly,
        enableInteractiveSelection: !widget.readOnly,
        textDirection: TextDirection.rtl,
        textAlign: TextAlign.right,
        textInputAction: TextInputAction.search,
        onChanged: _handleChanged,
        onSubmitted: (_) => _submit(),
        onTapOutside: (_) => _focusNode.unfocus(),
        style: const TextStyle(
          fontSize: 14,
          fontWeight: FontWeight.w500,
          color: AppColors.blackColor,
          fontFamily: 'Cairo',
        ),
        decoration: InputDecoration(
          isDense: true,
          border: InputBorder.none,
          hintText: widget.hintText,
          hintTextDirection: TextDirection.rtl,
          hintStyle: const TextStyle(
            fontSize: 13,
            fontFamily: 'Cairo',
            color: AppColors.greyColor,
          ),
          prefixIcon: Icon(
            Icons.search,
            size: 20,
            color: _isFocused ? AppColors.blueColor : AppColors.greyColor,
          ),
          prefixIconConstraints: const BoxConstraints(minWidth: 44),
          suffixIcon: widget.readOnly
              ? null
              : ValueListenableBuilder<TextEditingValue>(
                  valueListenable: _controller,
                  builder: (context, value, _) {
                    if (value.text.isEmpty) return const SizedBox.shrink();
                    return IconButton(
                      icon: const Icon(Icons.close, size: 18),
                      color: AppColors.greyColor,
                      onPressed: () {
                        _controller.clear();
                        _handleChanged('');
                      },
                    );
                  },
                ),
          contentPadding: const EdgeInsets.symmetric(vertical: 14),
        ),
      ),
    );

    if (!widget.readOnly) return bar;

    // readOnly: الخانة نفسها متستقبلش لمس خالص → بتفضل unfocused دايمًا
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: widget.onTap,
      child: IgnorePointer(child: bar),
    );
  }
}
