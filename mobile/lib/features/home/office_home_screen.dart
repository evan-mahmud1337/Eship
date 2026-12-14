import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import 'home_scaffold.dart';

/// Owner / admin / accountant panel. Business numbers arrive with slices S11–S13.
class OfficeHomeScreen extends StatelessWidget {
  const OfficeHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return HomeScaffold(
      key: const Key('office-home'),
      title: t.officeHomeTitle,
      child: InfoCard(icon: Icons.storefront, text: t.officeHomeInfo),
    );
  }
}
