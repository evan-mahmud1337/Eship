import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import 'locale_controller.dart';

/// Pill showing the *other* language's name; tapping switches to it.
class LanguageButton extends ConsumerWidget {
  const LanguageButton({super.key, this.onDark = false});
  final bool onDark;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    final fg = onDark ? Colors.white : const Color(0xFF374151);
    return OutlinedButton.icon(
      key: const Key('language-button'),
      onPressed: () => ref.read(localeControllerProvider.notifier).toggle(),
      icon: Icon(Icons.language, size: 18, color: onDark ? Colors.white70 : const Color(0xFF6B7280)),
      label: Text(t.switchLanguage, style: TextStyle(color: fg, fontWeight: FontWeight.w500)),
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(0, 40),
        padding: const EdgeInsets.symmetric(horizontal: 14),
        shape: const StadiumBorder(),
        side: BorderSide(color: onDark ? Colors.white38 : const Color(0xFFE5E7EB)),
        backgroundColor: onDark ? Colors.white.withValues(alpha: .08) : Colors.white,
      ),
    );
  }
}
