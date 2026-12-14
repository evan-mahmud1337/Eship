/// Build-time configuration. Override with
/// `flutter run --dart-define=API_BASE_URL=https://api.example.com`.
class AppConfig {
  /// Default reaches a Django dev server on the host from the Android emulator.
  static const apiBaseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'http://10.0.2.2:8000');
}
