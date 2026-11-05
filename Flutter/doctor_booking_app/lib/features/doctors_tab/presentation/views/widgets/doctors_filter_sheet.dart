import 'package:doctor_booking_app/core/localization/specialty_localization.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/utils/governorate.dart';
import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctors_sheet_widgets.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

/// نتيجة الفلترة المختارة من الـ sheet.
class DoctorsFilterResult {
  const DoctorsFilterResult({
    this.specialties = const <String>{},
    this.governorates = const <String>{},
    this.onlyToday = false,
  });

  final Set<String> specialties;
  final Set<String> governorates;
  final bool onlyToday;

  bool get isActive =>
      specialties.isNotEmpty || governorates.isNotEmpty || onlyToday;

  /// عدد الفلاتر الشغالة (بتظهر في الـ badge).
  int get activeCount =>
      (specialties.isEmpty ? 0 : 1) +
      (governorates.isEmpty ? 0 : 1) +
      (onlyToday ? 1 : 0);

  DoctorsFilterResult copyWith({
    Set<String>? specialties,
    Set<String>? governorates,
    bool? onlyToday,
  }) {
    return DoctorsFilterResult(
      specialties: specialties ?? this.specialties,
      governorates: governorates ?? this.governorates,
      onlyToday: onlyToday ?? this.onlyToday,
    );
  }
}

Future<DoctorsFilterResult?> showDoctorsFilterSheet({
  required BuildContext context,
  required List<DoctorModel> doctors,
  required DoctorsFilterResult initial,
}) {
  final specialtyOptions = doctors
      .map((doctor) => doctor.specialty.trim())
      .where((specialty) => specialty.isNotEmpty)
      .toSet()
      .toList()
    ..sort();

  final governorateOptions = doctors
      .map((doctor) => doctor.governorate.trim())
      .where((governorate) => governorate.isNotEmpty)
      .toSet()
      .toList()
    ..sort();

  return showModalBottomSheet<DoctorsFilterResult>(
    context: context,
    isScrollControlled: true,
    backgroundColor: Colors.transparent,
    builder: (sheetContext) => _DoctorsFilterSheet(
      specialtyOptions: specialtyOptions,
      governorateOptions: governorateOptions,
      initial: initial,
    ),
  );
}

class _DoctorsFilterSheet extends StatefulWidget {
  const _DoctorsFilterSheet({
    required this.specialtyOptions,
    required this.governorateOptions,
    required this.initial,
  });

  final List<String> specialtyOptions;
  final List<String> governorateOptions;
  final DoctorsFilterResult initial;

  @override
  State<_DoctorsFilterSheet> createState() => _DoctorsFilterSheetState();
}

class _DoctorsFilterSheetState extends State<_DoctorsFilterSheet> {
  late final Set<String> _specialties = {...widget.initial.specialties};
  late final Set<String> _governorates = {...widget.initial.governorates};
  late bool _onlyToday = widget.initial.onlyToday;

  bool _specialtiesExpanded = true;
  String _governorateQuery = '';

  final ScrollController _specialtiesController = ScrollController();

  static const Color _chipBorder = AppColors.lightGreyColor;

  @override
  void dispose() {
    _specialtiesController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context);

