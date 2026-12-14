import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_error.dart';
import '../../core/auth/session.dart';
import '../../core/providers.dart';

sealed class AuthState {
  const AuthState();
}

class SignedOut extends AuthState {
  const SignedOut({this.sessionExpired = false});
  final bool sessionExpired;
}

class SignedIn extends AuthState {
  const SignedIn(this.session);
  final Session session;
  AppUser get user => session.user;
}

final authControllerProvider = NotifierProvider<AuthController, AuthState>(AuthController.new);

class AuthController extends Notifier<AuthState> {
  @override
  AuthState build() {
    final saved = ref.read(sessionStoreProvider).current;
    if (saved == null) return const SignedOut();
    // Offline-first: open the saved panel immediately, then refresh the profile
    // in the background when the network allows.
    Future.microtask(refreshProfile);
    return SignedIn(saved);
  }

  /// Returns null on success, or the failure to show.
  Future<ApiFailure?> login(String phone, String password) async {
    try {
      final session = await ref.read(authRepositoryProvider).login(phone, password);
      await ref.read(sessionStoreProvider).save(session);
      state = SignedIn(session);
      return null;
    } on ApiFailure catch (f) {
      return f;
    }
  }

  /// Picks up role or name changes made in the office. Silent on network errors.
  Future<void> refreshProfile() async {
    final store = ref.read(sessionStoreProvider);
    try {
      final user = await ref.read(authRepositoryProvider).me();
      final current = store.current;
      if (current == null) return; // logged out meanwhile
      final updated = current.copyWith(user: user);
      await store.save(updated);
      state = SignedIn(updated);
    } on ApiFailure {
      // Offline, or the session was expired by the API client (which calls expire()).
    }
  }

  Future<void> logout() async {
    await ref.read(sessionStoreProvider).clear();
    state = const SignedOut();
  }

  /// Called by the API client when the refresh token is rejected.
  Future<void> expire() async {
    await ref.read(sessionStoreProvider).clear();
    state = const SignedOut(sessionExpired: true);
  }
}
