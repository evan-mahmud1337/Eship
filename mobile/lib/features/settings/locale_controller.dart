import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/providers.dart';

const supportedLanguages = ['bn', 'en'];
const _key = 'locale';

/// The language saved on the device, read once at startup (main.dart). Bengali by default.
final initialLanguageProvider = Provider<String>((ref) => 'bn');

Future<String> loadSavedLanguage(Future<String?> Function(String) read) async {
  final saved = await read(_key);
  return supportedLanguages.contains(saved) ? saved! : 'bn';
}

final localeControllerProvider = NotifierProvider<LocaleController, Locale>(LocaleController.new);

class LocaleController extends Notifier<Locale> {
  @override
  Locale build() => Locale(ref.watch(initialLanguageProvider));

  Future<void> set(String code) async {
    if (!supportedLanguages.contains(code)) return;
    state = Locale(code);
    await ref.read(keyValueStoreProvider).write(_key, code);
  }

  Future<void> toggle() => set(state.languageCode == 'bn' ? 'en' : 'bn');
}
