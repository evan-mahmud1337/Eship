import 'package:material_ui/material_ui.dart';

/// Brand palette, shared with the office web panel (backend/apps/webadmin/static/webadmin/app.css).
abstract final class Brand {
  static const teal = Color(0xFF0F766E);
  static const tealDark = Color(0xFF115E59);
  static const tealLight = Color(0xFF14B8A6);
  static const teal50 = Color(0xFFE7F5F2);
  static const bg = Color(0xFFF4F5F7);
  static const line = Color(0xFFE5E7EB);
  static const ink = Color(0xFF111827);
  static const mute = Color(0xFF6B7280);

  static const headerGradient = LinearGradient(
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
    colors: [tealLight, teal, Color(0xFF134E4A)],
    stops: [0, .55, 1],
  );
}

/// Soft icon "chips" used on tiles, like the web dashboard.
enum Tint {
  teal(Color(0xFFCCFBF1), Color(0xFF0F766E)),
  violet(Color(0xFFEDE9FE), Color(0xFF6D28D9)),
  amber(Color(0xFFFEF3C7), Color(0xFFB45309)),
  rose(Color(0xFFFFE4E6), Color(0xFFBE123C));

  const Tint(this.bg, this.fg);
  final Color bg;
  final Color fg;
}

ThemeData buildTheme() {
  final scheme = ColorScheme.fromSeed(seedColor: Brand.teal, primary: Brand.teal, surface: Colors.white);
  final radius = BorderRadius.circular(12);
  OutlineInputBorder border(Color c, [double w = 1]) =>
      OutlineInputBorder(borderRadius: radius, borderSide: BorderSide(color: c, width: w));
  final base = ThemeData(colorScheme: scheme, fontFamily: 'HindSiliguri', scaffoldBackgroundColor: Brand.bg);

  return base.copyWith(
    textTheme: base.textTheme.apply(bodyColor: Brand.ink, displayColor: Brand.ink),
    appBarTheme: const AppBarTheme(backgroundColor: Colors.transparent, elevation: 0, scrolledUnderElevation: 0),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16), side: const BorderSide(color: Brand.line)),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      prefixIconColor: const Color(0xFF9CA3AF),
      border: border(const Color(0xFFD1D5DB)),
      enabledBorder: border(const Color(0xFFD1D5DB)),
      focusedBorder: border(Brand.teal, 2),
      errorBorder: border(scheme.error),
      focusedErrorBorder: border(scheme.error, 2),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size.fromHeight(54),
        shape: RoundedRectangleBorder(borderRadius: radius),
        textStyle: const TextStyle(fontFamily: 'HindSiliguri', fontSize: 17, fontWeight: FontWeight.w600),
      ),
    ),
    dialogTheme: DialogThemeData(shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20))),
  );
}
