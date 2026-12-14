import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import '../../ui/theme.dart';
import '../../ui/widgets.dart';
import 'home_scaffold.dart';

/// SR / delivery panel. Routes, shops and order booking arrive in slices S5–S7.
class FieldHomeScreen extends StatelessWidget {
  const FieldHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return HomeScaffold(
      key: const Key('field-home'),
      children: [
        SectionTitle(t.fieldHomeTitle),
        EmptyState(icon: Icons.route_rounded, title: t.fieldEmptyTitle, text: t.fieldHomeEmpty),
        SectionTitle(t.toolsTitle),
        FeatureGrid(children: [
          FeatureTile(icon: Icons.storefront_outlined, tint: Tint.teal, label: t.toolRoutes),
          FeatureTile(icon: Icons.receipt_long_outlined, tint: Tint.violet, label: t.toolOrders),
          FeatureTile(icon: Icons.location_on_outlined, tint: Tint.amber, label: t.toolCheckIn),
          FeatureTile(icon: Icons.payments_outlined, tint: Tint.rose, label: t.toolCollection),
        ]),
      ],
    );
  }
}
