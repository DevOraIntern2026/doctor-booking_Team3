sealed class DoctorScheduleEvents {}

class GetDoctorScheduleEvent extends DoctorScheduleEvents {
  final String doctorId;

  GetDoctorScheduleEvent(this.doctorId);
}