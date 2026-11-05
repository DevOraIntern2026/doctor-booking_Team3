import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_profile_events.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_profile_states.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/doctor_profile_view_model.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/views/widgets/doctor_profile_content.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

class DoctorProfileScreen extends StatelessWidget {
  final String doctorId;

  const DoctorProfileScreen({
    super.key,
    required this.doctorId,
  });

  @override
  Widget build(BuildContext context) {
    return BlocProvider<DoctorProfileViewModel>(
      create: (_) => getIt<DoctorProfileViewModel>()
        ..doIntent(GetDoctorProfileEvent(doctorId)),
      child: Scaffold(
        appBar: AppBar(
          title: Text(AppLocalizations.of(context)!.show_profile),
        ),
        body: BlocBuilder<DoctorProfileViewModel, DoctorProfileStates>(
          builder: (context, state) {
            final profileState = state.profileState;
            final doctor = profileState.data;
            final error = profileState.errorMessage;

            if (profileState.isLoading == true) {
              return const Center(
                child: CircularProgressIndicator(),
              );
            }

            if (error != null) {
              return Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        error,
                        textAlign: TextAlign.center,
                      ),
                      const SizedBox(height: 16),
                      ElevatedButton(
                        onPressed: () {
                          context.read<DoctorProfileViewModel>().doIntent(
                            GetDoctorProfileEvent(doctorId),
                          );
                        },
                        child: Text(
                          AppLocalizations.of(context)!.doctor_profile_retry,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            }

            if (doctor == null) {
              return const SizedBox.shrink();
            }

            return DoctorProfileContent(doctor: doctor);
          },
        ),
      ),
    );
  }
}