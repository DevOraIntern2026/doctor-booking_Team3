import 'package:doctor_booking_app/core/localization/specialty_localization.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/core/widgets/app_search_bar.dart';
import 'package:doctor_booking_app/features/search/data/models/search_result_model.dart';
import 'package:doctor_booking_app/features/search/presentation/cubit/search_cubit.dart';
import 'package:doctor_booking_app/features/search/presentation/cubit/search_states.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class SearchScreen extends StatelessWidget {
  const SearchScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return BlocProvider(
      create: (_) => SearchCubit(),
      child: const _SearchView(),
    );
  }
}

class _SearchView extends StatefulWidget {
  const _SearchView();

  @override
  State<_SearchView> createState() => _SearchViewState();
}

class _SearchViewState extends State<_SearchView> {
  final TextEditingController _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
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
          onPressed: () => Navigator.of(context).pop(),
        ),
        title: const Text(
          'ابحث عن طبيب',
          style: TextStyle(
            fontFamily: 'Cairo',
            fontSize: 18,
            color: AppColors.blackColor,
          ),
        ),
        centerTitle: true,
      ),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            AppSearchBar(
              controller: _controller,
              hintText: 'ابحث عن طبيب أو تخصص...',
              autofocus: true,
              onDebouncedChanged: (query) =>
                  context.read<SearchCubit>().search(query),
            ),
            const SizedBox(height: 16),
            Expanded(
              child: BlocBuilder<SearchCubit, SearchStates>(
                builder: (context, state) {
                  return switch (state) {
                    SearchInitialState() => const _HintView(),
                    SearchLoadingState() => const Center(
                      child: CircularProgressIndicator(),
                    ),
                    SearchSuccessState(:final query, :final result) =>
                      result.isEmpty
                          ? _EmptyView(query: query)
                          : _ResultsView(result: result),
                    SearchErrorState(:final query, :final message) =>
                      _ErrorView(query: query, message: message),
                  };
                },
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _HintView extends StatelessWidget {
  const _HintView();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Text(
        'اكتب اسم طبيب أو تخصص للبحث',
        style: TextStyle(
          fontFamily: 'Cairo',
          fontSize: 14,
          color: AppColors.greyColor,
        ),
      ),
    );
  }
}

class _EmptyView extends StatelessWidget {
  const _EmptyView({required this.query});

