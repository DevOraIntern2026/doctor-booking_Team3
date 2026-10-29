import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/ui_utils/speciality_icon_mapper.dart';
import 'package:doctor_booking_app/features/home_tab/domain/entities/speciality_entity.dart';
import 'package:flutter/material.dart';

class SpecialityCard extends StatelessWidget {
  final SpecialityEntity specialityEntity;
  const SpecialityCard({super.key,required this.specialityEntity});

  @override
  Widget build(BuildContext context) {
    var width=MediaQuery.sizeOf(context).width;
    var height=MediaQuery.sizeOf(context).height;
    final mappedData = SpecialityIconMapper.getIconAndColor(specialityEntity.icon);
    return Container(
      padding: EdgeInsets.symmetric(horizontal: 0.04*width,vertical: 0.01*height),
      decoration: BoxDecoration(
        color: AppColors.pinputBgWhiteColor,
        borderRadius: BorderRadius.circular(0.04*width),
        border: Border.all(color: AppColors.lightGreyColor)
      ),
      child: Column(
        children: [
          Icon(mappedData.icon,color: mappedData.color,size: 32,),
          Text(specialityEntity.name!,style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize: 12),)
        ],
      ),
    );
  }
}