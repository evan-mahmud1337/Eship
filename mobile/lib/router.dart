import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'features/auth/auth_controller.dart';
import 'features/auth/login_screen.dart';
import 'features/home/field_home_screen.dart';
import 'features/home/office_home_screen.dart';

abstract final class Routes {
  static const login = '/login';
  static const field = '/field'; // SR / delivery
  static const office = '/office'; // owner / admin / accountant
}

/// Where a signed-in user belongs. Also stops anyone opening another role's panel.
String homeFor(SignedIn auth) => auth.user.role.isField ? Routes.field : Routes.office;

final routerProvider = Provider<GoRouter>((ref) {
  final refresh = ValueNotifier<int>(0);
  ref.listen(authControllerProvider, (_, _) => refresh.value++);
  ref.onDispose(refresh.dispose);

  final router = GoRouter(
    initialLocation: '/',
    refreshListenable: refresh,
    redirect: (context, state) {
      final auth = ref.read(authControllerProvider);
      final loc = state.matchedLocation;
      return switch (auth) {
        SignedOut() => loc == Routes.login ? null : Routes.login,
        SignedIn() => loc == homeFor(auth) ? null : homeFor(auth),
      };
    },
    routes: [
      GoRoute(path: '/', builder: (_, _) => const SizedBox.shrink()),
      GoRoute(path: Routes.login, builder: (_, _) => const LoginScreen()),
      GoRoute(path: Routes.field, builder: (_, _) => const FieldHomeScreen()),
      GoRoute(path: Routes.office, builder: (_, _) => const OfficeHomeScreen()),
    ],
  );
  ref.onDispose(router.dispose);
  return router;
});
