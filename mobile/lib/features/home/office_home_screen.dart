import 'package:material_ui/material_ui.dart';

import '../../l10n/app_localizations.dart';
import '../../ui/theme.dart';
import '../../ui/widgets.dart';
import 'home_scaffold.dart';

/// Owner / admin / accountant panel. Business numbers arrive with slices S11–S13.
class OfficeHomeScreen extends StatelessWidget {
  const OfficeHomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    return HomeScaffold(
      key: const Key('office-home'),
      children: [
        SectionTitle(t.officeHomeTitle),
        FeatureGrid(children: [
          FeatureTile(icon: Icons.receipt_long_outlined, tint: Tint.teal, label: t.toolOrders),
          FeatureTile(icon: Icons.account_balance_wallet_outlined, tint: Tint.rose, label: t.toolBaki),
          FeatureTile(icon: Icons.apartment_outlined, tint: Tint.violet, label: t.toolDues),
          FeatureTile(icon: Icons.inventory_2_outlined, tint: Tint.amber, label: t.toolStock),
        ]),
        const SizedBox(height: 16),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
              const IconChip(icon: Icons.desktop_windows_outlined, tint: Tint.teal, size: 40),
              const SizedBox(width: 14),
              Expanded(child: Text(t.officeHomeInfo, style: const TextStyle(fontSize: 15, height: 1.5, color: Brand.mute))),
            ]),
          ),
        ),
      ],
    );
  }
}
