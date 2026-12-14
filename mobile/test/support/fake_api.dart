import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

typedef FakeHandler = FutureOr<FakeResponse> Function(RequestOptions req, Map<String, dynamic>? body);

class FakeResponse {
  const FakeResponse(this.status, [this.json]);
  final int status;
  final Object? json;
}

/// A fake HTTP server for Dio. Register handlers by "METHOD /path".
/// A handler that throws a [DioExceptionType.connectionError] simulates being offline.
class FakeApi implements HttpClientAdapter {
  final Map<String, FakeHandler> handlers = {};
  final List<RequestOptions> requests = [];
  bool offline = false;

  void on(String route, FakeHandler handler) => handlers[route] = handler;

  int count(String route) => requests.where((r) => '${r.method} ${r.path}' == route).length;

  @override
  Future<ResponseBody> fetch(RequestOptions options, Stream<Uint8List>? requestStream, Future<void>? cancelFuture) async {
    requests.add(options);
    if (offline) {
      throw DioException.connectionError(requestOptions: options, reason: 'offline (fake)');
    }
    final key = '${options.method} ${options.path}';
    final handler = handlers[key];
    if (handler == null) return _json(404, {'detail': 'no fake for $key'});
    Map<String, dynamic>? body;
    if (requestStream != null) {
      final bytes = await requestStream.fold<List<int>>([], (a, b) => a..addAll(b));
      if (bytes.isNotEmpty) body = jsonDecode(utf8.decode(bytes)) as Map<String, dynamic>;
    } else if (options.data is Map) {
      body = Map<String, dynamic>.from(options.data as Map);
    }
    final r = await handler(options, body);
    return _json(r.status, r.json);
  }

  ResponseBody _json(int status, Object? json) => ResponseBody.fromString(
        jsonEncode(json),
        status,
        headers: {
          Headers.contentTypeHeader: [Headers.jsonContentType],
        },
      );

  @override
  void close({bool force = false}) {}
}

Map<String, dynamic> userJson({String role = 'SR', String name = 'রহিম', String roleLabel = 'এসআর'}) => {
      'id': 7,
      'phone': '+8801700000002',
      'name': name,
      'role': role,
      'role_label': roleLabel,
      'tenant': {'id': 1, 'name': 'রহমান ট্রেডার্স'},
    };

Map<String, dynamic> loginJson({String role = 'SR', String access = 'a1', String refresh = 'r1'}) => {
      'access': access,
      'refresh': refresh,
      'user': userJson(role: role, roleLabel: role == 'SR' ? 'এসআর' : 'মালিক'),
    };
