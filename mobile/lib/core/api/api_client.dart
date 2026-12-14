import 'dart:async';

import 'package:dio/dio.dart';

import '../auth/session_store.dart';

/// Paths that must never trigger a token refresh.
const _authPaths = ['/api/auth/login/', '/api/auth/refresh/'];

/// Builds the app's Dio: base URL, JSON, language header, and bearer auth with
/// a single automatic refresh-and-retry when the access token has expired.
Dio buildApiClient({
  required String baseUrl,
  required SessionStore sessions,
  required String Function() languageCode,
  required Future<void> Function() onSessionExpired,
  HttpClientAdapter? adapter,
}) {
  BaseOptions options() => BaseOptions(
        baseUrl: baseUrl,
        connectTimeout: const Duration(seconds: 15),
        receiveTimeout: const Duration(seconds: 30),
        contentType: Headers.jsonContentType,
        responseType: ResponseType.json,
      );
  final dio = Dio(options());
  final refresher = Dio(options()); // no interceptors: used only to refresh
  if (adapter != null) {
    dio.httpClientAdapter = adapter;
    refresher.httpClientAdapter = adapter;
  }
  dio.interceptors.add(AuthInterceptor(
    dio: dio,
    refresher: refresher,
    sessions: sessions,
    languageCode: languageCode,
    onSessionExpired: onSessionExpired,
  ));
  return dio;
}

class AuthInterceptor extends Interceptor {
  AuthInterceptor({
    required this.dio,
    required this.refresher,
    required this.sessions,
    required this.languageCode,
    required this.onSessionExpired,
  });

  final Dio dio;
  final Dio refresher;
  final SessionStore sessions;
  final String Function() languageCode;
  final Future<void> Function() onSessionExpired;

  /// Shared by concurrent 401s so the refresh token is used exactly once
  /// (the server rotates it; a second use would fail).
  Future<bool>? _refreshing;

  @override
  void onRequest(RequestOptions options, RequestInterceptorHandler handler) {
    options.headers['Accept-Language'] = languageCode();
    final session = sessions.current;
    if (session != null && !_authPaths.contains(options.path)) {
      options.headers['Authorization'] = 'Bearer ${session.access}';
    }
    handler.next(options);
  }

  @override
  Future<void> onError(DioException err, ErrorInterceptorHandler handler) async {
    final req = err.requestOptions;
    final unauthorized = err.response?.statusCode == 401;
    if (!unauthorized || _authPaths.contains(req.path) || req.extra['retried'] == true) {
      return handler.next(err);
    }
    final sentWith = req.headers['Authorization'];
    final current = sessions.current;
    // Another request may have refreshed already while this one was in flight.
    final alreadyRefreshed = current != null && sentWith != 'Bearer ${current.access}';
    final ok = alreadyRefreshed || await (_refreshing ??= _refresh().whenComplete(() => _refreshing = null));
    if (!ok) return handler.next(err);
    try {
      req.extra['retried'] = true;
      req.headers['Authorization'] = 'Bearer ${sessions.current!.access}';
      handler.resolve(await dio.fetch(req));
    } on DioException catch (e) {
      handler.next(e);
    }
  }

  Future<bool> _refresh() async {
    final session = sessions.current;
    if (session == null) return false;
    try {
      final r = await refresher.post<Map<String, dynamic>>('/api/auth/refresh/', data: {'refresh': session.refresh});
      final data = r.data!;
      await sessions.save(session.copyWith(
        access: data['access'] as String,
        refresh: data['refresh'] as String? ?? session.refresh,
      ));
      return true;
    } on DioException catch (e) {
      final status = e.response?.statusCode;
      if (status == 401 || status == 400) {
        // Refresh token expired, or the user/tenant was disabled: log out.
        await onSessionExpired();
      }
      // Network trouble: keep the session; the caller sees the error and can retry.
      return false;
    }
  }
}
