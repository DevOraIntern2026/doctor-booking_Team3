import 'dart:io';

import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/utils/governorate.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/my_data/domain/entities/edit_profile_request_entity.dart';
import 'package:doctor_booking_app/features/my_data/presentation/utils/my_data_validators.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_events.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_states.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_view_model.dart';
import 'package:doctor_booking_app/features/my_data/presentation/views/widgets/my_data_form_widgets.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:image_picker/image_picker.dart';

/// صفحة "بياناتي": تعديل البيانات الشخصية وصورة البروفايل.
/// [user] اختياري: لو مش موجود (البروفايل لسه بيحمّل) الصفحة بتجيبه بنفسها.
/// لما الحفظ ينجح بترجع `true`.
class MyDataScreen extends StatefulWidget {
  final UserProfileEntity? user;
  const MyDataScreen({super.key, this.user});

  @override
  State<MyDataScreen> createState() => _MyDataScreenState();
}

class _MyDataScreenState extends State<MyDataScreen> {
  MyDataViewModel viewModel = getIt<MyDataViewModel>();

  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _emailController = TextEditingController();
  final _phoneController = TextEditingController();
  String? _gender;
  String? _governorate;

  /// آخر نسخة من بيانات المستخدم (من البروفايل أو بعد رفع صورة).
  UserProfileEntity? _user;

  static const List<String> _genders = ['male', 'female'];

  @override
  void initState() {
    super.initState();
    _user = widget.user;
    if (_user != null) {
      _fillForm(_user!);
    } else {
      viewModel.doIntent(GetProfileEvent());
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _emailController.dispose();
    _phoneController.dispose();
    super.dispose();
  }

  void _fillForm(UserProfileEntity user) {
    _nameController.text = user.fullName ?? '';
    _emailController.text = user.email ?? '';
    _phoneController.text = user.phone ?? '';
    final gender = user.gender?.trim().toLowerCase();
    _gender = _genders.contains(gender) ? gender : null;
    final governorate = user.governorate?.trim().toLowerCase();
    _governorate = (governorate == null || governorate.isEmpty)
        ? null
        : governorate;
  }

  Future<void> _pickAndUpdatePhoto() async {
    if (viewModel.state.uploadAvatarState?.isLoading == true) return;

    final pickedFile = await ImagePicker().pickImage(
      source: ImageSource.gallery,
      maxWidth: 500,
      imageQuality: 80,
    );
    if (pickedFile == null || !mounted) return;

    // الصورة الجديدة بتوصل من الـ state بعد ما الرفع يخلص (في الـ listener)،
    // مش هنا، لأن الطلب لسه ماخلصش.
    viewModel.doIntent(UploadAvatarEvent(File(pickedFile.path)));
  }

  void _save() {
    if (viewModel.state.editProfileState?.isLoading == true) return;
    FocusScope.of(context).unfocus();
    if (!(_formKey.currentState?.validate() ?? false)) return;

    String? orNull(String value) =>
        value.trim().isEmpty ? null : value.trim();

    viewModel.doIntent(
      EditProfileEvent(
        EditProfileRequestEntity(
          fullName: _nameController.text.trim(),
          email: _emailController.text.trim(),
          phone: orNull(_phoneController.text),
          gender: _gender,
          governorate: _governorate,
        ),
      ),
    );
  }

  void _showSnack(String message, {bool error = false}) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(
        SnackBar(
          backgroundColor: error ? AppColors.redColor : AppColors.blueColor,
          content: Text(message),
        ),
      );
  }

