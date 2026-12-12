import 'package:flutter/foundation.dart';

/// Single source of truth for environment config.
/// Never hardcode a URL anywhere else in the app — read it from here.
///
/// The app never talks to the database directly. It calls the Django REST
/// API, and Django is the only service that connects to the PostgreSQL
/// (Supabase) database.
///
/// Point the app at your backend at run time:
///   flutter run --dart-define=API_BASE_URL=https://your-backend.example.com/api
/// For a physical phone use your PC's LAN IP or a deployed HTTPS URL
/// (127.0.0.1 on a phone is the phone itself, not your computer).
class AppConfig {
  AppConfig._();

  static const String _override = String.fromEnvironment('API_BASE_URL');

  static String get apiBaseUrl {
    if (_override.isNotEmpty) return _override;
    // The Android emulator reaches the host machine at 10.0.2.2.
    if (!kIsWeb && defaultTargetPlatform == TargetPlatform.android) {
      return 'http://10.0.2.2:8000/api';
    }
    // Web, desktop, iOS simulator.
    return 'http://127.0.0.1:8000/api';
  }

  static const Duration connectTimeout = Duration(seconds: 15);
  static const Duration receiveTimeout = Duration(seconds: 20);
}
