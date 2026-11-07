import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_events.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_states.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_view_model.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/view_model/home_tab_events.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/view_model/home_tab_states.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/view_model/home_tab_view_model.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctor_card.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/widgets/doctor_card_actions.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/mappers/doctor_entity_mapper.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/views/widgets/speciality_card.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:doctor_booking_app/core/widgets/app_search_bar.dart';

class HomeTab extends StatefulWidget {
  const HomeTab({super.key});

  @override
  State<HomeTab> createState() => _HomeTabState();
}

class _HomeTabState extends State<HomeTab> {
  HomeTabViewModel viewModel = getIt<HomeTabViewModel>();
  final ScrollController _scrollController = ScrollController();
  final ValueNotifier<double> _scrollOffsetNotifier = ValueNotifier<double>(0.0);

  @override
  void initState() {
    super.initState();
    viewModel.doIntent(GetAvailableDoctorsEvent());
    viewModel.doIntent(GetProfileEvent());
    viewModel.doIntent(GetSpecialitiesEvent());
    _scrollController.addListener(() {
      _scrollOffsetNotifier.value = _scrollController.offset;
    });
  }

  @override
  void dispose() {
    _scrollController.dispose();
    _scrollOffsetNotifier.dispose(); 
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    var width = MediaQuery.sizeOf(context).width;
    var height = MediaQuery.sizeOf(context).height;
    var topSafeArea = MediaQuery.paddingOf(context).top;

    return BlocProvider<HomeTabViewModel>(
      create: (context) => viewModel,
      child: Stack(
        children: [
          Positioned(
            top: topSafeArea + (0.02 * height),
            left: 0.04 * width,
            right: 0.04 * width,
            child: ValueListenableBuilder<double>(
              valueListenable: _scrollOffsetNotifier,
              builder: (context, scrollOffset, child) {
                double backgroundOpacity = (1 - (scrollOffset / 150)).clamp(0.0, 1.0);
                return AnimatedOpacity(
                  opacity: backgroundOpacity,
                  duration: const Duration(milliseconds: 100),
                  child: child, 
                );
              },
              child: BlocBuilder<HomeTabViewModel, HomeTabStates>(
                builder: (context, state) {
                  if (state.userProfileState?.isLoading == true) {
                    return Center(child: CircularProgressIndicator(color: AppColors.primaryColor));
                  } else if (state.userProfileState?.isLoading == false && state.userProfileState?.errorMessage != null) {
                    return Center(child: Text(state.userProfileState!.errorMessage!, style: Theme.of(context).textTheme.bodyMedium));
                  } else {
                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        CircleAvatar(
                          radius: 0.05 * width,
                          backgroundColor: AppColors.activeBgNavBarColor,
                          backgroundImage: state.userProfileState?.data?.avatar != null 
                              ? NetworkImage(state.userProfileState!.data!.avatar!) : null,
                          child: state.userProfileState?.data?.avatar == null 
                              ? Icon(Icons.person_outline_rounded, color: AppColors.greyColor) : null,
                        ),
                        SizedBox(width: 0.02 * width),
                        Expanded(
                          child: Padding(
                            padding: EdgeInsets.only(top: 0.015 * height),
                            child: Text(
                              '${AppLocalizations.of(context)!.profile_greeting} ${state.userProfileState?.data?.fullName ?? ""}',
                              style: Theme.of(context).textTheme.bodyMedium,
                              maxLines: 1,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ),
                        Image.asset(
                          AppAssets.nabdaImage, 
                          width: 0.35 * width, 
                          height: 0.14 * height
                        ),
                      ],
                    );
                  }
                },
              ),
            ),
          ),
          SingleChildScrollView(
            controller: _scrollController,
            padding: EdgeInsets.only(
              top: topSafeArea + (0.10 * height), 
              left: 0.04 * width, 
              right: 0.04 * width
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: EdgeInsets.symmetric(horizontal: 0.04 * width, vertical: 0.01 * height),
                  decoration: BoxDecoration(
                    color: AppColors.pinputBgWhiteColor, 
                    borderRadius: BorderRadius.circular(0.04 * width),
                    border: Border.all(color: AppColors.lightGreyColor),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(AppLocalizations.of(context)!.search_header, style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w700)),
                      SizedBox(height: 0.015 * height),
                      Text(AppLocalizations.of(context)!.search_instruction, style: Theme.of(context).textTheme.labelSmall?.copyWith(color: AppColors.greyColor)),
                      SizedBox(height: 0.02 * height),
                      AppSearchBar(
                        hintText: AppLocalizations.of(context)!.search_hint,
                        readOnly: true,
                        onTap: () {
                          Navigator.of(context).pushNamed(AppRoutes.search);
                        },
                      ),
                      SizedBox(height: 0.01 * height,)
                    ],
                  ),
                ),
                
                SizedBox(height: 0.02 * height),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(AppLocalizations.of(context)!.specialities, style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w700),),
                    TextButton(
                      onPressed: () {
                        Navigator.of(context).pushNamed(AppRoutes.categories);
                      }, 
                      child: Text(AppLocalizations.of(context)!.view_all_specialities, style: Theme.of(context).textTheme.labelMedium?.copyWith(fontWeight: FontWeight.w400),)
                    ),
                  ],
                ),
                SizedBox(height: 0.01 * height),
                
