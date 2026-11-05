import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/view_model/appointments_tab_events.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/view_model/appointments_tab_states.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/view_model/appointments_view_model.dart';
import 'package:doctor_booking_app/features/appointments_tab/presentation/views/widgets/appointment_card.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_events.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_states.dart';
import 'package:doctor_booking_app/features/home/presentation/view_model/home_view_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class AppointmentsTab extends StatefulWidget {
  const AppointmentsTab({super.key});

  @override
  State<AppointmentsTab> createState() => _AppointmentsTabState();
}

class _AppointmentsTabState extends State<AppointmentsTab> {
  AppointmentsViewModel viewModel=getIt<AppointmentsViewModel>();
  @override
  Widget build(BuildContext context) {
    var width=MediaQuery.sizeOf(context).width;
    var height=MediaQuery.sizeOf(context).height;
    return BlocProvider<AppointmentsViewModel>(
      create: (context) => viewModel..doIntent(GetFutureAppointmentsEvent()),
      child: SingleChildScrollView(
        padding:EdgeInsets.symmetric(horizontal:0.04*width,vertical: 0.04*height),
        child: Column(
          children: [
            Text(AppLocalizations.of(context)!.my_appointments,style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.bold),),
            SizedBox(height: 0.05*height,),
            BlocBuilder<AppointmentsViewModel, AppointmentsTabStates>(
              builder: (context, state) {
                final isUpcomingTab = state.selectedTab == AppointmentTab.upcoming;
                return Container(
                  margin:EdgeInsets.symmetric(horizontal:0.003*width),
                  padding: EdgeInsets.symmetric(horizontal:0.02*width,vertical: 0.01*height),
                  decoration:BoxDecoration(
                    color:AppColors.pinputBgWhiteColor,
                    borderRadius: BorderRadius.circular(0.026*width),
                    border: Border.all(color:AppColors.lightGreyColor),
                  ),
                  child:Row(
                    children: [
                      Expanded(
                        child: GestureDetector(
                          onTap:() {
                            viewModel.doIntent(ChangeAppointmentsTabEvent(AppointmentTab.upcoming));
                          },
                          child:Container(
                            decoration: BoxDecoration(
                              color: isUpcomingTab ? AppColors.blueColor : AppColors.transparentColor,
                              borderRadius: BorderRadius.circular(0.01*width),
                            ),
                            alignment: Alignment.center,
                            child: Text(AppLocalizations.of(context)!.up_coming,style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:isUpcomingTab?AppColors.pinputBgWhiteColor:AppColors.tabGreyColor),),
                          )
                        )
                      ),
                      Expanded(
                        child: GestureDetector(
                          onTap:() {
                            viewModel.doIntent(ChangeAppointmentsTabEvent(AppointmentTab.past));
                          },
                          child:Container(
                            decoration: BoxDecoration(
                              color: !isUpcomingTab ? AppColors.blueColor : AppColors.transparentColor,
                              borderRadius: BorderRadius.circular(0.01*width),
                            ),
                            alignment: Alignment.center,
                            child: Text(AppLocalizations.of(context)!.past,style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontSize:12,color:!isUpcomingTab?AppColors.pinputBgWhiteColor:AppColors.tabGreyColor),),
                          )
                        )
                      ),
                    ],
                  )
                );
              },
            ),
            SizedBox(height: 0.05*height,),
            BlocBuilder<AppointmentsViewModel, AppointmentsTabStates>(
              builder: (context, state) {
                final isUpcomingTab = state.selectedTab == AppointmentTab.upcoming;
                final currentState = isUpcomingTab ? state.futureAppointmentsState : state.pastAppointmentsState;
                if(currentState?.isLoading==true){
                  return Center(child: CircularProgressIndicator(color: AppColors.primaryColor,));
                }else if(currentState?.isLoading==false && currentState?.errorMessage!=null){
                  return Center(child: Text(currentState!.errorMessage!,style: Theme.of(context).textTheme.bodyMedium,));
                }else if(currentState?.isLoading==false && currentState?.data!=null && currentState!.data!.isEmpty){
                  return Center(child: Padding(
                    padding: EdgeInsets.symmetric(horizontal: 0.04*width),
                    child: Column(
                      children:[
                        Text(isUpcomingTab?AppLocalizations.of(context)!.no_upcoming_appointments:AppLocalizations.of(context)!.no_past_appointments,style: Theme.of(context).textTheme.bodyMedium?.copyWith(fontWeight: FontWeight.bold,fontSize: 16),),
                        SizedBox(height: 0.02*height,),
                        Text(isUpcomingTab?AppLocalizations.of(context)!.no_upcoming_desc:AppLocalizations.of(context)!.no_past_desc,style: Theme.of(context).textTheme.bodyMedium?.copyWith(color:AppColors.darkGreyColor,fontSize:12),textAlign: TextAlign.center,maxLines:3),
                        SizedBox(height: 0.06*height,),
                        SizedBox(
                          width:double.infinity,
                          child: ElevatedButton(
                            onPressed: () {
                              context.read<HomeViewModel>().doIntent(ChangeTabEvent(AppTab.doctors));
                            },
                            child: Text(isUpcomingTab?AppLocalizations.of(context)!.book_an_appontment:AppLocalizations.of(context)!.book_your_first_appointment,),
                          ),
                        )
                      ]
                    ),
                  ));
                }else{
                  return ListView.separated(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    itemBuilder: (context, index) {
                      final appointment = currentState.data![index];
                      return AppointmentCard(appointment: appointment);
                    }, 
                    separatorBuilder: (context, index) {
                      return SizedBox(height: 0.02*height,);
                    }, 
                    itemCount: currentState!.data!.length
                  );
                }
              },
            )
          ],
        ),
      ),
    );
  }
}