import 'package:doctor_booking_app/features/doctors_tab/data/models/doctor_model.dart';

sealed class DoctorsStates {
  const DoctorsStates();
}

class DoctorsInitialState extends DoctorsStates {
  const DoctorsInitialState();
}

class DoctorsLoadingState extends DoctorsStates {
  const DoctorsLoadingState();
}

class DoctorsSuccessState extends DoctorsStates {
  const DoctorsSuccessState({required this.doctors});

  final List<DoctorModel> doctors;

  bool get isEmpty => doctors.isEmpty;
}

class DoctorsErrorState extends DoctorsStates {
  const DoctorsErrorState({required this.message});

  final String message;
}