                BlocBuilder<HomeTabViewModel, HomeTabStates>(
                  builder: (context, state) {
                    if (state.specialitiesState?.isLoading == true) {
                      return Center(child: CircularProgressIndicator(color: AppColors.primaryColor));
                    } else if (state.specialitiesState?.isLoading == false && state.specialitiesState?.errorMessage != null) {
                      return Center(child: Text(state.specialitiesState!.errorMessage!, style: Theme.of(context).textTheme.bodyMedium));
                    } else if (state.specialitiesState?.data != null) {
                      return SizedBox(
                        height: 0.09 * height,
                        child: ListView.separated(
                          scrollDirection: Axis.horizontal,
                          itemBuilder: (context, index) {
                            return SpecialityCard(specialityEntity: state.specialitiesState!.data![index]);
                          }, 
                          separatorBuilder: (context, index) => SizedBox(width: 0.03 * width), 
                          itemCount: state.specialitiesState!.data!.length 
                        )
                      );
                    }
                    return const SizedBox.shrink();
                  },
                ),
                
                SizedBox(height: 0.02 * height),
                Container(
                  width: double.infinity,
                  padding: EdgeInsets.symmetric(horizontal: 0.04 * width, vertical: 0.01 * height),
                  decoration: BoxDecoration(
                    color: AppColors.lightBgGreenColor,
                    borderRadius: BorderRadius.circular(0.04 * width),
                    border: Border.all(color: AppColors.darkBorderGreenColor)
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 0.1 * width,
                        height: 0.1 * width,
                        decoration: BoxDecoration(
                          color: AppColors.shadyBgGreenColor,
                          borderRadius: BorderRadius.circular(0.02 * width)
                        ),
                        child: Center(child: Icon(Icons.info_outline, color: AppColors.infoIconGreenColor)),
                      ),
                      SizedBox(width: 0.03 * width),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(AppLocalizations.of(context)!.ai_header, style: Theme.of(context).textTheme.labelMedium?.copyWith(color: AppColors.blackColor)),
                            SizedBox(height: 0.01 * height),
                            Text(AppLocalizations.of(context)!.ai_instruction, style: Theme.of(context).textTheme.labelSmall?.copyWith(color: AppColors.greyColor, fontSize: 10), maxLines: 2, overflow: TextOverflow.ellipsis),
                          ],
                        ),
                      ),
                      SizedBox(width: 0.04 * width),
                      ElevatedButton(
                        style: ElevatedButton.styleFrom(
                          padding: const EdgeInsets.symmetric(vertical: 7, horizontal: 20.5),
                          backgroundColor: AppColors.darkBorderGreenColor,
                          foregroundColor: AppColors.blackColor,
                          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12))
                        ),
                        onPressed: () {
                          Navigator.of(context).pushNamed(AppRoutes.aiScreen);
                        }, 
                        child: Text(AppLocalizations.of(context)!.try_it, style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize: 14))
                      )
                    ],
                  ),
                ),
                
                SizedBox(height: 0.02 * height),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(AppLocalizations.of(context)!.available_doctors, style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.w700)),
                    TextButton(
                      onPressed: () {
                        context.read<HomeViewModel>().doIntent(ChangeTabEvent(AppTab.doctors));
                      }, 
                      child: Text(AppLocalizations.of(context)!.view_all, style: Theme.of(context).textTheme.labelMedium?.copyWith(fontWeight: FontWeight.w400))
                    ),
                  ],
                ),
                SizedBox(height: 0.01 * height),
                
                BlocBuilder<HomeTabViewModel, HomeTabStates>(
                  builder: (context, state) {
                    if (state.availableDoctorsState?.isLoading == true) {
                      return Center(child: CircularProgressIndicator(color: AppColors.primaryColor));
                    } else if (state.availableDoctorsState?.isLoading == false && state.availableDoctorsState?.errorMessage != null) {
                      return Center(child: Text(state.availableDoctorsState!.errorMessage!, style: Theme.of(context).textTheme.bodyMedium));
                    } else if (state.availableDoctorsState?.isLoading == false && state.availableDoctorsState!.data!.isEmpty) {
                      return Center(child: Text(AppLocalizations.of(context)!.no_available_doctors, style: Theme.of(context).textTheme.bodyMedium));
                    } else if (state.availableDoctorsState?.data != null) {
                      // نفس كارت شاشة الأطباء عشان الزراير تشتغل بنفس الطريقة.
                      // Row مش ListView بارتفاع ثابت، عشان الكارت ياخد طوله
                      // الطبيعي وميحصلش overflow مع أي حجم خط.
                      final doctors = state.availableDoctorsState!.data!;
                      return SingleChildScrollView(
                        scrollDirection: Axis.horizontal,
                        child: Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            for (var i = 0; i < doctors.length; i++) ...[
                              if (i > 0) SizedBox(width: 0.04 * width),
                              SizedBox(
                                width: 0.8 * width,
                                child: Builder(
                                  builder: (context) {
                                    final doctor = doctors[i].toCardModel();
                                    return DoctorCard(
                                      doctor: doctor,
                                      onViewProfile: () => DoctorCardActions.openProfile(context, doctor),
                                      onQuickBook: () => DoctorCardActions.quickBook(context, doctor),
                                    );
                                  },
                                ),
                              ),
                            ],
                          ],
                        ),
                      );
                    }
                    return const SizedBox.shrink();
                  },
                ),
                SizedBox(height: 0.05 * height),
                BlocBuilder<HomeTabViewModel,HomeTabStates>(
                  builder: (context, state) {
                    if(state.userProfileState?.errorMessage!=null){
                      return SizedBox(
                        width: double.infinity,
                        child: ElevatedButton(
                          onPressed: () {
                            Navigator.pushReplacementNamed(context, AppRoutes.login);
                          }, 
                          child: Text(AppLocalizations.of(context)!.re_login)
                        ),
                      );
                    }
                    return const SizedBox.shrink();
                  },
                )
              ],
            ),
          ),
        ],
      ),
    );
  }
}
