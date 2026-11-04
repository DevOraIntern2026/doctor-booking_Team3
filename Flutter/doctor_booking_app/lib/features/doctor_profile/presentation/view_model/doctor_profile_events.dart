sealed class DoctorProfileEvents {}

class GetDoctorProfileEvent extends DoctorProfileEvents {
  final String doctorId;

  GetDoctorProfileEvent(this.doctorId);
}