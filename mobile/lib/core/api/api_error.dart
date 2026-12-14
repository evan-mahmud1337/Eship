import 'package:dio/dio.dart';

/// A failure to show the user. [message] is already localised: either the
/// server's own (Bengali/English) error text, or null for [kind] to pick a local one.
class ApiFailure implements Exception {
  const ApiFailure(this.kind, [this.message]);

  final ApiFailureKind kind;
  final String? message;

  factory ApiFailure.from(Object error) {
    if (error is ApiFailure) return error;
    if (error is! DioException) return const ApiFailure(ApiFailureKind.unknown);
    switch (error.type) {
      case DioExceptionType.connectionTimeout:
      case DioExceptionType.sendTimeout:
      case DioExceptionType.receiveTimeout:
      case DioExceptionType.connectionError:
        return const ApiFailure(ApiFailureKind.network);
      default:
        break;
    }
    final status = error.response?.statusCode;
    final kind = status == 401 ? ApiFailureKind.unauthorized : ApiFailureKind.server;
    return ApiFailure(kind, _serverMessage(error.response?.data));
  }

  /// DRF errors look like {"detail": "..."} or {"field": ["..."], "non_field_errors": ["..."]}.
  static String? _serverMessage(Object? data) {
    if (data is! Map) return null;
    final detail = data['detail'];
    if (detail is String) return detail;
    for (final key in ['non_field_errors', ...data.keys.map((k) => '$k')]) {
      final v = data[key];
      if (v is List && v.isNotEmpty && v.first is String) return v.first as String;
      if (v is String) return v;
    }
    return null;
  }

  @override
  String toString() => 'ApiFailure($kind, $message)';
}

enum ApiFailureKind { network, unauthorized, server, unknown }
