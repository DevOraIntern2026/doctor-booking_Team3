class DoctorScheduleEntity {
  final String doctorId;
  final int slotDurationMinutes;
  final List<DoctorScheduleDayEntity> days;

  const DoctorScheduleEntity({
    required this.doctorId,
    required this.slotDurationMinutes,
    required this.days,
  });
}

class DoctorScheduleDayEntity {
  final String date;
  final List<String> slots;

  const DoctorScheduleDayEntity({
    required this.date,
    required this.slots,
  });
}