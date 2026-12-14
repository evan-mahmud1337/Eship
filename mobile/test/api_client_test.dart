import 'package:dio/dio.dart';
import 'package:dms_app/core/api/api_client.dart';
import 'package:dms_app/core/api/api_error.dart';
import 'package:dms_app/core/auth/session.dart';
import 'package:dms_app/core/auth/session_store.dart';
import 'package:dms_app/core/storage/key_value_store.dart';
import 'package:flutter_test/flutter_test.dart';

import 'support/fake_api.dart';

void main() {
  late FakeApi api;
  late SessionStore sessions;
  late Dio dio;
  late int expiredCalls;

  setUp(() async {
    api = FakeApi();
    sessions = SessionStore(MemoryKeyValueStore());
    await sessions.save(Session.fromJson(loginJson(access: 'old', refresh: 'r-old')));
    expiredCalls = 0;
    dio = buildApiClient(
      baseUrl: 'http://test',
      sessions: sessions,
      adapter: api,
      languageCode: () => 'bn',
      onSessionExpired: () async {
        expiredCalls++;
        await sessions.clear();
      },
    );
  });

  /// /api/me/ answers 401 unless called with the 'new' access token.
  void meNeedsNewToken() => api.on('GET /api/me/', (req, _) {
        return req.headers['Authorization'] == 'Bearer new'
            ? FakeResponse(200, userJson())
            : const FakeResponse(401, {'detail': 'token expired'});
      });

  test('sends bearer token and language', () async {
    api.on('GET /api/me/', (_, _) => FakeResponse(200, userJson()));
    await dio.get('/api/me/');
    final req = api.requests.single;
    expect(req.headers['Authorization'], 'Bearer old');
    expect(req.headers['Accept-Language'], 'bn');
  });

  test('on 401 refreshes once, stores rotated tokens and retries', () async {
    meNeedsNewToken();
    api.on('POST /api/auth/refresh/', (_, body) {
      expect(body, {'refresh': 'r-old'});
      return const FakeResponse(200, {'access': 'new', 'refresh': 'r-new'});
    });
    final r = await dio.get<Map<String, dynamic>>('/api/me/');
    expect(r.statusCode, 200);
    expect(sessions.current!.access, 'new');
    expect(sessions.current!.refresh, 'r-new');
    expect(api.count('POST /api/auth/refresh/'), 1);
  });

  test('concurrent 401s share a single refresh (refresh token is single-use)', () async {
    meNeedsNewToken();
    api.on('POST /api/auth/refresh/', (_, _) async {
      await Future<void>.delayed(const Duration(milliseconds: 20));
      return const FakeResponse(200, {'access': 'new', 'refresh': 'r-new'});
    });
    final results = await Future.wait([for (var i = 0; i < 3; i++) dio.get('/api/me/')]);
    expect(results.map((r) => r.statusCode), everyElement(200));
    expect(api.count('POST /api/auth/refresh/'), 1);
  });

  test('rejected refresh logs the user out', () async {
    meNeedsNewToken();
    api.on('POST /api/auth/refresh/', (_, _) => const FakeResponse(401, {'detail': 'invalid'}));
    await expectLater(dio.get('/api/me/'), throwsA(isA<DioException>()));
    expect(expiredCalls, 1);
    expect(sessions.current, isNull);
  });

  test('network failure during refresh keeps the session', () async {
    api.on('GET /api/me/', (_, _) => const FakeResponse(401, {'detail': 'token expired'}));
    api.on('POST /api/auth/refresh/', (req, _) => throw DioException.connectionError(requestOptions: req, reason: 'x'));
    await expectLater(dio.get('/api/me/'), throwsA(isA<DioException>()));
    expect(expiredCalls, 0);
    expect(sessions.current, isNotNull);
  });

  test('login endpoint never triggers a refresh and sends no stale token', () async {
    api.on('POST /api/auth/login/', (_, _) => const FakeResponse(401, {'detail': 'nope'}));
    await expectLater(dio.post('/api/auth/login/', data: {}), throwsA(isA<DioException>()));
    expect(api.count('POST /api/auth/refresh/'), 0);
    expect(api.requests.single.headers.containsKey('Authorization'), isFalse);
  });

  group('ApiFailure', () {
    DioException err(int status, Object data) => DioException(
          requestOptions: RequestOptions(),
          response: Response(requestOptions: RequestOptions(), statusCode: status, data: data),
          type: DioExceptionType.badResponse,
        );

    test('reads DRF non_field_errors', () {
      final f = ApiFailure.from(err(400, {'non_field_errors': ['মোবাইল নম্বর বা পাসওয়ার্ড ভুল।']}));
      expect(f.kind, ApiFailureKind.server);
      expect(f.message, 'মোবাইল নম্বর বা পাসওয়ার্ড ভুল।');
    });

    test('reads detail and field errors', () {
      expect(ApiFailure.from(err(403, {'detail': 'x'})).message, 'x');
      expect(ApiFailure.from(err(400, {'phone': ['bad phone']})).message, 'bad phone');
    });

    test('connection errors are network failures', () {
      final f = ApiFailure.from(DioException.connectionError(requestOptions: RequestOptions(), reason: 'x'));
      expect(f.kind, ApiFailureKind.network);
      expect(f.message, isNull);
    });
  });
}
