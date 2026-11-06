import 'dart:io';

import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/user_profile_entity.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_events.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_states.dart';
import 'package:doctor_booking_app/features/my_data/presentation/view_model/my_data_view_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:image_picker/image_picker.dart';

class MyDataScreen extends StatefulWidget {
  final UserProfileEntity user;
  const MyDataScreen({super.key, required this.user});

  @override
  State<MyDataScreen> createState() => _MyDataScreenState();
}

class _MyDataScreenState extends State<MyDataScreen> {
  MyDataViewModel viewModel = getIt<MyDataViewModel>();
  Future<void> _pickAndUpdatePhoto(UserProfileEntity currentUser) async {
    final pickedFile = await ImagePicker().pickImage(
      source: ImageSource.gallery,
      maxWidth: 500,
      imageQuality: 80,
    );

    if (pickedFile == null) return;
    viewModel.doIntent(UploadAvatarEvent(File(pickedFile.path)));
    currentUser.avatar=viewModel.state.getProfileState!.data!.avatar;
  }
  @override
  Widget build(BuildContext context) {
    var width = MediaQuery.sizeOf(context).width;
    var height = MediaQuery.sizeOf(context).height;
    return BlocProvider<MyDataViewModel>(
      create: (context) => viewModel,
      child: BlocConsumer<MyDataViewModel, MyDataStates>(
        builder: (context, state) {
          return SafeArea(
            child: Stack(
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
                    foregroundColor: AppColors.blackColor,
                    title: Text(
                      AppLocalizations.of(context)!.my_data,
                      style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                  ),
                  body: SingleChildScrollView(
                    padding: EdgeInsets.symmetric(horizontal: 0.09 * width),
                    child: Column(
                      children: [
                        Container(
                          alignment: Alignment.center,
                          width: double.infinity,
                          child: Stack(
                            alignment: Alignment.bottomLeft,
                            children: [
                              CircleAvatar(
                                radius: 0.13 * width,
                                backgroundColor: AppColors.lightGreyColor,
                                backgroundImage:
                                    widget.user.avatar != null
                                    ? NetworkImage(
                                        widget.user.avatar!,
                                      )
                                    : null,
                                child: widget.user.avatar == null
                                    ? Icon(
                                        Icons.person_outline,
                                        color: AppColors.blueColor,
                                        size: 0.1 * width,
                                      )
                                    : null,
                              ),
                              InkWell(
                                onTap: () {
                                  _pickAndUpdatePhoto(widget.user);
                                },
                                child: Container(
                                  width: 0.09*width,
                                  height: 0.09*width,
                                  decoration: BoxDecoration(
                                    color: AppColors.whiteColor,
                                    border: Border.all(color: AppColors.blueColor),
                                    shape: BoxShape.circle
                                  ),
                                  child: Icon(Icons.camera_alt_outlined,color: AppColors.blueColor,),
                                ),
                              )
                            ],
                          ),
                        ),
                        SizedBox(height: 0.01*height,),
                        Text(widget.user.fullName!,style: Theme.of(context).textTheme.labelMedium?.copyWith(fontSize: 16,color: AppColors.blackColor),)
                      ],
                    ),
                  ),
                ),
              ],
            ),
          );
        },
        listener: (context, state) {},
      ),
    );
  }
}
