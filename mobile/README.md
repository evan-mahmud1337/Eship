# mobile/: Flutter app

There is one app for every role. Login returns the user's role, and the app opens the matching panel:

| Role | Panel |
|---|---|
| SR, DELIVERY | Field panel: routes, shops, orders (from S5) |
| OWNER, ADMIN, ACCOUNTANT | Office panel: business summary (from S11) |

## Run

Requires Flutter 3.50+, which uses the `material_ui` package.

```bash
flutter pub get
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000   # Android emulator → Django on your PC
```

`10.0.2.2` is the emulator's address for your computer. On a real phone, use your PC's LAN IP, and run Django with `runserver 0.0.0.0:8000` and that IP in `DJANGO_ALLOWED_HOSTS`. For production builds, pass your HTTPS API URL. Debug builds allow plain HTTP; release builds don't.

Demo logins from `python manage.py seed`:
- SR: `01700000002` / `demo1234`
- Owner: `01700000001` / `demo1234`

## Test

```bash
flutter analyze
flutter test
```

The tests use a fake HTTP server (`test/support/fake_api.dart`). No backend is needed.

## How it's built

- `lib/core/api/api_client.dart` is the Dio setup. It adds the bearer token and `Accept-Language`. When a token expires it refreshes once and retries. Concurrent requests share one refresh, because the server rotates refresh tokens. If the refresh token is rejected, the user is logged out. If the network fails, the session is kept.
- `lib/core/auth/` holds the session model and storage. The session is kept in secure storage (Keystore/Keychain) and loaded before the first frame, so a logged-in SR opens straight into their panel **with no network**.
- `lib/features/auth/auth_controller.dart` (Riverpod) handles login and logout. It also refreshes the profile in the background, which picks up a role changed in the office.
- `lib/router.dart` (go_router) sends each role to its own panel and to nowhere else.
- `lib/l10n/*.arb` holds the strings. Bengali (`app_bn.arb`) is the template and the default, and English is optional. The `app_localizations*.dart` files are generated at build time and are not committed.
