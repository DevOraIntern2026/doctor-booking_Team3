import 'package:doctor_booking_app/config/di/di.dart';
import 'package:doctor_booking_app/core/resources/app_colors.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/appointment_entity.dart';
import 'package:doctor_booking_app/features/appointments_tab/domain/entities/doctor_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/domain/entities/doctor_profile_entity.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/booking_confirmation_events.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/booking_confirmation_states.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/booking_confirmation_view_model.dart';
import 'package:doctor_booking_app/l10n/app_localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../widgets/booking_doctor_card.dart';
import '../widgets/booking_step_indicator.dart';
import 'booking_success_screen.dart';

class BookingConfirmation extends StatelessWidget {
  final DoctorProfileEntity doctor;
  final String date;
  final String time;
  final String? notes;

  const BookingConfirmation({
    super.key,
    required this.doctor,
    required this.date,
    required this.time,
    this.notes,
  });

  @override
  Widget build(BuildContext context) {
    return BlocProvider<BookingConfirmationViewModel>(
      create: (_) => getIt<BookingConfirmationViewModel>()
        ..doIntent(LoadBookingInsuranceEvent()),
      child: _BookingConfirmationContent(
        doctor: doctor,
        date: date,
        time: time,
        notes: notes,
      ),
    );
  }
}

class _BookingConfirmationContent extends StatelessWidget {
  final DoctorProfileEntity doctor;
  final String date;
  final String time;
  final String? notes;

