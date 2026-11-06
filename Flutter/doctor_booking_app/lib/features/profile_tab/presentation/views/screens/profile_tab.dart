import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/core/ui_utils/dialog_utils.dart';
import 'package:doctor_booking_app/features/my_data/presentation/views/screens/my_data_screen.dart';
import 'package:doctor_booking_app/features/profile_tab/presentation/view_model/profile_tab_events.dart';
import 'package:doctor_booking_app/features/profile_tab/presentation/view_model/profile_tab_states.dart';
import 'package:doctor_booking_app/features/profile_tab/presentation/view_model/profile_tab_view_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class ProfileTab extends StatefulWidget {
  const ProfileTab({super.key});

  @override
  State<ProfileTab> createState() => _ProfileTabState();
}

class _ProfileTabState extends State<ProfileTab> {
  ProfileTabViewModel viewModel = getIt<ProfileTabViewModel>();
  @override
  void initState() {
    super.initState();
    viewModel.doIntent(GetProfileEvent());
  }

  @override
  Widget build(BuildContext context) {
    var width = MediaQuery.sizeOf(context).width;
    var height = MediaQuery.sizeOf(context).height;
    return BlocProvider<ProfileTabViewModel>(
      create: (context) => viewModel,
      child: BlocConsumer<ProfileTabViewModel, ProfileTabStates>(
        builder: (context, state) {
          return Stack(
            children: [
              Image.asset(
                AppAssets.profileBg,
                width: double.infinity,
                height: double.infinity,
                fit: BoxFit.cover,
              ),
              SingleChildScrollView(
                padding: EdgeInsets.only(
                  top: 0.06 * height,
                  right: 0.04 * width,
                  left: 0.04 * width,
                ),
                child: Column(
                  children: [
                    CircleAvatar(
                      radius: 0.13 * width,
                      backgroundColor: AppColors.lightGreyColor,
                      backgroundImage:
                          state.userProfileState?.data?.avatar != null
                          ? NetworkImage(state.userProfileState!.data!.avatar!)
                          : null,
                      child: state.userProfileState?.data?.avatar == null
                          ? Icon(
                              Icons.person_outline,
                              color: AppColors.blueColor,
                              size: 0.1 * width,
                            )
                          : null,
                    ),
                    SizedBox(height: 0.01 * height),
                    Text(
                      AppLocalizations.of(context)!.profile,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    Text(
                      AppLocalizations.of(context)!.managing_data,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontSize: 12,
                        color: AppColors.greyColor,
                      ),
                    ),
                    SizedBox(height: 0.03 * height),
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: 0.03 * width,
                          ),
                          child: Row(
                            children: [
                              Icon(
                                Icons.person_outline,
                                color: AppColors.greyColor,
                              ),
                              SizedBox(width: 0.01 * width),
                              Text(
                                AppLocalizations.of(context)!.my_data,
                                style: Theme.of(context).textTheme.bodyMedium
                                    ?.copyWith(
                                      fontWeight: FontWeight.w400,
                                      color: AppColors.greyColor,
                                    ),
                              ),
                              Spacer(),
                              IconButton(
                                onPressed: () async{
                                  Navigator.push(context, MaterialPageRoute(builder: (context) =>  MyDataScreen(user: state.userProfileState!.data!),)).then((value) {
                                    viewModel.doIntent(GetProfileEvent());
                                  },);
                                },
                                icon: Icon(
                                  Icons.arrow_forward_ios,
                                  color: AppColors.greyColor,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Row(
                          children: [
                            Expanded(
                              child: Divider(
                                color: AppColors.secondDividerColor,
                              ),
                            ),
                          ],
                        ),
                        SizedBox(height: 0.02 * height),
                        Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: 0.03 * width,
                          ),
                          child: Row(
                            children: [
                              ImageIcon(
                                AssetImage(AppAssets.securityIcon),
                                color: AppColors.greyColor,
                              ),
                              SizedBox(width: 0.01 * width),
                              Text(
                                AppLocalizations.of(
                                  context,
                                )!.my_medical_insurance,
                                style: Theme.of(context).textTheme.bodyMedium
                                    ?.copyWith(
                                      fontWeight: FontWeight.w400,
                                      color: AppColors.greyColor,
                                    ),
                              ),
                              Spacer(),
                              IconButton(
                                onPressed: () {},
                                icon: Icon(
                                  Icons.arrow_forward_ios,
                                  color: AppColors.greyColor,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Row(
                          children: [
                            Expanded(
                              child: Divider(
                                color: AppColors.secondDividerColor,
                              ),
                            ),
                          ],
                        ),
                        SizedBox(height: 0.02 * height),
                        Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: 0.03 * width,
                          ),
                          child: Row(
                            children: [
                              ImageIcon(
                                AssetImage(AppAssets.speakerIcon),
                                color: AppColors.greyColor,
                              ),
                              SizedBox(width: 0.01 * width),
                              Text(
                                AppLocalizations.of(context)!.help_and_support,
                                style: Theme.of(context).textTheme.bodyMedium
                                    ?.copyWith(
                                      fontWeight: FontWeight.w400,
                                      color: AppColors.greyColor,
                                    ),
                              ),
                              Spacer(),
                              IconButton(
                                onPressed: () {},
                                icon: Icon(
                                  Icons.arrow_forward_ios,
                                  color: AppColors.greyColor,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Row(
                          children: [
                            Expanded(
                              child: Divider(
                                color: AppColors.secondDividerColor,
                              ),
                            ),
                          ],
                        ),
                        SizedBox(height: 0.02 * height),
                        Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: 0.03 * width,
                          ),
                          child: Row(
                            children: [
                              Icon(
                                Icons.lock_outline,
                                color: AppColors.greyColor,
                              ),
                              SizedBox(width: 0.01 * width),
                              Text(
                                AppLocalizations.of(context)!.privacy_and_terms,
                                style: Theme.of(context).textTheme.bodyMedium
                                    ?.copyWith(
                                      fontWeight: FontWeight.w400,
                                      color: AppColors.greyColor,
                                    ),
                              ),
                              Spacer(),
                              IconButton(
                                onPressed: () {},
                                icon: Icon(
                                  Icons.arrow_forward_ios,
                                  color: AppColors.greyColor,
                                ),
                              ),
                            ],
                          ),
                        ),
                        Row(
                          children: [
                            Expanded(
                              child: Divider(
                                color: AppColors.secondDividerColor,
                              ),
                            ),
                          ],
                        ),
                        SizedBox(height: 0.1 * height),
                        Row(
                          children: [
                            Expanded(
                              child: Divider(color: AppColors.lightGreyColor),
                            ),
                          ],
                        ),
                        SizedBox(height: 0.02 * height),
                        Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: 0.03 * width,
                          ),
                          child: Row(
                            children: [
                              IconButton(
                                onPressed: () {
                                  viewModel.doIntent(LogoutEvent());
                                },
                                icon: Icon(
                                  Icons.logout,
                                  color: AppColors.greyColor,
                                ),
                              ),
                              SizedBox(width: 0.01 * width),
                              Text(
                                AppLocalizations.of(context)!.logout,
                                style: Theme.of(context).textTheme.bodyMedium
                                    ?.copyWith(
                                      fontWeight: FontWeight.w400,
                                      color: AppColors.greyColor,
                                    ),
                              ),
                            ],
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
            ],
          );
        },
        listener: (context, state) {
          if (state.logoutState?.isLoading == true) {
            DialogUtils.showLoading(
              context: context,
              loadingText: AppLocalizations.of(context)!.loading,
            );
          } else if (state.logoutState?.isLoading == false &&
              state.logoutState?.errorMessage == null) {
            DialogUtils.removeLoading(context: context);
            Navigator.of(
              context,
            ).pushNamedAndRemoveUntil(AppRoutes.login, (route) => false);
          } else if (state.logoutState?.isLoading == false &&
              state.logoutState?.errorMessage != null) {
            DialogUtils.removeLoading(context: context);
            DialogUtils.showMessage(
              context: context,
              title: state.logoutState!.errorMessage!,
              message: state.logoutState!.errorMessage!,
            );
          }
        },
      ),
    );
  }
}
