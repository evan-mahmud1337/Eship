import 'package:dms_app/app.dart';
import 'package:dms_app/core/auth/session.dart';
import 'package:dms_app/core/auth/session_store.dart';
import 'package:dms_app/core/providers.dart';
import 'package:dms_app/core/storage/key_value_store.dart';
import 'package:dms_app/features/settings/locale_controller.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/fake_api.dart';

class Harness {
  Harness({Session? saved, this.language = 'bn'})
      : kv = MemoryKeyValueStore(),
        api = FakeApi() {
    sessions = SessionStore(kv);
    if (saved != null) {
      // Mirror main(): the session is loaded before the app starts.
      sessions.save(saved);
    }
  }

  final MemoryKeyValueStore kv;
  final FakeApi api;
  final String language;
  late final SessionStore sessions;

  Future<void> pump(WidgetTester tester) async {
    // A typical Android phone: 360 x 780 logical pixels.
    tester.view.physicalSize = const Size(1080, 2340);
    tester.view.devicePixelRatio = 3;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(ProviderScope(
      overrides: [
        keyValueStoreProvider.overrideWithValue(kv),
        sessionStoreProvider.overrideWithValue(sessions),
        httpAdapterProvider.overrideWithValue(api),
        initialLanguageProvider.overrideWithValue(language),
      ],
      child: const DmsApp(),
    ));
    await tester.pumpAndSettle();
  }
}

Future<void> logIn(WidgetTester tester, String phone, String password) async {
  await tester.enterText(find.byKey(const Key('phone')), phone);
  await tester.enterText(find.byKey(const Key('password')), password);
  await tapVisible(tester, const Key('login-button'));
}

Future<void> tapVisible(WidgetTester tester, Key key) async {
  await tester.ensureVisible(find.byKey(key));
  await tester.pumpAndSettle();
  await tester.tap(find.byKey(key));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('starts on the login screen, in Bengali', (tester) async {
    await Harness().pump(tester);
    expect(find.text('লগইন'), findsOneWidget);
    expect(find.text('মোবাইল নম্বর'), findsOneWidget);
  });

  testWidgets('empty fields are validated locally without calling the server', (tester) async {
    final h = Harness();
    await h.pump(tester);
    await tapVisible(tester, const Key('login-button'));
    expect(find.text('মোবাইল নম্বর দিন'), findsOneWidget);
    expect(find.text('পাসওয়ার্ড দিন'), findsOneWidget);
    expect(h.api.requests, isEmpty);
  });

  testWidgets('SR logs in and lands on the field panel; session is saved', (tester) async {
    final h = Harness();
    h.api.on('POST /api/auth/login/', (_, body) {
      expect(body, {'phone': '01700000002', 'password': 'pw'});
      return FakeResponse(200, loginJson(role: 'SR'));
    });
    h.api.on('GET /api/me/', (_, _) => FakeResponse(200, userJson()));
    await h.pump(tester);
    await logIn(tester, ' 01700000002 ', 'pw');
    expect(find.byKey(const Key('field-home')), findsOneWidget);
    expect(find.text('স্বাগতম, রহিম'), findsOneWidget);
    expect(find.text('আজকের কাজ'), findsOneWidget);
    expect(h.kv.data.keys, contains('session.v1'));
  });

  testWidgets('owner logs in and lands on the office panel', (tester) async {
    final h = Harness();
    h.api.on('POST /api/auth/login/', (_, _) => FakeResponse(200, loginJson(role: 'OWNER')));
    await h.pump(tester);
    await logIn(tester, '01700000001', 'pw');
    expect(find.byKey(const Key('office-home')), findsOneWidget);
    expect(find.byKey(const Key('field-home')), findsNothing);
  });

  testWidgets('wrong password shows the server message', (tester) async {
    final h = Harness();
    h.api.on('POST /api/auth/login/',
        (_, _) => const FakeResponse(400, {'non_field_errors': ['মোবাইল নম্বর বা পাসওয়ার্ড ভুল।']}));
    await h.pump(tester);
    await logIn(tester, '01700000002', 'wrong');
    expect(find.text('মোবাইল নম্বর বা পাসওয়ার্ড ভুল।'), findsOneWidget);
    expect(find.byKey(const Key('field-home')), findsNothing);
  });

  testWidgets('no network on login shows a network message', (tester) async {
    final h = Harness()..api.offline = true;
    await h.pump(tester);
    await logIn(tester, '01700000002', 'pw');
    expect(find.textContaining('ইন্টারনেট সংযোগ'), findsOneWidget);
  });

  testWidgets('a saved SR session opens the field panel even when offline', (tester) async {
    final h = Harness(saved: Session.fromJson(loginJson(role: 'SR')))..api.offline = true;
    await h.pump(tester);
    expect(find.byKey(const Key('field-home')), findsOneWidget);
    expect(h.kv.data.keys, contains('session.v1')); // offline must not log out
  });

  testWidgets('role changed in the office moves the user to the right panel', (tester) async {
    final h = Harness(saved: Session.fromJson(loginJson(role: 'SR')));
    h.api.on('GET /api/me/', (_, _) => FakeResponse(200, userJson(role: 'ADMIN', roleLabel: 'অ্যাডমিন')));
    await h.pump(tester);
    expect(find.byKey(const Key('office-home')), findsOneWidget);
  });

  testWidgets('disabled account is logged out with a notice', (tester) async {
    final h = Harness(saved: Session.fromJson(loginJson(role: 'SR')));
    h.api.on('GET /api/me/', (_, _) => const FakeResponse(401, {'detail': 'disabled'}));
    h.api.on('POST /api/auth/refresh/', (_, _) => const FakeResponse(401, {'detail': 'disabled'}));
    await h.pump(tester);
    expect(find.text('লগইন'), findsOneWidget);
    expect(find.text('সেশন শেষ হয়েছে। আবার লগইন করুন।'), findsOneWidget);
    expect(h.kv.data.containsKey('session.v1'), isFalse);
  });

  testWidgets('logout asks first, then clears the session', (tester) async {
    final h = Harness(saved: Session.fromJson(loginJson(role: 'SR')));
    h.api.on('GET /api/me/', (_, _) => FakeResponse(200, userJson()));
    await h.pump(tester);
    await tester.tap(find.byKey(const Key('logout')));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('confirm-logout')));
    await tester.pumpAndSettle();
    expect(find.text('লগইন'), findsOneWidget);
    expect(h.kv.data.containsKey('session.v1'), isFalse);
  });

  testWidgets('language switch to English is remembered and sent to the API', (tester) async {
    final h = Harness();
    h.api.on('POST /api/auth/login/', (_, _) => FakeResponse(200, loginJson()));
    await h.pump(tester);
    await tester.tap(find.byKey(const Key('language-button')));
    await tester.pumpAndSettle();
    expect(find.text('Mobile number'), findsOneWidget);
    expect(h.kv.data['locale'], 'en');
    await logIn(tester, '01700000002', 'pw');
    expect(h.api.requests.first.headers['Accept-Language'], 'en');
  });
}
