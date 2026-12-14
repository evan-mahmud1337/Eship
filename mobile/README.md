# mobile/ — Flutter app (Phase 1)

Not scaffolded yet. Planned per CLAUDE.md:

- One app with role-based panels after login (`POST /api/auth/login/` returns `user.role` and `user.tenant`).
- Drift (SQLite) local DB, Riverpod, Dio, geolocator + a foreground service.
- Offline-first: every record created offline carries a client-generated `client_uuid`. Pushes are batched and idempotent, and pulls are delta syncs by `updated_at` (every tenant-scoped table already has an indexed `updated_at`).
- Bengali-first ARB i18n (`bn` default, `en` optional).
- Keep the refresh token: it lasts 30 days, so an SR can sync after days offline.