  void _listener(BuildContext context, MyDataStates state) {
    // البروفايل وصل (لما الصفحة اتفتحت من غير user، أو بعد رفع صورة).
    final profile = state.getProfileState?.data;
    if (profile != null && !identical(profile, _user)) {
      final firstLoad = _user == null;
      setState(() {
        _user = profile;
        if (firstLoad) _fillForm(profile);
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final width = MediaQuery.sizeOf(context).width;

    return BlocProvider<MyDataViewModel>(
      create: (context) => viewModel,
      child: MultiBlocListener(
        listeners: [
          BlocListener<MyDataViewModel, MyDataStates>(
            listenWhen: (p, c) => p.getProfileState != c.getProfileState,
            listener: _listener,
          ),
          BlocListener<MyDataViewModel, MyDataStates>(
            listenWhen: (p, c) => p.uploadAvatarState != c.uploadAvatarState,
            listener: (context, state) {
              final upload = state.uploadAvatarState;
              if (upload?.isLoading != false) return;
              if (upload!.errorMessage != null) {
                _showSnack(upload.errorMessage!, error: true);
              } else {
                _showSnack(l10n.avatar_updated);
              }
            },
          ),
          BlocListener<MyDataViewModel, MyDataStates>(
            listenWhen: (p, c) => p.editProfileState != c.editProfileState,
            listener: (context, state) {
              final edit = state.editProfileState;
              if (edit?.isLoading != false) return;
              if (edit!.errorMessage != null) {
                _showSnack(edit.errorMessage!, error: true);
              } else {
                _showSnack(l10n.my_data_saved);
                Navigator.of(context).pop(true);
              }
            },
          ),
        ],
        child: BlocBuilder<MyDataViewModel, MyDataStates>(
          builder: (context, state) {
            final loadingProfile =
                _user == null && state.getProfileState?.isLoading != false;
            final profileError = _user == null
                ? state.getProfileState?.errorMessage
                : null;
            final saving = state.editProfileState?.isLoading == true;

            return Stack(
              children: [
                Image.asset(
                  AppAssets.profileBg,
                  width: double.infinity,
                  height: double.infinity,
                  fit: BoxFit.cover,
                ),
                Scaffold(
                  backgroundColor: AppColors.transparentColor,
                  appBar: AppBar(
                    elevation: 0,
                    centerTitle: true,
                    backgroundColor: AppColors.transparentColor,
                    surfaceTintColor: AppColors.transparentColor,
                    foregroundColor: AppColors.blackColor,
                    title: Text(
                      l10n.my_data,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  body: SafeArea(
                    top: false,
                    child: loadingProfile
                        ? const Center(child: CircularProgressIndicator())
                        : profileError != null
                        ? _ProfileLoadError(
                            message: profileError,
                            onRetry: () =>
                                viewModel.doIntent(GetProfileEvent()),
                          )
                        : _form(state, l10n, width, saving),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }

  Widget _form(
    MyDataStates state,
    AppLocalizations l10n,
    double width,
    bool saving,
  ) {
    final uploading = state.uploadAvatarState?.isLoading == true;
    final governorates = {
      ...governoratesArabic.keys,
      ?_governorate,
    }.toList();

    return Form(
      key: _formKey,
      child: ListView(
        padding: EdgeInsets.fromLTRB(0.05 * width, 8, 0.05 * width, 24),
        children: [
          Center(
            child: MyDataAvatar(
              avatarUrl: _user?.avatar?.toString(),
              radius: 0.16 * width,
              uploading: uploading,
              onCameraTap: saving ? null : _pickAndUpdatePhoto,
            ),
          ),
          const SizedBox(height: 10),
          Text(
            _user?.fullName ?? '',
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.labelMedium?.copyWith(
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: AppColors.blackColor,
            ),
          ),
          const SizedBox(height: 20),
          Text(
            l10n.personal_info,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(
              fontWeight: FontWeight.w700,
            ),
          ),
          const SizedBox(height: 12),
          MyDataField(
            label: l10n.full_name,
            child: MyDataTextField(
              controller: _nameController,
              icon: Icons.edit_outlined,
              enabled: !saving,
              validator: (v) => MyDataValidators.fullName(v, l10n),
            ),
          ),
          MyDataField(
            label: l10n.email,
            child: MyDataTextField(
              controller: _emailController,
              icon: Icons.mail_outline,
              enabled: !saving,
              keyboardType: TextInputType.emailAddress,
              textDirection: TextDirection.ltr,
              validator: (v) => MyDataValidators.email(v, l10n),
            ),
          ),
          MyDataField(
            label: l10n.phone_number,
            child: MyDataTextField(
              controller: _phoneController,
              icon: Icons.phone_outlined,
              hint: l10n.phone_hint,
              enabled: !saving,
              keyboardType: TextInputType.phone,
              textDirection: TextDirection.ltr,
              inputFormatters: [
                FilteringTextInputFormatter.digitsOnly,
                LengthLimitingTextInputFormatter(11),
              ],
              validator: (v) => MyDataValidators.phone(v, l10n),
            ),
          ),
          MyDataField(
            label: l10n.gender,
            child: MyDataDropdown(
              icon: Icons.person_add_alt_outlined,
              hint: l10n.gender,
              value: _gender,
              enabled: !saving,
              items: {
                'male': l10n.gender_male,
                'female': l10n.gender_female,
              },
              onChanged: (value) => setState(() => _gender = value),
            ),
          ),
          MyDataField(
            label: l10n.governorate,
            child: MyDataDropdown(
              icon: Icons.location_on_outlined,
              hint: l10n.governorate,
              value: _governorate,
              enabled: !saving,
              items: {for (final g in governorates) g: governorateLabel(g)},
              onChanged: (value) => setState(() => _governorate = value),
            ),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: SizedBox(
                  height: 50,
                  child: FilledButton(
                    onPressed: saving || uploading ? null : _save,
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.blueColor,
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    child: saving
                        ? const SizedBox(
                            width: 22,
                            height: 22,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.5,
                              color: Colors.white,
                            ),
                          )
                        : Text(l10n.save),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: SizedBox(
                  height: 50,
                  child: OutlinedButton(
                    onPressed: saving
                        ? null
                        : () => Navigator.of(context).maybePop(),
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.greyColor,
                      side: const BorderSide(color: AppColors.greyColor),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    child: Text(l10n.cancel),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _ProfileLoadError extends StatelessWidget {
  const _ProfileLoadError({required this.message, required this.onRetry});

  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(message, textAlign: TextAlign.center),
            const SizedBox(height: 16),
            ElevatedButton(
              onPressed: onRetry,
              child: Text(AppLocalizations.of(context)!.doctor_profile_retry),
            ),
          ],
        ),
      ),
    );
  }
}
