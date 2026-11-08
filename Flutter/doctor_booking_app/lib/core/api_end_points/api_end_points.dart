abstract class ApiEndPoints {
  static const String baseUrl='https://vercel-hospital-management-system.vercel.app/api/';
  static const String signUp='auth/register';
  static const String login='auth/login';
  static const String forgotPassword='auth/forgot-password';
  static const String verifyEmail='auth/verify-email';
  static const String resetPassword='auth/reset-password';
  static const String googleLogin='auth/google-login';
  // كل التخصصات
  static const String specialities='doctors/allspecialities';
  // اسم قديم لنفس الـ endpoint (مستخدم في CategoriesCubit)
  static const String categories=specialities;
  // البحث بالاسم أو التخصص أو الإيميل
  static const String searchDoctors='doctors/mainsearch';
  // ليستة كل الأطباء
  static const String doctors='doctors';
  // المساعد الذكي: POST بالرسالة بيرجع job_id، وGET على ai/chat/{job_id} لحد ما يخلص
  static const String aiChat='ai/chat';
  static String aiChatJob(String jobId)=>'$aiChat/$jobId';
  static const String availableDoctors='doctors';
  static const String getProfile='user/get-profile';
  static const String getSpecialities='doctors/allspecialities';
  static const String doctorProfile = 'doctors/{id}';
  static const String doctorSchedule = 'doctors/{id}/schedule';
  static const String getUserAppointments='user/appointments';
  static const String bookAppointment = 'appointments/book';
  static const String cancelAppointment = 'appointments/{id}/cancel';
  static const String logout='auth/logout';
  static const String editProfile='user/profile';
  static const String uploadAvatar='user/avatar';
  // التأمين الطبي: POST للإضافة (وبعدين GET / PUT / DELETE على نفس الـ path)
  static const String insurance='insurance';
}
