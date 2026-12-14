import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import 'locale_controller.dart';

/// Shows the *other* language's name; tapping switches to it.
class LanguageButton extends ConsumerWidget {
  const LanguageButton({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final t = AppLocalizations.of(context);
    return TextButton(
      key: const Key('language-button'),
      onPressed: () => ref.read(localeControllerProvider.notifier).toggle(),
      child: Text(t.switchLanguage),
    );
  }
}
