import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'app.dart';
import 'core/auth/session_store.dart';
import 'core/providers.dart';
import 'core/storage/key_value_store.dart';
import 'features/settings/locale_controller.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  // Load the saved session and language before the first frame, so a logged-in
  // SR opens straight into their panel, with or without network.
  final kv = SecureKeyValueStore();
  final sessions = SessionStore(kv);
  await sessions.load();
  final language = await loadSavedLanguage(kv.read);

  runApp(ProviderScope(
    overrides: [
      keyValueStoreProvider.overrideWithValue(kv),
      sessionStoreProvider.overrideWithValue(sessions),
      initialLanguageProvider.overrideWithValue(language),
    ],
    child: const DmsApp(),
  ));
}
