import 'package:flutter/material.dart';

class SpecialityIconMapper {
  /// Returns a record containing the IconData and Color
  static ({IconData icon, Color color}) getIconAndColor(String? backendIconString) {
    // Normalize the string to lowercase and remove spaces for safety
    final key = backendIconString?.toLowerCase().trim() ?? '';

    switch (key) {
      case 'heart-pulse':
      case 'cardiovascular':
      case 'cardiology':
        return (icon: Icons.favorite_rounded, color: Colors.red);
      
      case 'brain':
      case 'neurology':
      case 'psychology':
        return (icon: Icons.psychology_rounded, color: Colors.purple);
      
      case 'scan':
      case 'radiology':
        return (icon: Icons.document_scanner_rounded, color: Colors.blue);
      
      case 'activity':
      case 'orthopedics':
      case 'bones':
        return (icon: Icons.monitor_heart_rounded, color: Colors.green);
      
      case 'stethoscope':
      case 'general':
      case 'checkup':
        return (icon: Icons.medical_services_rounded, color: Colors.teal);
      
      case 'eye':
      case 'ophthalmology':
        return (icon: Icons.remove_red_eye_rounded, color: Colors.indigo);
      
      case 'tooth':
      case 'dentistry':
        return (icon: Icons.mood_rounded, color: Colors.lightBlue); // Closest to a tooth

      case 'baby':
      case 'pediatrics':
        return (icon: Icons.child_care_rounded, color: Colors.orange);

      default:
        // Fallback if the backend adds a new string we don't know yet
        return (icon: Icons.local_hospital_rounded, color: Colors.blueGrey);
    }
  }
}