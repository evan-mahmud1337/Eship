import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../config.dart';
import '../features/auth/auth_controller.dart';
import '../features/auth/auth_repository.dart';
import '../features/settings/locale_controller.dart';
import 'api/api_client.dart';
import 'auth/session_store.dart';
import 'storage/key_value_store.dart';

/// Overridden in main() with the already-loaded instances, and in tests with fakes.
final keyValueStoreProvider = Provider<KeyValueStore>((ref) => SecureKeyValueStore());
final sessionStoreProvider = Provider<SessionStore>((ref) => SessionStore(ref.watch(keyValueStoreProvider)));
final apiBaseUrlProvider = Provider<String>((ref) => AppConfig.apiBaseUrl);

/// Tests swap in a fake adapter; null means real HTTP.
final httpAdapterProvider = Provider<HttpClientAdapter?>((ref) => null);

final dioProvider = Provider<Dio>((ref) => buildApiClient(
      baseUrl: ref.watch(apiBaseUrlProvider),
      sessions: ref.watch(sessionStoreProvider),
      adapter: ref.watch(httpAdapterProvider),
      languageCode: () => ref.read(localeControllerProvider).languageCode,
      onSessionExpired: () => ref.read(authControllerProvider.notifier).expire(),
    ));

final authRepositoryProvider = Provider<AuthRepository>((ref) => AuthRepository(ref.watch(dioProvider)));
