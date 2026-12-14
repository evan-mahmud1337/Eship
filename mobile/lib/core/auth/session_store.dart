import 'dart:convert';

import '../storage/key_value_store.dart';
import 'session.dart';

/// Persists the logged-in session (tokens + user) so the app opens straight to
/// the right panel, even with no network. Keeps an in-memory copy for requests.
class SessionStore {
  SessionStore(this._kv);

  static const _key = 'session.v1';
  final KeyValueStore _kv;
  Session? _current;

  Session? get current => _current;

  Future<Session?> load() async {
    final raw = await _kv.read(_key);
    if (raw == null) return _current = null;
    try {
      return _current = Session.fromJson(jsonDecode(raw) as Map<String, dynamic>);
    } on Object {
      await _kv.delete(_key); // corrupt or from an incompatible version: log in again
      return _current = null;
    }
  }

  Future<void> save(Session session) async {
    _current = session;
    await _kv.write(_key, jsonEncode(session.toJson()));
  }

  Future<void> clear() async {
    _current = null;
    await _kv.delete(_key);
  }
}
