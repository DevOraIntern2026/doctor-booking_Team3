import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/views/screens/appointment_details_screen.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

class AppointmentCard extends StatelessWidget {
  final AppointmentEntity appointment;
  const AppointmentCard({super.key, required this.appointment});

  @override
  Widget build(BuildContext context) {
    var width=MediaQuery.sizeOf(context).width;
    var height=MediaQuery.sizeOf(context).height;
    final isUpcoming = appointment.status?.toLowerCase() == 'upcoming';
    DateTime? parsedDate;
try {
  parsedDate = DateTime.parse(appointment.appointmentDate.toString());
} catch (_) {}

String formattedDate = "";
String dayName = "";

if (parsedDate != null) {
  formattedDate = DateFormat('dd MMM yyyy').format(parsedDate);
  dayName = DateFormat('EEEE').format(parsedDate); 
} else {
  formattedDate = appointment.appointmentDate.toString(); 
}
    return Container(
      width: double.infinity,
      padding: EdgeInsets.only(left: 0.03*width, right: 0.03*width, top: 0.02*height, bottom: 0.02*height),
      decoration: BoxDecoration(
        color:AppColors.pinputBgWhiteColor,
        borderRadius: BorderRadius.circular(0.04*width),
        border: Border.all(color:AppColors.lightGreyColor),
      ),
      child: Column(
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Image.network(appointment.doctor?.image ?? '',width: 0.24*width,height: 0.24*width,),
              SizedBox(width: 0.001*width,),
              Expanded(
                child: Column(
                  crossAxisAlignment:CrossAxisAlignment.start,
                  children:[
                    Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Expanded(child: Text(appointment.doctor?.fullName ?? '',style:Theme.of(context).textTheme.labelMedium?.copyWith(fontSize:16,color:AppColors.googleButBlackColor),maxLines:2)),
                        SizedBox(width: 0.04*width,),
                        Container(
                          padding:EdgeInsets.symmetric(horizontal:0.03*width,vertical: 0.01*height),
                          decoration:BoxDecoration(
                            color:isUpcoming?AppColors.lightShadyBgGreenColor:AppColors.statusGreyBgColor,
                            borderRadius: BorderRadius.circular(0.04*width),
                          ),
                          child: Text(isUpcoming?AppLocalizations.of(context)!.certained:AppLocalizations.of(context)!.completed,style:Theme.of(context).textTheme.labelSmall?.copyWith(color:isUpcoming?AppColors.successColor:AppColors.statusTextGreyColor,fontSize:12)),
                        )
                      ],
                    ),
                    SizedBox(height: 0.01*height,),
                    Text(appointment.doctor?.speciality ?? '',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12)),
                    SizedBox(height: 0.02*height,),
                    Row(
                      children:[
                        ImageIcon(AssetImage(AppAssets.calendarIcon),color:AppColors.greyColor),
                        SizedBox(width: 0.01*width,),
                        Text('$dayName, $formattedDate',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                      ]
                    ),
                    SizedBox(height: 0.01*height,),
                    Row(
                      children:[
                        Icon(Icons.access_time,color:AppColors.greyColor),
                        SizedBox(width: 0.01*width,),
                        Text(appointment.appointmentTime ?? '',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                        SizedBox(width: 0.04*width,),
                        Icon(Icons.location_on_outlined,color:AppColors.greyColor),
                        SizedBox(width: 0.01*width,),
                        Text(appointment.doctor?.governorate ?? '',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor))
                      ]
                    )
                  ]
                ),
              )
            ],
          ),
          SizedBox(height: 0.03*height,),
          SizedBox(
            width:double.infinity,
            child: ElevatedButton(
              style: ElevatedButton.styleFrom(
                backgroundColor:AppColors.pinputBgWhiteColor,
                foregroundColor: isUpcoming?AppColors.blueColor:AppColors.greyColor,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(0.03*width),
                  side: BorderSide(color:isUpcoming?AppColors.blueColor:AppColors.greyColor)
                ),
                padding: EdgeInsets.symmetric(vertical: 0.02*height),
              ),
              onPressed: () {
                Navigator.push(context, MaterialPageRoute(builder: (context) => AppointmentDetailsScreen(appointment: appointment)));
              },
              child: Text(AppLocalizations.of(context)!.show_details,style:Theme.of(context).textTheme.bodyMedium?.copyWith(color:isUpcoming?AppColors.blueColor:AppColors.greyColor)),
            ),
          )
        ],
      ),
    );
  }
  
}