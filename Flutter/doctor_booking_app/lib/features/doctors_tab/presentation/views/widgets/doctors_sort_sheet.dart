import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctors_sheet_widgets.dart';
import 'package:flutter/material.dart';

enum DoctorsSort { none, rating, nearest, price, experience }

extension DoctorsSortLabel on DoctorsSort {
  String get label => switch (this) {
        DoctorsSort.none => 'الترتيب',
        DoctorsSort.rating => 'الأعلى تقييما',
        DoctorsSort.nearest => 'أقرب موعد',
        DoctorsSort.price => 'السعر الأقل',
        DoctorsSort.experience => 'الأكثر خبرة',
      };
}

/// اختيار الترتيب من الـ bottom sheet.
/// بيرجع `null` لو المستخدم قفل الشيت من غير ما يطبّق.
Future<DoctorsSort?> showDoctorsSortSheet({
  required BuildContext context,
  required DoctorsSort current,
}) {
  return showModalBottomSheet<DoctorsSort>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (sheetContext) => _DoctorsSortSheet(current: current),
  );
}

class _DoctorsSortSheet extends StatefulWidget {
  const _DoctorsSortSheet({required this.current});

  final DoctorsSort current;

  @override
  State<_DoctorsSortSheet> createState() => _DoctorsSortSheetState();
}

class _DoctorsSortSheetState extends State<_DoctorsSortSheet> {
  static const List<DoctorsSort> _options = [
    DoctorsSort.rating,
    DoctorsSort.nearest,
    DoctorsSort.price,
    DoctorsSort.experience,
  ];

  late DoctorsSort? _selected =
      widget.current == DoctorsSort.none ? null : widget.current;

  @override
  Widget build(BuildContext context) {
    return DoctorsSheetFrame(
      title: 'ترتيب حسب',
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: DoctorsSheetCard(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              ..._options.map(
                (option) => DoctorsSheetOptionRow(
                  label: option.label,
                  selected: _selected == option,
                  onTap: () => setState(() => _selected = option),
                ),
              ),
              const SizedBox(height: 24),
              SizedBox(
                height: 38,
                child: FilledButton(
                  onPressed: () =>
                      Navigator.of(context).pop(_selected ?? widget.current),
                  style: FilledButton.styleFrom(
                    backgroundColor: AppColors.blueColor,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(8),
                    ),
                  ),
                  child: const Text(
                    'تطبيق الترتيب',
                    style: DoctorsSheetStyle.button,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
