import 'package:doctor_booking_app/features/doctor_profile/data/models/book_appointment_request_dto.dart';
import 'package:doctor_booking_app/features/doctor_profile/presentation/view_model/booking_confirmation_states.dart';
import 'package:doctor_booking_app/features/medical_insurance/domain/entities/insurance_entity.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('BookingConfirmationStates fee calculations', () {
    test('calculates correct discount and final fee with active insurance', () {
      const insurance = InsuranceEntity(
        id: 'ins_1',
        company: 'Misr Insurance',
        cardNumber: '1234567890123456',
        cardLast4: '3456',
        coveragePercentage: 80,
        status: 'active',
      );

      const state = BookingConfirmationStates(
        insurance: insurance,
        useInsurance: true,
      );

      expect(state.hasActiveInsurance, isTrue);
      expect(state.calculateDiscount(300), 240);
      expect(state.calculateFinalFee(300), 60);
    });

    test('calculates zero discount when user chooses full payment without insurance', () {
      const insurance = InsuranceEntity(
        id: 'ins_1',
        company: 'Misr Insurance',
        cardNumber: '1234567890123456',
        cardLast4: '3456',
        coveragePercentage: 80,
        status: 'active',
      );

      const state = BookingConfirmationStates(
        insurance: insurance,
        useInsurance: false,
      );

      expect(state.calculateDiscount(300), 0);
      expect(state.calculateFinalFee(300), 300);
    });

    test('calculates zero discount when insurance is expired', () {
      const insurance = InsuranceEntity(
        id: 'ins_1',
        company: 'Misr Insurance',
        cardNumber: '1234567890123456',
        cardLast4: '3456',
        coveragePercentage: 80,
        status: 'active',
        isExpired: true,
      );

      const state = BookingConfirmationStates(
        insurance: insurance,
        useInsurance: true,
      );

      expect(state.hasActiveInsurance, isFalse);
      expect(state.calculateDiscount(300), 0);
      expect(state.calculateFinalFee(300), 300);
    });
  });

  group('BookAppointmentRequestDto JSON serialization', () {
    test('serializes fields matching the backend schema', () {
      const dto = BookAppointmentRequestDto(
        doctorId: '6712345678901234567890ab',
        appointmentDate: '2026-10-15',
        appointmentTime: '17:30',
        notes: 'Checkup',
        useInsurance: true,
      );

      final json = dto.toJson();
      expect(json['doctor_id'], '6712345678901234567890ab');
      expect(json['appointment_date'], '2026-10-15');
      expect(json['appointment_time'], '17:30');
      expect(json['notes'], 'Checkup');
      expect(json['use_insurance'], isTrue);
    });
  });
}
