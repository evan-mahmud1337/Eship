# Distributor DMS

A mobile-first, multi-principal distribution management system for independent distributors in Bangladesh. Read [CLAUDE.md](CLAUDE.md) first: it holds the product context, the data model and the rules.

```
backend/   Django + DRF + MySQL API (runs as a cPanel Python app)
mobile/    Flutter app (SR / delivery / owner), offline-first
web/       Web admin (Django templates + HTMX, served by the same backend)
deploy/    cPanel deployment guide
docs/      Build plan
```

See [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md) for the slice-by-slice build order.

## Status

Phase 0 (foundations) and slices **S1 (login and role home)** and **S2 (companies)** are done. See [docs/BUILD_PLAN.md](docs/BUILD_PLAN.md).

### What exists

- `Tenant` and a custom `User` with phone login (BD numbers normalised to `+8801XXXXXXXXX`, Bengali digits accepted) and roles `OWNER / ADMIN / SR / DELIVERY / ACCOUNTANT`.
- JWT auth. Login returns the user's tenant and role, so the app knows which panel to open.
- Multi-tenancy via `TenantScopedModel` (see below).
- Server-side role permissions, deny by default.
- Bengali is the default language, and English is available through `Accept-Language: en`.
- Money helpers (`apps/common/money.py`) store amounts as integer paisa.
- Deploys to cPanel shared hosting via Passenger (`passenger_wsgi.py`) with WhiteNoise for static files. CI runs on GitHub Actions against MySQL. There is a seed command.

## Run locally

You need Python 3.10+ and MySQL 8 (or MariaDB 10.5+). Create the database:

```bash
mysql -uroot -e "CREATE DATABASE dms CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; CREATE USER 'dms'@'localhost' IDENTIFIED BY 'dms'; GRANT ALL ON dms.* TO 'dms'@'localhost'; GRANT ALL ON test_dms.* TO 'dms'@'localhost';"
```

The default connection is `mysql://dms:dms@localhost:3306/dms`. Override it with `DATABASE_URL`.

```bash
cd backend
pip install -r requirements-dev.txt
export DJANGO_DEBUG=1
python manage.py migrate
python manage.py seed          # demo tenant: owner 01700000001, SR 01700000002, password demo1234
python manage.py runserver
pytest
```

## Deploy

See [deploy/cpanel.md](deploy/cpanel.md).

## API

| Method | Path | Who |
|---|---|---|
| POST | `/api/auth/login/` `{phone, password}` → `{access, refresh, user}` | anyone |
| POST | `/api/auth/refresh/` `{refresh}` | anyone |
| GET | `/api/me/` | any tenant user |
| GET/POST/PATCH | `/api/users/` | OWNER, ADMIN |
| GET | `/api/health/` | anyone |
| GET/POST/PATCH | `/api/principals/` (companies; no delete, deactivate with `is_active`) | OWNER, ADMIN |

## Web admin (office panel)

Django templates + HTMX in `backend/apps/webadmin`, served at the site root. Only OWNER and ADMIN can log in; SR, DELIVERY and ACCOUNTANT users and platform staff are refused. It is Bengali by default, whatever the browser's language, and has a switch to English.

| Path | Page |
|---|---|
| `/login/` | Login with mobile number + password |
| `/` | Home: active staff and SR counts |
| `/companies/` | Companies; add, edit, activate/deactivate in place |
| `/staff/` | Staff list; activate/deactivate in place (HTMX) |
| `/staff/new/`, `/staff/<id>/edit/` | Add or edit staff |

Every web-admin view must use `@management_view`, and a test fails if one doesn't. The decorator checks the role and tenant on every request and runs the view inside the tenant context. The staff rules live in `apps/accounts/services.py` and are shared with the API:
- only the owner can create or edit an owner;
- nobody can change their own role or deactivate themselves.

## Mobile app

See [mobile/README.md](mobile/README.md).

## Multi-tenancy: how it works

- Every tenant-owned model subclasses `apps.tenancy.models.TenantScopedModel`.
- `Model.objects` filters to the current tenant. It **raises `NoTenantContext`** if no tenant is set, so it fails closed.
- `save()` stamps the tenant from context and refuses to write another tenant's row.
- The current tenant is set by `TenantJWTAuthentication` from the user's DB row. It never comes from a client header, a body field or a token claim. Middleware clears it after each request.
- Scripts, seeds and tests use `with tenant_context(tenant): ...`.
- `Model.all_tenants` is unscoped. Use it only in platform code such as Django admin for staff, never in API views.
- `bulk_create` / `QuerySet.update` skip `save()`, so set `tenant` explicitly there.
- `User` is special: login happens before the tenant is known, so `User.objects` is unscoped (auth only) and API views use `User.tenant_objects`.

## Translations

Source strings are in English and wrapped in `gettext_lazy`. The Bengali text is in `backend/locale/bn/LC_MESSAGES/django.po`. After changing strings, run:

```bash
python manage.py makemessages -l bn --ignore='tests/*'
# translate the new entries, then
python manage.py compilemessages
```

Commit the `.mo` files too: shared hosts usually lack `gettext`, so the server can't compile them. CI checks that they are up to date.
