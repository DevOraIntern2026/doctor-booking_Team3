// ignore_for_file: deprecated_member_use

import 'dart:ui';

import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class DoctorCard extends StatelessWidget {
  final DoctorEntity doctorEntity;

  const DoctorCard({super.key, required this.doctorEntity});

  @override
  Widget build(BuildContext context) {
    var width = MediaQuery.sizeOf(context).width;
    var height = MediaQuery.sizeOf(context).height;
    return Container(
      width: 0.9 * width,
      height: 0.4 * height,
      padding: EdgeInsets.symmetric(
        horizontal: 0.04 * width,
        vertical: 0.02 * height,
      ),
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        borderRadius: BorderRadius.circular(0.03 * width),
        border: Border.all(color: AppColors.lightGreyColor),
      ),
      child: Stack(
        fit: StackFit.expand,
        children: [
          Image.network(doctorEntity.image!, fit: BoxFit.cover),
          Positioned(
            top: 0.02 * height,
            left: 0.04 * width,
            right: 0.04 * width,
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Container(
                  padding: EdgeInsets.symmetric(
                    horizontal: 0.01 * width,
                    vertical: 0.01 * height,
                  ),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(0.02 * width),
                    color: AppColors.activeBgNavBarColor,
                  ),
                  child: Row(
                    children: [
                      Image.asset(AppAssets.ratingIcon),
                      SizedBox(width: 4),
                      Text(
                        doctorEntity.rating.toString(),
                        style: Theme.of(
                          context,
                        ).textTheme.bodyMedium?.copyWith(fontSize: 12),
                      ),
                    ],
                  ),
                ),
                Container(
                  padding: EdgeInsets.symmetric(
                    horizontal: 0.02 * width,
                    vertical: 0.01 * height,
                  ),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(0.02 * width),
                    color: AppColors.lightShadyBgGreenColor,
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 4,
                        height: 4,
                        color: AppColors.successColor,
                      ),
                      SizedBox(width: 4),
                      Text(
                        AppLocalizations.of(context)!.available_today,
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          color: AppColors.successColor,
                          fontSize: 10,
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          Positioned(
            bottom: 0,
            left: 0,
            right: 0,
            child: ClipRRect(
              borderRadius: BorderRadius.only(
                bottomLeft: Radius.circular(0.03 * width),
                bottomRight: Radius.circular(0.03 * width),
              ),
              child: BackdropFilter(
                filter: ImageFilter.blur(sigmaX: 7, sigmaY: 7),
                child: Container(
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [
                        AppColors.pinputBgWhiteColor.withOpacity(0.0),
                        AppColors.pinputBgWhiteColor.withOpacity(0.5),
                        AppColors.pinputBgWhiteColor.withOpacity(0.5),
                      ],
                      stops: const [0.0, 0.4, 1.0],
                    ),
                  ),
                  padding: EdgeInsets.only(
                    top: 0.06 * height,
                    bottom: 0.02 * height,
                    left: 0.04 * width,
                    right: 0.04 * width,
                  ),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        doctorEntity.name!,
                        style: Theme.of(context).textTheme.labelMedium
                            ?.copyWith(
                              color: AppColors.blackColor,
                              fontSize: 14,
                            ),
                      ),
                      SizedBox(height: 0.01 * height),
                      Container(
                        padding: EdgeInsets.symmetric(
                          horizontal: 0.02 * width,
                          vertical: 0.01 * height,
                        ),
                        decoration: BoxDecoration(
                          color: AppColors.lightGreyColor,
                          borderRadius: BorderRadius.circular(0.02 * width),
                        ),
                        child: Text(
                          doctorEntity.title!,
                          style: Theme.of(context).textTheme.bodyMedium
                              ?.copyWith(
                                fontSize: 10,
                                fontWeight: FontWeight.w400,
                              ),
                        ),
                      ),
                      SizedBox(height: 0.01 * height),

                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          Expanded(
                            child: Row(
                              children: [
                                Icon(
                                  Icons.access_time,
                                  color: AppColors.greyColor,
                                ),
                                SizedBox(width: 3),
                                Text(
                                  AppLocalizations.of(
                                    context,
                                  )!.temp_static_first_meeting,
                                  style: Theme.of(context).textTheme.labelMedium
                                      ?.copyWith(
                                        color: AppColors.greyColor,
                                        fontWeight: FontWeight.w400,
                                      ),
                                ),
                              ],
                            ),
                          ),
                          SizedBox(width: 4),
                          Expanded(
                            child: Row(
                              children: [
                                Icon(
                                  Icons.location_on_outlined,
                                  color: AppColors.greyColor,
                                ),
                                Text(
                                  doctorEntity.governorate!,
                                  style: Theme.of(context).textTheme.labelMedium
                                      ?.copyWith(
                                        color: AppColors.greyColor,
                                        fontWeight: FontWeight.w400,
                                      ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                      SizedBox(height: 0.01 * height),
                      Text(
                        '${AppLocalizations.of(context)!.starts_from} ${doctorEntity.consultationFee} ${AppLocalizations.of(context)!.egp}',
                        style: Theme.of(
                          context,
                        ).textTheme.bodyMedium?.copyWith(fontSize: 14),
                      ),
                      SizedBox(height: 0.01 * height),
                      Row(
                        children: [
                          Expanded(
                            child: ElevatedButton(
                              style: ElevatedButton.styleFrom(
                                padding: EdgeInsets.symmetric(vertical: 10),
                                backgroundColor: AppColors.transparentColor,
                                foregroundColor: AppColors.blueColor,
                                shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(9),
                                ),
                              ),
                              onPressed:
                                  doctorEntity.doctorId == null ||
                                      doctorEntity.doctorId!.trim().isEmpty
                                  ? null
                                  : () {
                                      Navigator.of(context).pushNamed(
                                        AppRoutes.doctorProfile,
                                        arguments: doctorEntity.doctorId,
                                      );
                                    },
                              child: Text(
                                AppLocalizations.of(context)!.show_profile,
                                style: Theme.of(context).textTheme.labelMedium
                                    ?.copyWith(fontWeight: FontWeight.w500),
                              ),
                            ),
                          ),
                          SizedBox(width: 0.03 * width),
                          Expanded(
                            child: ElevatedButton(
                              style: ElevatedButton.styleFrom(
                                backgroundColor: AppColors.blueColor,
                                foregroundColor: AppColors.pinputBgWhiteColor,
                                padding: EdgeInsets.symmetric(vertical: 10),
                                shape: RoundedRectangleBorder(
                                  borderRadius: BorderRadius.circular(9),
                                ),
                              ),
                              onPressed: () {},
                              child: Text(
                                AppLocalizations.of(context)!.quick_booking,
                                style: Theme.of(context).textTheme.labelSmall
                                    ?.copyWith(
                                      color: AppColors.pinputBgWhiteColor,
                                    ),
                              ),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
