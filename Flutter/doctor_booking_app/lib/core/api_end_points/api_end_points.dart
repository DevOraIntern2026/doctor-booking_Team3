abstract class ApiEndPoints {
  static const String baseUrl='https://vercel-hospital-management-system.vercel.app/api/';
  static const String signUp='auth/register';
  static const String login='auth/login';
  static const String forgotPassword='auth/forgot-password';
  static const String verifyEmail='auth/verify-email';
  static const String resetPassword='auth/reset-password';
  static const String googleLogin='auth/google-login';
  static const String availableDoctors='doctors';
  static const String getProfile='user/get-profile';
  static const String getSpecialities='doctors/allspecialities';
  static const String getUserAppointments='user/appointments';
  static const String logout='auth/logout';
  static const String editProfile='user/profile';
  static const String uploadAvatar='user/avatar';
}