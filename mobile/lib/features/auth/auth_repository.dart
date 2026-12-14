import 'package:dio/dio.dart';

import '../../core/api/api_error.dart';
import '../../core/auth/session.dart';

class AuthRepository {
  AuthRepository(this._dio);
  final Dio _dio;

  /// The server accepts the number as typed (01…, +880…, Bengali digits) and normalises it.
  Future<Session> login(String phone, String password) async {
    try {
      final r = await _dio.post<Map<String, dynamic>>('/api/auth/login/',
          data: {'phone': phone.trim(), 'password': password});
      return Session.fromJson(r.data!);
    } on Object catch (e) {
      throw ApiFailure.from(e);
    }
  }

  Future<AppUser> me() async {
    try {
      final r = await _dio.get<Map<String, dynamic>>('/api/me/');
      return AppUser.fromJson(r.data!);
    } on Object catch (e) {
      throw ApiFailure.from(e);
    }
  }
}
