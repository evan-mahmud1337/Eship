import 'package:material_ui/material_ui.dart';

import '../l10n/app_localizations.dart';
import 'theme.dart';

/// Rounded square with a soft tint behind an icon.
class IconChip extends StatelessWidget {
  const IconChip({super.key, required this.icon, required this.tint, this.size = 44});
  final IconData icon;
  final Tint tint;
  final double size;

  @override
  Widget build(BuildContext context) => Container(
        width: size,
        height: size,
        decoration: BoxDecoration(color: tint.bg, borderRadius: BorderRadius.circular(size * .3)),
        child: Icon(icon, color: tint.fg, size: size * .52),
      );
}

/// First letter of a name in a circle.
class Initials extends StatelessWidget {
  const Initials(this.name, {super.key, this.size = 48, this.onDark = false});
  final String name;
  final double size;
  final bool onDark;

  @override
  Widget build(BuildContext context) {
    final letter = name.trim().isEmpty ? '?' : name.trim().characters.first;
    return Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: onDark ? Colors.white.withValues(alpha: .18) : const Color(0xFFEDE9FE),
        border: onDark ? Border.all(color: Colors.white.withValues(alpha: .3)) : null,
      ),
      child: Text(letter,
          style: TextStyle(
              fontSize: size * .42, fontWeight: FontWeight.w600, color: onDark ? Colors.white : const Color(0xFF5B21B6))),
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key});
  final String text;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.fromLTRB(4, 24, 4, 12),
        child: Text(text, style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w600)),
      );
}

/// A feature tile in the dashboard grid. Without [onTap] it shows a "coming soon" badge.
class FeatureTile extends StatelessWidget {
  const FeatureTile({super.key, required this.icon, required this.tint, required this.label, this.onTap});
  final IconData icon;
  final Tint tint;
  final String label;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final t = AppLocalizations.of(context);
    final soon = onTap == null;
    return Card(
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Opacity(opacity: soon ? .7 : 1, child: IconChip(icon: icon, tint: tint, size: 40)),
                const SizedBox(width: 8),
                if (soon)
                  Expanded(
                    child: Align(
                      alignment: Alignment.topRight,
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Container(
                          padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                          decoration:
                              BoxDecoration(color: const Color(0xFFF3F4F6), borderRadius: BorderRadius.circular(99)),
                          child: Text(t.comingSoon,
                              style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w600, color: Brand.mute)),
                        ),
                      ),
                    ),
                  ),
              ]),
              const Spacer(),
              Text(label,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                      fontSize: 15.5,
                      height: 1.3,
                      fontWeight: FontWeight.w600,
                      color: soon ? Brand.ink.withValues(alpha: .7) : Brand.ink)),
            ],
          ),
        ),
      ),
    );
  }
}

class FeatureGrid extends StatelessWidget {
  const FeatureGrid({super.key, required this.children});
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => GridView.count(
        crossAxisCount: 2,
        padding: EdgeInsets.zero,
        shrinkWrap: true,
        physics: const NeverScrollableScrollPhysics(),
        mainAxisSpacing: 12,
        crossAxisSpacing: 12,
        childAspectRatio: 1.25,
        children: children,
      );
}

/// Icon in a big soft circle, a title and a line of text.
class EmptyState extends StatelessWidget {
  const EmptyState({super.key, required this.icon, required this.title, required this.text});
  final IconData icon;
  final String title;
  final String text;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 28, 20, 24),
          child: Column(children: [
            Container(
              width: 72,
              height: 72,
              decoration: const BoxDecoration(color: Brand.teal50, shape: BoxShape.circle),
              child: Icon(icon, size: 34, color: Brand.teal),
            ),
            const SizedBox(height: 16),
            Text(title, textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w600)),
            const SizedBox(height: 6),
            Text(text, textAlign: TextAlign.center, style: const TextStyle(color: Brand.mute, fontSize: 15, height: 1.5)),
          ]),
        ),
      );
}