  final String query;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text(
            'مفيش نتائج لـ «$query»',
            textAlign: TextAlign.center,
            style: const TextStyle(
              fontFamily: 'Cairo',
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: AppColors.blackColor,
            ),
          ),
          const SizedBox(height: 10),
          const Text(
            'جرّب كلمة تانية، أو اوصف الأعراض وسيساعدك المساعد في تحديد التخصص المناسب.',
            textAlign: TextAlign.center,
            style: TextStyle(
              fontFamily: 'Cairo',
              fontSize: 12,
              color: AppColors.greyColor,
            ),
          ),
          const SizedBox(height: 20),
          SizedBox(
            width: double.infinity,
            height: 50,
            child: ElevatedButton(
              onPressed: () =>
                  Navigator.of(context).pushNamed(AppRoutes.aiScreen),
              style: ElevatedButton.styleFrom(
                backgroundColor: const Color(0xFF39C0B8),
                foregroundColor: const Color(0xFF1A4A4A),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                ),
              ),
              child: const Text(
                'ابدأ مع بنصة AI',
                style: TextStyle(fontFamily: 'Cairo', fontSize: 16),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  const _ErrorView({required this.query, required this.message});

  final String query;
  final String message;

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
            onPressed: () => context.read<SearchCubit>().search(query),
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

class _ResultsView extends StatelessWidget {
  const _ResultsView({required this.result});

  final SearchResultModel result;

  @override
  Widget build(BuildContext context) {
    return ListView(
      padding: EdgeInsets.zero,
      children: [
        if (result.specialties.isNotEmpty) ...[
          const _SectionTitle('التخصصات'),
          ...result.specialties.map((s) => _SpecialtyCard(specialty: s)),
        ],
        if (result.doctors.isNotEmpty) ...[
          const _SectionTitle('أطباء متاحون'),
          ...result.doctors.map((d) => _DoctorCard(doctor: d)),
        ],
      ],
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle(this.title);

  final String title;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Text(
        title,
        textDirection: TextDirection.rtl,
        style: const TextStyle(
          fontFamily: 'Cairo',
          fontSize: 14,
          fontWeight: FontWeight.w600,
          color: AppColors.blackColor,
        ),
      ),
    );
  }
}

class _SpecialtyCard extends StatelessWidget {
  const _SpecialtyCard({required this.specialty});

  final SearchSpecialtyModel specialty;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Material(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
        child: InkWell(
          borderRadius: BorderRadius.circular(14),
          // يفتح شاشة الأطباء متفلترة بالتخصص ده.
          onTap: () => Navigator.of(
            context,
          ).pushNamed(AppRoutes.doctors, arguments: specialty.name),
          child: _specialtyRow(context),
        ),
      ),
    );
  }

  Widget _specialtyRow(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(12),
      child: Row(
        textDirection: TextDirection.rtl,
        children: [
          const Icon(Icons.medical_services_outlined, color: Color(0xFF39C0B8)),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              AppLocalizations.of(context)?.specialtyName(specialty.name) ??
                  specialty.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                fontFamily: 'Cairo',
                fontSize: 15,
                fontWeight: FontWeight.w600,
                color: AppColors.blackColor,
              ),
            ),
          ),
          const Text(
            'عرض الأطباء',
            style: TextStyle(
              fontFamily: 'Cairo',
              fontSize: 12,
              color: AppColors.blueColor,
            ),
          ),
        ],
      ),
    );
  }
}

class _DoctorCard extends StatelessWidget {
  const _DoctorCard({required this.doctor});

  final SearchDoctorModel doctor;

  @override
  Widget build(BuildContext context) {
    final slot = doctor.nearestSlot;

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        textDirection: TextDirection.rtl,
        children: [
          ClipRRect(
            borderRadius: BorderRadius.circular(10),
            child: SizedBox(
              width: 56,
              height: 56,
              child: doctor.imageUrl.isEmpty
                  ? const _AvatarPlaceholder()
                  : Image.network(
                      doctor.imageUrl,
                      fit: BoxFit.cover,
                      errorBuilder: (_, _, _) => const _AvatarPlaceholder(),
                    ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  doctor.name.isEmpty ? 'طبيب' : doctor.name,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontFamily: 'Cairo',
                    fontSize: 14,
                    fontWeight: FontWeight.w600,
                    color: AppColors.blackColor,
                  ),
                ),
                if (doctor.specialty.isNotEmpty)
                  Text(
                    doctor.specialty,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontFamily: 'Cairo',
                      fontSize: 12,
                      color: AppColors.greyColor,
                    ),
                  ),
                if (slot != null)
                  Text(
                    'أقرب ميعاد: ${slot.date} - ${slot.time}',
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(
                      fontFamily: 'Cairo',
                      fontSize: 11,
                      color: AppColors.greyColor,
                    ),
                  ),
              ],
            ),
          ),
          TextButton(
            // بيفتح بروفايل الدكتور عشان يختار الميعاد ويحجز.
            onPressed: doctor.id.trim().isEmpty
                ? null
                : () => Navigator.of(
                    context,
                  ).pushNamed(AppRoutes.doctorProfile, arguments: doctor.id),
            child: const Text(
              'احجز',
              style: TextStyle(fontFamily: 'Cairo', color: AppColors.blueColor),
            ),
          ),
        ],
      ),
    );
  }
}

class _AvatarPlaceholder extends StatelessWidget {
  const _AvatarPlaceholder();

  @override
  Widget build(BuildContext context) {
    return const ColoredBox(
      color: Color(0xFFEDF5FF),
      child: Icon(Icons.person, color: Color(0xFF667085)),
    );
  }
}
