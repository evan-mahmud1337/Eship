import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import 'home_scaffold.dart';

/// SR / delivery panel. Routes, shops and order booking arrive in slices S5–S6.
class FieldHomeScreen extends StatelessWidget {
  const FieldHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return HomeScaffold(
      key: const Key('field-home'),
      title: t.fieldHomeTitle,
      child: InfoCard(icon: Icons.route, text: t.fieldHomeEmpty),
    );
  }
}
