import 'package:doctor_booking_app/core/localization/specialty_localization.dart';
import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/categories/data/model/categories_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';

class CategoriesGridView extends StatelessWidget{
  CategoriesGridView({super.key, required this.categories});
  final List<CategoryModel>? categories;
  final Color _doctorCountColor = Color(0xFF667085);


  static String getIcon(String icon) {
    switch (icon) {
      case 'Cardiology':
        return AppAssets.cardiology;
      case 'Dentistry':
        return AppAssets.dentistry;
      case 'ENT':
        return AppAssets.ent;
      case 'Dermatology':
        return AppAssets.dermatology;
      case 'Neurology':
        return AppAssets.neurology;
      case 'Endocrinology':
        return AppAssets.endocrinology;
      case 'Gastroenterology':
        return AppAssets.gastroenterology;
      case 'Pediatrics':
        return AppAssets.pediatrics;
      case 'Psychiatry':
        return AppAssets.psychiatry;
      case 'Rheumatology':
        return AppAssets.rheumatology;
      case 'Urology':
        return AppAssets.urology;
      case 'Obstetrics & Gynecology':
        return AppAssets.obstetricsAndGynecology;
      case 'Orthopedics':
        return AppAssets.orthopedics;
      case 'Ophthalmology':
        return AppAssets.ophthalmology;
      case 'Pulmonology':
        return AppAssets.pulmonology;
    }
    return '';
  }

  @override
  Widget build(BuildContext context) {
    return GridView.builder(
        itemCount: categories?.length ?? 0,
        gridDelegate:
          const SliverGridDelegateWithFixedCrossAxisCount(
            crossAxisSpacing: 12,
            mainAxisSpacing: 12,
            crossAxisCount: 2,
        ),
        itemBuilder: (context, index) {
          final category = categories?[index];
          final name = category?.name ?? '';

          return InkWell(
            onTap: () {
              if (name.isEmpty) return;
              // نروح لصفحة الأطباء مفلترة على التخصص اللي المستخدم داس عليه
              Navigator.of(context).pushNamed(
                AppRoutes.doctors,
                arguments: name,
              );
            },
            child: Container(
              padding: EdgeInsets.all(15),
              decoration: BoxDecoration(
                color: Colors.white,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Column(
                spacing: 5,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Image.asset(getIcon(name),),
                  Text(
                    AppLocalizations.of(context)?.specialtyName(name) ?? '',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: _doctorCountColor,
                    ),
                  ),
                  Text(
                    "${category?.doctorsCount ?? 0} أطباء",
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: _doctorCountColor,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
    );
  }
}
