import 'package:doctor_booking_app/core/localization/specialty_localization.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/core/widgets/app_search_bar.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/cubit/doctors_cubit.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/cubit/doctors_states.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctor_card.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctor_card_actions.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctors_filter_sheet.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctors_sort_sheet.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class DoctorsTab extends StatelessWidget {
  const DoctorsTab({super.key, this.initialSpecialty});

  /// لو جاي من صفحة التخصصات: بيبدأ مفلتر بالتخصص ده.
  final String? initialSpecialty;

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => DoctorsCubit()..getDoctors(),
      child: _DoctorsView(initialSpecialty: initialSpecialty),
    );
  }
}

class _DoctorsView extends StatefulWidget {
  const _DoctorsView({this.initialSpecialty});

  final String? initialSpecialty;

  @override
  State<_DoctorsView> createState() => _DoctorsViewState();
}

class _DoctorsViewState extends State<_DoctorsView> {
  String _query = '';
  DoctorsFilterResult _filter = const DoctorsFilterResult();
  DoctorsSort _sort = DoctorsSort.none;

  @override
  void initState() {
    super.initState();
    final specialty = widget.initialSpecialty?.trim();
    if (specialty != null && specialty.isNotEmpty) {
      _filter = _filter.copyWith(specialties: {specialty});
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.backgroundColor,
      appBar: AppBar(
        backgroundColor: AppColors.backgroundColor,
        elevation: 0,
        leading: IconButton(
          icon: const Icon(Icons.arrow_back, color: AppColors.blackColor),
          onPressed: () => Navigator.of(context).maybePop(),
        ),
        title: const Text(
          'الأطباء',
          style: TextStyle(
            fontFamily: 'Cairo',
            fontSize: 18,
            fontWeight: FontWeight.w600,
            color: AppColors.blackColor,
          ),
        ),
        centerTitle: true,
      ),
      body: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16),
        child: Column(
          children: [
            AppSearchBar(
              hintText: 'ابحث عن الأطباء...',
              readOnly: true,
              onTap: () => Navigator.of(context).pushNamed(AppRoutes.search),
            ),
            const SizedBox(height: 12),
            BlocBuilder<DoctorsCubit, DoctorsStates>(
              builder: (context, state) {
                final all = state is DoctorsSuccessState
                    ? state.doctors
                    : const <DoctorModel>[];

                return Row(
                  textDirection: TextDirection.rtl,
                  children: [
                    Expanded(
                      child: _ToolbarButton(
                        icon: Icons.tune_rounded,
                        label: 'فلترة',
                        badgeCount: _filter.activeCount,
                        highlighted: _filter.isActive,
                        onTap: all.isEmpty ? null : () => _openFilter(all),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: _ToolbarButton(
                        icon: Icons.swap_vert_rounded,
                        label: _sort.label,
                        highlighted: _sort != DoctorsSort.none,
                        showChevron: true,
                        onTap: all.isEmpty ? null : _openSort,
                      ),
                    ),
                  ],
                );
              },
            ),
            const SizedBox(height: 12),
            Expanded(
              child: BlocBuilder<DoctorsCubit, DoctorsStates>(
                builder: (context, state) {
                  return switch (state) {
                    DoctorsInitialState() => const Center(
                      child: CircularProgressIndicator(),
                    ),
                    DoctorsLoadingState() => const Center(
                      child: CircularProgressIndicator(),
                    ),
                    DoctorsErrorState(:final message) => _ErrorView(
                      message: message,
                      onRetry: () => context.read<DoctorsCubit>().getDoctors(),
                    ),
                    DoctorsSuccessState(:final doctors) => _buildList(doctors),
                  };
                },
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildList(List<DoctorModel> doctors) {
    if (doctors.isEmpty) {
      return _EmptyView(
        title: 'مفيش أطباء متاحين دلوقتي',
        subtitle: 'جرّب تحدّث الصفحة كمان شوية.',
        onRetry: () => context.read<DoctorsCubit>().getDoctors(),
      );
    }

    final visible = _applyFilters(doctors);

    if (visible.isEmpty && _noDoctorsInSelectedSpecialties(doctors)) {
      // جاي من الـ AI أو التخصصات على تخصص ملوش دكاترة عندنا:
      // بنقول ده صراحة بدل "مفيش نتائج مطابقة".
      final l10n = AppLocalizations.of(context);
      final specialties = _filter.specialties;
      final name = specialties.length == 1
          ? (l10n?.specialtyName(specialties.first) ?? specialties.first)
          : null;

      return _EmptyView(
        title: name == null
            ? 'مفيش أطباء في التخصصات دي دلوقتي'
            : 'مفيش أطباء في تخصص $name دلوقتي',
        subtitle: 'تقدر تشوف كل الأطباء المتاحين وتختار منهم.',
        retryLabel: 'عرض كل الأطباء',
        onRetry: () => setState(
          () => _filter = _filter.copyWith(specialties: const <String>{}),
        ),
      );
    }

    if (visible.isEmpty) {
      return _EmptyView(
        title: 'مفيش نتائج مطابقة',
        subtitle: 'جرّب تغيّر الفلاتر أو تمسحها.',
        retryLabel: 'مسح الفلاتر',
        onRetry: () {
          setState(() {
            _query = '';
            _filter = const DoctorsFilterResult();
            _sort = DoctorsSort.none;
          });
        },
      );
    }

    return RefreshIndicator(
      onRefresh: () => context.read<DoctorsCubit>().getDoctors(),
      child: ListView.builder(
        padding: const EdgeInsets.only(bottom: 16),
        physics: const AlwaysScrollableScrollPhysics(),
        itemCount: visible.length,
        itemBuilder: (context, index) {
          final doctor = visible[index];
          return DoctorCard(
            doctor: doctor,
            onViewProfile: () => DoctorCardActions.openProfile(context, doctor),
            onQuickBook: () => DoctorCardActions.quickBook(context, doctor),
          );
        },
      ),
    );
  }

  /// التخصصات المختارة مفيهاش ولا دكتور خالص (مش الفلاتر التانية هي السبب).
  bool _noDoctorsInSelectedSpecialties(List<DoctorModel> doctors) {
    final selected = _filter.specialties
        .map((specialty) => specialty.trim().toLowerCase())
        .where((specialty) => specialty.isNotEmpty)
        .toSet();
    if (selected.isEmpty) return false;

    return !doctors.any(
      (doctor) => selected.contains(doctor.specialty.trim().toLowerCase()),
    );
  }

  List<DoctorModel> _applyFilters(List<DoctorModel> doctors) {
    final query = _query.trim().toLowerCase();

    final specialties = _filter.specialties
        .map((specialty) => specialty.trim().toLowerCase())
        .where((specialty) => specialty.isNotEmpty)
        .toSet();

    final governorates = _filter.governorates
        .map((governorate) => governorate.trim().toLowerCase())
        .where((governorate) => governorate.isNotEmpty)
        .toSet();

    final list = doctors.where((doctor) {
      if (specialties.isNotEmpty &&
          !specialties.contains(doctor.specialty.trim().toLowerCase())) {
        return false;
      }

      if (governorates.isNotEmpty &&
          !governorates.contains(doctor.governorate.trim().toLowerCase())) {
        return false;
      }

      if (_filter.onlyToday && !doctor.worksToday) return false;

      if (query.isNotEmpty) {
        final haystack = '${doctor.name} ${doctor.specialty} ${doctor.title}'
            .toLowerCase();
        if (!haystack.contains(query)) return false;
      }

      return true;
    }).toList();

    switch (_sort) {
      case DoctorsSort.none:
        break;
      case DoctorsSort.rating:
        list.sort((a, b) => b.rating.compareTo(a.rating));
      case DoctorsSort.price:
        list.sort((a, b) => a.consultationFee.compareTo(b.consultationFee));
      case DoctorsSort.nearest:
        list.sort((a, b) {
          final first = a.nearestAvailableSlot;
          final second = b.nearestAvailableSlot;
          if (first == null && second == null) return 0;
          if (first == null) return 1;
          if (second == null) return -1;
          return first.compareTo(second);
        });
      case DoctorsSort.experience:
        list.sort((a, b) => b.yearsOfExperience.compareTo(a.yearsOfExperience));
    }

    return list;
  }

  Future<void> _openFilter(List<DoctorModel> doctors) async {
    final result = await showDoctorsFilterSheet(
      context: context,
      doctors: doctors,
      initial: _filter,
    );

    if (!mounted || result == null) return;
    setState(() => _filter = result);
  }

  Future<void> _openSort() async {
    final result = await showDoctorsSortSheet(context: context, current: _sort);

    if (!mounted || result == null) return;
    setState(() => _sort = result);
  }
}

class _ToolbarButton extends StatelessWidget {
  const _ToolbarButton({
    required this.icon,
    required this.label,
    required this.onTap,
    this.highlighted = false,
    this.badgeCount = 0,
    this.showChevron = false,
  });

  final IconData icon;
  final String label;
  final VoidCallback? onTap;
  final bool highlighted;
  final int badgeCount;

  /// زرار الترتيب فيه سهم على الشمال، والفلترة محتواها في النص.
  final bool showChevron;

  @override
  Widget build(BuildContext context) {
    final enabled = onTap != null;
    final color = highlighted ? AppColors.blueColor : AppColors.blackColor;

    final content = <Widget>[
      Icon(icon, size: 20, color: color),
      const SizedBox(width: 6),
      Flexible(
        // مع السهم الكلام ياخد المساحة كلها عشان ما يتقصش.
        fit: showChevron ? FlexFit.tight : FlexFit.loose,
        child: Text(
          label,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: TextStyle(
            fontFamily: 'Cairo',
            fontSize: 14,
            fontWeight: FontWeight.w600,
            color: color,
          ),
        ),
      ),
      if (badgeCount > 0) ...[
        const SizedBox(width: 8),
        Container(
          width: 22,
          height: 22,
          alignment: Alignment.center,
          decoration: const BoxDecoration(
            color: AppColors.blueColor,
            shape: BoxShape.circle,
          ),
          child: Text(
            '$badgeCount',
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 12,
              fontWeight: FontWeight.bold,
              color: Colors.white,
              height: 1.1,
            ),
          ),
        ),
      ],
    ];

    return Opacity(
      opacity: enabled ? 1 : 0.5,
      child: Material(
        color: highlighted ? AppColors.activeBgNavBarColor : Colors.white,
        borderRadius: BorderRadius.circular(8),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(8),
          child: AnimatedContainer(
            duration: const Duration(milliseconds: 150),
            height: 46,
            padding: const EdgeInsets.symmetric(horizontal: 12),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(8),
              border: Border.all(
                color: highlighted
                    ? AppColors.blueColor
                    : AppColors.lightGreyColor,
              ),
            ),
            child: Row(
              textDirection: TextDirection.rtl,
              mainAxisAlignment: showChevron
                  ? MainAxisAlignment.start
                  : MainAxisAlignment.center,
              children: [
                ...content,
                if (showChevron) ...[
                  const SizedBox(width: 6),
                  Icon(Icons.keyboard_arrow_down, size: 20, color: color),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  const _ErrorView({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(Icons.cloud_off_rounded, size: 56, color: Colors.red),
          const SizedBox(height: 12),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 14,
              color: AppColors.blackColor,
            ),
          ),
          const SizedBox(height: 16),
          ElevatedButton.icon(
            onPressed: onRetry,
            icon: const Icon(Icons.refresh_rounded),
            label: const Text(
              'إعادة المحاولة',
              style: TextStyle(fontFamily: 'Cairo'),
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyView extends StatelessWidget {
  const _EmptyView({
    required this.title,
    required this.subtitle,
    required this.onRetry,
    this.retryLabel = 'تحديث',
  });

  final String title;
  final String subtitle;
  final VoidCallback onRetry;
  final String retryLabel;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Icon(
            Icons.search_off_rounded,
            size: 56,
            color: AppColors.greyColor,
          ),
          const SizedBox(height: 12),
          Text(
            title,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 16,
              fontWeight: FontWeight.w600,
              color: AppColors.blackColor,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            subtitle,
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 12,
              color: AppColors.greyColor,
            ),
          ),
          const SizedBox(height: 16),
          OutlinedButton(
            onPressed: onRetry,
            child: Text(
              retryLabel,
              style: const TextStyle(fontFamily: 'Cairo'),
            ),
          ),
        ],
      ),
    );
  }
}