    return DoctorsSheetFrame(
      title: 'فلترة الأطباء',
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            _specialtiesSection(l10n),
            _governoratesSection(),
            _availabilitySection(),
            const SizedBox(height: 32),
            _bottomBar(),
          ],
        ),
      ),
    );
  }

  Widget _specialtiesSection(AppLocalizations? l10n) {
    return DoctorsSheetCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          DoctorsSheetSectionTitle(
            title: 'التخصص',
            showDivider: _specialtiesExpanded,
            onTap: () =>
                setState(() => _specialtiesExpanded = !_specialtiesExpanded),
            trailing: Icon(
              _specialtiesExpanded
                  ? Icons.keyboard_arrow_up_rounded
                  : Icons.keyboard_arrow_down_rounded,
              size: 22,
              color: AppColors.blackColor,
            ),
          ),
          if (_specialtiesExpanded) ...[
            if (widget.specialtyOptions.isEmpty)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 12),
                child: Text(
                  'مفيش تخصصات متاحة',
                  textDirection: TextDirection.rtl,
                  style: DoctorsSheetStyle.option,
                ),
              )
            else
              // ارتفاع ثابت لحوالي ٤ تخصصات والباقي بالـ scroll.
              ConstrainedBox(
                constraints: const BoxConstraints(maxHeight: 128),
                child: Scrollbar(
                  controller: _specialtiesController,
                  thumbVisibility: true,
                  radius: const Radius.circular(8),
                  thickness: 6,
                  child: ListView(
                    controller: _specialtiesController,
                    shrinkWrap: true,
                    padding: const EdgeInsets.only(top: 6, bottom: 4),
                    children: widget.specialtyOptions
                        .map(
                          (specialty) => DoctorsSheetOptionRow(
                            isCheckbox: true,
                            label: l10n?.specialtyName(specialty) ?? specialty,
                            selected: _specialties.contains(specialty),
                            onTap: () => setState(() {
                              if (!_specialties.remove(specialty)) {
                                _specialties.add(specialty);
                              }
                            }),
                          ),
                        )
                        .toList(),
                  ),
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _governoratesSection() {
    final filtered = widget.governorateOptions.where((governorate) {
      final query = _governorateQuery.trim().toLowerCase();
      if (query.isEmpty) return true;
      final arabic = governorateLabel(governorate);
      return governorate.toLowerCase().contains(query) ||
          arabic.contains(query);
    }).toList();

    return DoctorsSheetCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const DoctorsSheetSectionTitle(title: 'المحافظة'),
          const SizedBox(height: 12),
          Container(
            height: 38,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            decoration: BoxDecoration(
              color: AppColors.whiteColor,
              borderRadius: BorderRadius.circular(19),
              border: Border.all(color: _chipBorder),
            ),
            child: Row(
              textDirection: TextDirection.rtl,
              children: [
                const Icon(
                  Icons.search,
                  size: 20,
                  color: AppColors.greyColor,
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: TextField(
                    textDirection: TextDirection.rtl,
                    onChanged: (value) =>
                        setState(() => _governorateQuery = value),
                    style: const TextStyle(
                      fontFamily: 'Cairo',
                      fontSize: 12,
                    ),
                    decoration: const InputDecoration(
                      isDense: true,
                      filled: false,
                      contentPadding: EdgeInsets.zero,
                      // الثيم العام بيحط border للـ TextField، هنا مش عايزينه.
                      border: InputBorder.none,
                      enabledBorder: InputBorder.none,
                      focusedBorder: InputBorder.none,
                      hintText: 'ابحث عن المحافظة...',
                      hintTextDirection: TextDirection.rtl,
                      hintStyle: TextStyle(
                        fontFamily: 'Cairo',
                        fontSize: 12,
                        color: AppColors.greyColor,
                      ),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          Wrap(
            textDirection: TextDirection.rtl,
            spacing: 12,
            runSpacing: 8,
            children: filtered
                .map(
                  (governorate) => _governorateChip(
                    label: governorateLabel(governorate),
                    selected: _governorates.contains(governorate),
                    onTap: () => setState(() {
                      if (!_governorates.remove(governorate)) {
                        _governorates.add(governorate);
                      }
                    }),
                  ),
                )
                .toList(),
          ),
          const SizedBox(height: 12),
        ],
      ),
    );
  }

  Widget _availabilitySection() {
    return DoctorsSheetCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          const DoctorsSheetSectionTitle(title: 'التوفر'),
          const SizedBox(height: 6),
          DoctorsSheetOptionRow(
            label: 'الكل',
            selected: !_onlyToday,
            onTap: () => setState(() => _onlyToday = false),
          ),
          DoctorsSheetOptionRow(
            label: 'اليوم',
            selected: _onlyToday,
            onTap: () => setState(() => _onlyToday = true),
          ),
          const SizedBox(height: 6),
        ],
      ),
    );
  }

  Widget _bottomBar() {
    return Row(
      textDirection: TextDirection.rtl,
      children: [
        Expanded(
          child: SizedBox(
            height: 38,
            child: OutlinedButton(
              onPressed: () => setState(() {
                _specialties.clear();
                _governorates.clear();
                _onlyToday = false;
              }),
              style: OutlinedButton.styleFrom(
                foregroundColor: AppColors.blueColor,
                backgroundColor: Colors.white,
                side: const BorderSide(color: AppColors.blueColor),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
              child: const Text('اعادة تعيين', style: DoctorsSheetStyle.button),
            ),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: SizedBox(
            height: 38,
            child: FilledButton(
              onPressed: () => Navigator.of(context).pop(
                DoctorsFilterResult(
                  specialties: {..._specialties},
                  governorates: {..._governorates},
                  onlyToday: _onlyToday,
                ),
              ),
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.blueColor,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(8),
                ),
              ),
              child: const Text('عرض النتائج', style: DoctorsSheetStyle.button),
            ),
          ),
        ),
      ],
    );
  }

  Widget _governorateChip({
    required String label,
    required bool selected,
    required VoidCallback onTap,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(6),
      child: AnimatedContainer(
        duration: const Duration(milliseconds: 150),
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(
          color: selected ? AppColors.activeBgNavBarColor : Colors.white,
          borderRadius: BorderRadius.circular(6),
          border: Border.all(
            color: selected ? AppColors.blueColor : _chipBorder,
          ),
        ),
        child: Text(
          label,
          style: TextStyle(
            fontFamily: 'Cairo',
            fontSize: 13,
            color: selected ? AppColors.blueColor : AppColors.blackColor,
          ),
        ),
      ),
    );
  }
}