  const _BookingConfirmationContent({
    required this.doctor,
    required this.date,
    required this.time,
    this.notes,
  });

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return BlocConsumer<BookingConfirmationViewModel, BookingConfirmationStates>(
      listener: (context, state) {
        if (state.bookingStatus == BookingStatus.success) {
          final booked = state.bookedAppointment;
          final appointment = AppointmentEntity(
            id: booked?.id ?? DateTime.now().millisecondsSinceEpoch.toString(),
            bookingReference: booked?.bookingReference ??
                'MI3-${DateTime.now().millisecondsSinceEpoch.toString().substring(5)}',
            appointmentDate: booked?.appointmentDate ?? DateTime.tryParse(date),
            appointmentTime: booked?.appointmentTime ?? time,
            status: booked?.status ?? 'upcoming',
            notes: booked?.notes ?? notes,
            doctor: booked?.doctor ??
                DoctorEntity(
                  id: doctor.id,
                  fullName: doctor.name,
                  speciality: doctor.speciality,
                  image: doctor.image,
                  clinicAddress: [
                    doctor.clinicName,
                    doctor.clinicAddress,
                    doctor.area,
                    doctor.governorate,
                  ]
                      .whereType<String>()
                      .where((v) => v.trim().isNotEmpty)
                      .join('، '),
                  consultationFee:
                      state.calculateFinalFee(doctor.consultationFee).toInt(),
                ),
          );

          Navigator.of(context).pushReplacement(
            MaterialPageRoute(
              builder: (_) => BookingSuccessScreen(
                doctor: doctor,
                date: date,
                time: time,
                appointment: appointment,
              ),
            ),
          );
        } else if (state.bookingStatus == BookingStatus.failure) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(
              content: Text(state.errorMessage ?? l10n.booking_failed),
              backgroundColor: AppColors.redColor,
            ),
          );
        }
      },
      builder: (context, state) {
        final originalFee = doctor.consultationFee;
        final discount = state.calculateDiscount(originalFee);
        final finalFee = state.calculateFinalFee(originalFee);

        return Scaffold(
          appBar: AppBar(
            title: Text(l10n.booking_review_title),
          ),
          body: SingleChildScrollView(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const BookingStepIndicator(currentStep: 2),
                const SizedBox(height: 12),
                BookingDoctorCard(
                  doctor: doctor,
                  date: date,
                  time: time,
                ),
                const SizedBox(height: 20),
                Text(
                  l10n.payment_method,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                        fontSize: 16,
                      ),
                ),
                const SizedBox(height: 12),
                _buildPaymentOption(
                  context: context,
                  isSelected: state.useInsurance,
                  onTap: () {
                    context.read<BookingConfirmationViewModel>().doIntent(
                          ChangePaymentMethodEvent(useInsurance: true),
                        );
                  },
                  title: l10n.medical_insurance,
                  badge: state.hasActiveInsurance
                      ? Container(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 8,
                            vertical: 2,
                          ),
                          decoration: BoxDecoration(
                            color: const Color(0xFFDCFCE7),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Container(
                                width: 6,
                                height: 6,
                                decoration: const BoxDecoration(
                                  color: Color(0xFF16A34A),
                                  shape: BoxShape.circle,
                                ),
                              ),
                              const SizedBox(width: 4),
                              Text(
                                l10n.insurance_active_status,
                                style: const TextStyle(
                                  color: Color(0xFF16A34A),
                                  fontSize: 11,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          ),
                        )
                      : null,
                  subtitle: state.hasActiveInsurance
                      ? '${state.insurance!.company} — ${l10n.insurance_coverage_label} ${state.insurance!.coveragePercentage ?? 0}% ${l10n.egp.isNotEmpty ? 'من قيمة الكشف' : ''}'
                      : l10n.no_active_insurance,
                ),
                const SizedBox(height: 12),
                _buildPaymentOption(
                  context: context,
                  isSelected: !state.useInsurance,
                  onTap: () {
                    context.read<BookingConfirmationViewModel>().doIntent(
                          ChangePaymentMethodEvent(useInsurance: false),
                        );
                  },
                  title: l10n.full_payment,
                  subtitle: l10n.without_insurance,
                ),
                const SizedBox(height: 20),
                Container(
                  padding: const EdgeInsets.all(16),
                  decoration: BoxDecoration(
                    color: AppColors.pinputBgWhiteColor,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppColors.lightGreyColor),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.payment_method,
                        style: Theme.of(context).textTheme.titleSmall?.copyWith(
                              fontWeight: FontWeight.bold,
                              fontSize: 15,
                            ),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            l10n.consultation_fee_label,
                            style: TextStyle(
                              color: AppColors.greyColor,
                              fontSize: 14,
                            ),
                          ),
                          Text(
                            '$originalFee ${l10n.egp}',
                            style: const TextStyle(
                              fontSize: 14,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                      if (state.useInsurance && state.hasActiveInsurance) ...[
                        const SizedBox(height: 8),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              '${l10n.insurance_coverage_label} (${state.insurance?.coveragePercentage ?? 0}%)',
                              style: const TextStyle(
                                color: Color(0xFF16A34A),
                                fontSize: 14,
                              ),
                            ),
                            Text(
                              '-$discount ${l10n.egp}',
                              style: const TextStyle(
                                color: Color(0xFF16A34A),
                                fontSize: 14,
                                fontWeight: FontWeight.bold,
                              ),
                            ),
                          ],
                        ),
                      ],
                      const SizedBox(height: 12),
                      const Divider(color: AppColors.dividerColor, height: 1),
                      const SizedBox(height: 12),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            l10n.amount_to_pay,
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 15,
                            ),
                          ),
                          Text(
                            '$finalFee ${l10n.egp}',
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              fontSize: 16,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 28),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: state.bookingStatus == BookingStatus.loading
                        ? null
                        : () {
                            context
                                .read<BookingConfirmationViewModel>()
                                .doIntent(
                                  ConfirmBookingEvent(
                                    doctor: doctor,
                                    date: date,
                                    time: time,
                                    notes: notes,
                                  ),
                                );
                          },
                    child: state.bookingStatus == BookingStatus.loading
                        ? const SizedBox(
                            width: 22,
                            height: 22,
                            child: CircularProgressIndicator(
                              strokeWidth: 2.5,
                              color: Colors.white,
                            ),
                          )
                        : Text(l10n.booking_confirm_button),
                  ),
                ),
                const SizedBox(height: 10),
                Center(
                  child: TextButton(
                    onPressed: () => Navigator.of(context).pop(),
                    child: Text(
                      l10n.modify_appointment,
                      style: const TextStyle(
                        color: AppColors.greyColor,
                        fontWeight: FontWeight.w600,
                        fontSize: 14,
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildPaymentOption({
    required BuildContext context,
    required bool isSelected,
    required VoidCallback onTap,
    required String title,
    Widget? badge,
    required String subtitle,
  }) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
        decoration: BoxDecoration(
          color: isSelected
              ? AppColors.activeBgNavBarColor.withValues(alpha: 0.4)
              : AppColors.pinputBgWhiteColor,
          borderRadius: BorderRadius.circular(16),
          border: Border.all(
            color: isSelected ? AppColors.blueColor : AppColors.lightGreyColor,
            width: isSelected ? 1.5 : 1,
          ),
        ),
        child: Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Text(
                        title,
                        style: const TextStyle(
                          fontSize: 15,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      if (badge != null) ...[
                        const SizedBox(width: 8),
                        badge,
                      ],
                    ],
                  ),
                  const SizedBox(height: 4),
                  Text(
                    subtitle,
                    style: TextStyle(
                      fontSize: 12,
                      color: AppColors.greyColor,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 12),
            Container(
              width: 22,
              height: 22,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(
                  color: isSelected
                      ? AppColors.blueColor
                      : AppColors.lightGreyColor,
                  width: 2,
                ),
              ),
              child: isSelected
                  ? Center(
                      child: Container(
                        width: 12,
                        height: 12,
                        decoration: const BoxDecoration(
                          shape: BoxShape.circle,
                          color: AppColors.blueColor,
                        ),
                      ),
                    )
                  : null,
            ),
          ],
        ),
      ),
    );
  }
}
