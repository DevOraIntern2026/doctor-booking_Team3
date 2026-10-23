import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/views/screens/appointments_tab.dart';
import 'package:doctor_booking_app/features/doctors_tab/presentation/views/screens/doctors_tab.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_events.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_states.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_view_model.dart';
import 'package:doctor_booking_app/features/home_tab/presentation/views/screens/home_tab.dart';
import 'package:doctor_booking_app/features/profile_tab/presentation/views/screens/profile_tab.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  HomeViewModel viewModel=getIt<HomeViewModel>();
  late double width;
  late double height;
  @override
  Widget build(BuildContext context) {
    width=MediaQuery.sizeOf(context).width;
    height=MediaQuery.sizeOf(context).height;
    return BlocProvider<HomeViewModel>(
      create: (context) => viewModel,
      child: BlocBuilder<HomeViewModel, HomeStates>(
        builder: (context, state) {
          return SafeArea(
            child: Scaffold(
              body: IndexedStack(
                index: state.selectedTab.index,
                children: const [
                  HomeTab(),
                  DoctorsTab(),
                  AppointmentsTab(),
                  ProfileTab(),
                ],
              ),
              bottomNavigationBar: BottomNavigationBar(
                type: BottomNavigationBarType.fixed,
                selectedItemColor: AppColors.blueColor,
                unselectedItemColor: AppColors.greyColor,
                currentIndex: state.selectedTab.index,
                onTap: (index) {
                  final tab = AppTab.values[index];
                  viewModel.doIntent(ChangeTabEvent(tab));
                },
                items: [
                  BottomNavigationBarItem(
                    icon: buildMyIcon(index: 0, activeIndex: state.selectedTab.index, imageName: AppAssets.homeIcon),
                    label: AppLocalizations.of(context)!.home,
                  ),
                  BottomNavigationBarItem(
                    icon: buildMyIcon(index: 1, activeIndex: state.selectedTab.index, imageName: AppAssets.doctorsIcon),
                    label: AppLocalizations.of(context)!.doctors,
                  ),
                  BottomNavigationBarItem(
                    icon: buildMyIcon(index: 2, activeIndex: state.selectedTab.index, imageName: AppAssets.appointmentsIcon),
                    label: AppLocalizations.of(context)!.appointments,
                  ),
                  BottomNavigationBarItem(
                    icon: buildMyIcon(index: 3, activeIndex: state.selectedTab.index, imageName: AppAssets.profileIcon),
                    label: AppLocalizations.of(context)!.profile,
                  ),
                ],
              ),
            )
          );
        },
      ),
    );
  }
  Widget buildMyIcon({required int index, required int activeIndex, required String imageName}) {
    return activeIndex == index
        ? Container(
            padding: EdgeInsets.symmetric(
                vertical: 0.01 * height, horizontal: 0.05 * width),
            decoration: BoxDecoration(
                color: AppColors.activeBgNavBarColor,
                borderRadius: BorderRadius.circular(0.16 * width)),
            child: ImageIcon(AssetImage(imageName)))
        : ImageIcon(AssetImage(imageName));
  }
}