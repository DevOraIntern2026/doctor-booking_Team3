import 'package:doctor_booking_app/core/resources/app_assets.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/core/routes/app_routes.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

class AppointmentDetailsScreen extends StatelessWidget {
  final AppointmentEntity appointment;
  const AppointmentDetailsScreen({super.key, required this.appointment});

  @override
  Widget build(BuildContext context) {
    var width = MediaQuery.sizeOf(context).width;
    var height = MediaQuery.sizeOf(context).height;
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
    return Scaffold(
      appBar:AppBar(
        backgroundColor:AppColors.whiteColor,
        foregroundColor:AppColors.blackColor,
        centerTitle: true,
        title: Text(AppLocalizations.of(context)!.appointment_details,style:Theme.of(context).textTheme.bodyMedium,),
      ),
      body: SingleChildScrollView(
        padding:EdgeInsets.symmetric(horizontal:0.04*width),
        child: Column(
          children:[
            Container(
              width: double.infinity,
              padding:EdgeInsets.symmetric(horizontal:0.03*width,vertical: 0.02*height),
              decoration: BoxDecoration(
                color:AppColors.pinputBgWhiteColor,
                borderRadius: BorderRadius.circular(0.04*width),
                border: Border.all(color:AppColors.lightGreyColor),
              ),
              child: Column(
                crossAxisAlignment:CrossAxisAlignment.start,
                children:[
                  Row(
                    crossAxisAlignment:CrossAxisAlignment.start,
                    children:[
                      ClipRRect(
                        borderRadius: BorderRadius.circular(8),
                        child: appointment.doctor?.image != null && appointment.doctor!.image!.isNotEmpty
                            ? Image.network(
                                appointment.doctor!.image!,
                                width: 0.17 * width,
                                height: 0.17 * width,
                                fit: BoxFit.cover,
                                errorBuilder: (context, error, stackTrace) => Container(
                                  width: 0.17 * width,
                                  height: 0.17 * width,
                                  color: AppColors.activeBgNavBarColor,
                                  child: const Icon(Icons.person, color: AppColors.greyColor),
                                ),
                              )
                            : Container(
                                width: 0.17 * width,
                                height: 0.17 * width,
                                color: AppColors.activeBgNavBarColor,
                                child: const Icon(Icons.person, color: AppColors.greyColor),
                              ),
                      ),
                      SizedBox(width: 0.03*width,),
                      Expanded(
                        child: Column(
                          crossAxisAlignment:CrossAxisAlignment.start,
                          children:[
                            Text(appointment.doctor?.fullName ?? '',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.bold),maxLines:2),
                            SizedBox(height: 0.01*height,),
                            Text(appointment.doctor?.speciality ?? '',style:Theme.of(context).textTheme.labelMedium?.copyWith(fontSize:12,color:AppColors.blackColor,fontWeight: FontWeight.w400),maxLines:2),
                          ]
                        ),
                      )
                    ]
                  ),
                  SizedBox(height: 0.02*height,),
                  Row(
                    children:[
                      Expanded(child: Divider(color:AppColors.lightGreyColor,thickness: 1,)),
                    ]
                  ),
                  SizedBox(height: 0.03*height,),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children:[
                      Text(AppLocalizations.of(context)!.date,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                      Text('$dayName, $formattedDate',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:14)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    children:[
                      Expanded(child: Divider(color:AppColors.statusGreyBgColor,thickness: 1,)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children:[
                      Text(AppLocalizations.of(context)!.time,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                      Text(appointment.appointmentTime ?? '',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:14)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    children:[
                      Expanded(child: Divider(color:AppColors.statusGreyBgColor,thickness: 1,)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children:[
                      Text(AppLocalizations.of(context)!.clinic,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                      Expanded(
                        child: Text(
                          appointment.doctor?.clinicAddress ?? '',
                          textAlign: TextAlign.end,
                          style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:14),
                        ),
                      ),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    children:[
                      Expanded(child: Divider(color:AppColors.statusGreyBgColor,thickness: 1,)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children:[
                      Text(AppLocalizations.of(context)!.consultation_fee,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                      Text('${appointment.doctor?.consultationFee ?? ''} ${AppLocalizations.of(context)!.egp}',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:14)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    children:[
                      Expanded(child: Divider(color:AppColors.statusGreyBgColor,thickness: 1,)),
                    ]
                  ),
                  SizedBox(height: 0.01*height,),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children:[
                      Text(AppLocalizations.of(context)!.booking_number,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                      Text(appointment.bookingReference ?? '',style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:14)),
                    ]
                  ),
                  if(!isUpcoming)...[
                    SizedBox(height: 0.01*height,),
                    Text(AppLocalizations.of(context)!.doctore_note,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:AppColors.greyColor)),
                    SizedBox(height: 0.01*height,),
                    Text(appointment.notes ?? AppLocalizations.of(context)!.static_note,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:14)),
                  ]
                ]
              ),
            ),
            if(isUpcoming)...[
              SizedBox(height: 0.02*height,),
              Container(
                width: double.infinity,
                padding:EdgeInsets.symmetric(horizontal:0.04*width,vertical: 0.02*height),
                decoration: BoxDecoration(
                  color:AppColors.activeBgNavBarColor,
                  borderRadius: BorderRadius.circular(0.04*width),
                  border: Border.all(color:AppColors.activeBgNavBarColor),
                ),
                child:Row(
                  children: [
                    Icon(Icons.info_outline,color:AppColors.blueColor),
                    SizedBox(width: 0.03*width,),
                    Expanded(child: Text(AppLocalizations.of(context)!.payment_note_policy,style:Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:10))),
                  ],
                )
              ),
              SizedBox(height: 0.03*height,),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: () {
                    Navigator.pushNamedAndRemoveUntil(context, AppRoutes.home, (route) => false,);
                  }, 
                  child: Text(AppLocalizations.of(context)!.back_to_home)
                ),
              )
            ]else...[
              SizedBox(height: 0.03*height,),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppColors.pinputBgWhiteColor,
                    foregroundColor: AppColors.greyColor,
                    padding: EdgeInsets.symmetric(vertical: 0.02*height),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadiusGeometry.circular(0.03*width),
                      side: BorderSide(color: AppColors.lightGreyColor)
                    )
                  ),
                  onPressed: () {
                    
                  }, 
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      ImageIcon(AssetImage(AppAssets.calendarIcon),color: AppColors.greyColor,),
                      SizedBox(width: 0.02*width,),
                      Text(AppLocalizations.of(context)!.add_to_calendar,style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppColors.greyColor),)
                    ],
                  )
                ),
              )
            ],
            SizedBox(height: 0.01*height,),
            SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppColors.pinputBgWhiteColor,
                    foregroundColor: AppColors.greyColor,
                    padding: EdgeInsets.symmetric(vertical: 0.02*height),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadiusGeometry.circular(0.03*width),
                      side: BorderSide(color: AppColors.lightGreyColor)
                    )
                  ),
                  onPressed: () {
                    showModalBottomSheet(
                      context: context,
                      shape: const RoundedRectangleBorder(
                        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
                      ),
                      builder: (ctx) => Padding(
                        padding: const EdgeInsets.all(24),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.location_on, color: AppColors.blueColor, size: 24),
                                const SizedBox(width: 8),
                                Text(
                                  AppLocalizations.of(context)!.clinic,
                                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                                        fontWeight: FontWeight.bold,
                                      ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            Text(
                              [
                                appointment.doctor?.clinicName,
                                appointment.doctor?.clinicAddress,
                                appointment.doctor?.area,
                                appointment.doctor?.governorate,
                              ].whereType<String>().where((v) => v.trim().isNotEmpty).join('، '),
                              style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize: 14),
                            ),
                            const SizedBox(height: 20),
                            SizedBox(
                              width: double.infinity,
                              child: ElevatedButton(
                                onPressed: () => Navigator.pop(ctx),
                                child: Text(AppLocalizations.of(context)!.ok),
                              ),
                            ),
                          ],
                        ),
                      ),
                    );
                  }, 
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(Icons.location_on_outlined,color: AppColors.greyColor,),
                      SizedBox(width: 0.02*width,),
                      Text(AppLocalizations.of(context)!.show_clinic_location,style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppColors.greyColor),)
                    ],
                  )
                ),
              ),
              if(isUpcoming)...[
                SizedBox(height: 0.01*height,),
                SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppColors.pinputBgWhiteColor,
                    foregroundColor: AppColors.redColor,
                    padding: EdgeInsets.symmetric(vertical: 0.01*height),
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadiusGeometry.circular(0.03*width),
                      side: BorderSide(color: AppColors.pinputBgErrColor)
                    )
                  ),
                  onPressed: () {
                    showDialog(
                      context: context,
                      builder: (ctx) => AlertDialog(
                        title: Text(AppLocalizations.of(context)!.cancel_appointment),
                        content: Text(AppLocalizations.of(context)!.cancellation_hint),
                        actions: [
                          TextButton(
                            onPressed: () => Navigator.pop(ctx),
                            child: Text(AppLocalizations.of(context)!.cancel),
                          ),
                          TextButton(
                            onPressed: () {
                              Navigator.pop(ctx);
                              ScaffoldMessenger.of(context).showSnackBar(
                                SnackBar(
                                  content: Text(AppLocalizations.of(context)!.cancel_appointment),
                                  backgroundColor: AppColors.blueColor,
                                ),
                              );
                            },
                            child: Text(
                              AppLocalizations.of(context)!.ok,
                              style: const TextStyle(color: AppColors.redColor),
                            ),
                          ),
                        ],
                      ),
                    );
                  }, 
                  child: Text(AppLocalizations.of(context)!.cancel_appointment,style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: AppColors.redColor),)
                ),
              ),
              SizedBox(height: 0.02*height,),
              Text(AppLocalizations.of(context)!.cancellation_hint,style: Theme.of(context).textTheme.labelSmall?.copyWith(fontWeight: FontWeight.w400,color: AppColors.greyColor,),textAlign: TextAlign.center,),
              SizedBox(height: 0.02*height,),
              ]
          ]
        ),
      ),
    );
  }
}
