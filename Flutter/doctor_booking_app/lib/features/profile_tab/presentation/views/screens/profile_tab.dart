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

  /// بنفتح "بياناتي" حتى لو البروفايل لسه بيحمّل أو فشل،
  /// والصفحة نفسها بتجيبه لو مش معاها.
  Future<void> _openMyData(ProfileTabStates state) async {
    await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (context) =>
            MyDataScreen(user: state.userProfileState?.data),
      ),
    );
    if (!mounted) return;
    viewModel.doIntent(GetProfileEvent());
  }

  @override
  Widget build(BuildContext context) {
    var width = MediaQuery.sizeOf(context).width;
    var height = MediaQuery.sizeOf(context).height;
    final l10n = AppLocalizations.of(context)!;

    return BlocProvider<ProfileTabViewModel>(
      create: (context) => viewModel,
      child: BlocConsumer<ProfileTabViewModel, ProfileTabStates>(
        // الـ listener للخروج بس؛ من غير الشرط ده أي تحديث للبروفايل
        // كان بيعيد تشغيله (يقفل شاشة غلط أو يكرر رسالة الخطأ).
        listenWhen: (previous, current) =>
            previous.logoutState != current.logoutState,
        builder: (context, state) {
          final avatar = state.userProfileState?.data?.avatar;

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
                      backgroundColor: AppColors.activeBgNavBarColor,
                      backgroundImage: avatar != null
                          ? NetworkImage(avatar)
                          : null,
                      child: avatar == null
                          ? Icon(
                              Icons.person_outline,
                              color: AppColors.blueColor,
                              size: 0.14 * width,
                            )
                          : null,
                    ),
                    SizedBox(height: 0.01 * height),
                    Text(
                      l10n.profile,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    Text(
                      l10n.managing_data,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontSize: 12,
                        color: AppColors.greyColor,
                      ),
                    ),
                    SizedBox(height: 0.03 * height),
                    _ProfileMenuItem(
                      icon: const Icon(Icons.person_outline),
                      title: l10n.my_data,
                      onTap: () => _openMyData(state),
                    ),
                    _ProfileMenuItem(
                      icon: const ImageIcon(AssetImage(AppAssets.securityIcon)),
                      title: l10n.my_medical_insurance,
                      onTap: () =>
                          Navigator.of(context).pushNamed(AppRoutes.insurance),
                    ),
                    _ProfileMenuItem(
                      icon: const ImageIcon(AssetImage(AppAssets.speakerIcon)),
                      title: l10n.help_and_support,
                      onTap: null,
                    ),
                    _ProfileMenuItem(
                      icon: const Icon(Icons.lock_outline),
                      title: l10n.privacy_and_terms,
                      onTap: null,
                    ),
                    SizedBox(height: 0.1 * height),
                    Divider(color: AppColors.lightGreyColor),
                    InkWell(
                      onTap: state.logoutState?.isLoading == true
                          ? null
                          : () => viewModel.doIntent(LogoutEvent()),
                      child: Padding(
                        padding: EdgeInsets.symmetric(
                          horizontal: 0.03 * width,
                          vertical: 0.02 * height,
                        ),
                        child: Row(
                          children: [
                            const Icon(
                              Icons.logout,
                              color: AppColors.greyColor,
                            ),
                            SizedBox(width: 0.02 * width),
                            Text(
                              l10n.logout,
                              style: Theme.of(context).textTheme.bodyMedium
                                  ?.copyWith(
                                    fontWeight: FontWeight.w400,
                                    color: AppColors.greyColor,
                                  ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          );
        },
        listener: (context, state) {
          final logout = state.logoutState;
          if (logout == null) return;

          if (logout.isLoading == true) {
            DialogUtils.showLoading(
              context: context,
              loadingText: AppLocalizations.of(context)!.loading,
            );
            return;
          }

          // التوكن بيتمسح في الحالتين (نجاح أو فشل الطلب)،
          // فالمستخدم لازم يرجع لصفحة الدخول في الحالتين.
          DialogUtils.removeLoading(context: context);
          Navigator.of(
            context,
          ).pushNamedAndRemoveUntil(AppRoutes.login, (route) => false);
        },
      ),
    );
  }
}

/// صف في قايمة البروفايل: الصف كله بيتداس، مش السهم بس.
class _ProfileMenuItem extends StatelessWidget {
  const _ProfileMenuItem({
    required this.icon,
    required this.title,
    required this.onTap,
  });

  final Widget icon;
  final String title;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;

    return Column(
      children: [
        InkWell(
          onTap: onTap,
          child: Padding(
            padding: EdgeInsets.symmetric(
              horizontal: 0.03 * width,
              vertical: 14,
            ),
            child: Row(
              children: [
                IconTheme(
                  data: const IconThemeData(color: AppColors.greyColor),
                  child: icon,
                ),
                SizedBox(width: 0.02 * width),
                Expanded(
                  child: Text(
                    title,
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      fontWeight: FontWeight.w400,
                      color: AppColors.greyColor,
                    ),
                  ),
                ),
                const Icon(
                  Icons.arrow_forward_ios,
                  size: 18,
                  color: AppColors.greyColor,
                ),
              ],
            ),
          ),
        ),
        const Divider(height: 1, color: AppColors.secondDividerColor),
      ],
    );
  }
}
