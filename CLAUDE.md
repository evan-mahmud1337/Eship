# CLAUDE.md — Distributor DMS (working title; rename as you like)

Project context for Claude Code. Read this before writing any code. Keep it current as decisions change.

## What we're building
A **mobile-first, multi-principal Distribution Management System (DMS)** for **independent distributors in Bangladesh** — the small-to-mid distributor in a bazar who carries several companies' products at once (e.g. 8 companies), runs a few SRs on fixed beats, and sells mostly on credit (baki).

This is **NOT** an enterprise, brand-side SFA tool. Competitors (Sokrio, SalesLead) sell top-down to large FMCG brands, organised around one principal's view of its own network. **We sell bottom-up to the distributor himself.** The distributor is our customer and owns his data. Keep that lens on every decision.

## The wedge — must be excellent; do NOT build a generic DMS
1. **Multi-principal** — one distributor, many companies, with **separate stock and separate dues per company**, in one app.
2. **Baki ledger** — per-outlet credit with **aging and collection**, simple and central.
3. **Influencer incentives** — mistri / painter / electrician / doctor / farmer payouts (later phase, but model for it now).
4. **Distributor-first, Bengali-first, offline-first, self-serve, affordable.**

Everything Sokrio/SalesLead already do well (routes, offline orders, GPS check-ins, live tracking) we **match, not out-build**. We win on the four points above.

## Users & roles — single app, role-based login
- **OWNER / ADMIN** — runs the business (office + mobile).
- **SR** (sales rep) — books orders on beats, offline.
- **DELIVERY** — delivers + collects cash/baki (may be merged with SR early).
- **ACCOUNTANT** — optional, later.

One Flutter app. Login resolves **TENANT + ROLE**; role decides which panel opens. A one-man distributor with no SR just logs in as OWNER and books his own orders.

## Architecture
- **Backend API:** Django + Django REST Framework + **MySQL** (8.0.11+ or MariaDB 10.5+, `utf8mb4` for Bengali). Driver: `mysqlclient` if the host can build it, otherwise pure-Python PyMySQL (the default in `requirements.txt`).
- **Mobile:** Flutter. Local DB **Drift (SQLite)**. State: Riverpod (or Bloc). HTTP: Dio. Background location: geolocator + a foreground service.
- **Web admin:** **Django templates + HTMX**, served by the same backend. One deployable app, and no Node build on shared hosting.
- **Maps:** MapLibre + OpenStreetMap tiles (avoid Google Maps per-load billing at scale).
- **Hosting: cPanel shared hosting**, no Docker. The backend runs as a cPanel **Setup Python App** (Phusion Passenger, entry `backend/passenger_wsgi.py`), and **WhiteNoise** serves static files. Config comes from environment variables set in cPanel. Full steps are in `deploy/cpanel.md`.

### Shared-hosting constraints (design around these)
- **No long-running processes:** no Celery, Redis, websockets or always-on workers. Scheduled work = `manage.py` commands run by **cPanel Cron Jobs**. "Live" features (SR map) **poll**, they don't push.
- **Passenger may run several processes and stop idle ones.** Keep no state in memory, and keep requests short. A sync push must finish in one request, so batch on the client.
- **Python 3.10+** must be offered by the host (Django 5.2 needs it). CI tests on 3.11.
- **No `gettext` on the server:** commit compiled `.mo` translation files.
- **Tight disk and CPU:** paginate everything, keep uploads small, and keep heavy reports out of the request path when we get there.

## Hard rules
- **Multi-tenant:** every row carries `tenant_id`; every query is tenant-scoped via a base manager/queryset, never per-view. Never leak across tenants.
- **Authorization is server-side:** the API enforces role per endpoint. Hiding screens in the app is UX, not security — an SR token must be rejected on admin endpoints.
- **Money:** store as integer paisa or `Decimal`, never float. Single currency (BDT).
- **Bengali-first UI:** all user-facing strings via i18n from day one; Bengali default, English optional. Trade terms to use: পরিবেশক (distributor), এসআর (SR), রুট/বিট (route/beat), দোকান (outlet), বাকি (credit), চালান (challan/invoice).
- **Offline-first SR app:** must fully function with no network and sync later.

## Data model (core — MVP)
**Tenancy & auth**
- `Tenant(id, name, …)` — the distributor business.
- `User(id, tenant_id, phone, name, role)` — phone-based login.

**Catalog (per principal)**
- `Principal(id, tenant_id, name, is_active)` — a company the distributor carries. Name unique per tenant (case-insensitive). Never deleted, only deactivated (stock and ledgers reference it).
- `Product(id, tenant_id, principal_id, name, unit, pack_size, …)`.
- `Price(id, product_id, price, valid_from, tier?)` — current + history.

**Parties & territory**
- `Outlet(id, tenant_id, name, owner_name, phone, lat, lng, route_id, credit_limit)`.
- `Route(id, tenant_id, name)` — a beat.
- `RouteAssignment(user_id, route_id)` — SR ↔ routes.

**Stock (per principal)**
- `StockItem(id, tenant_id, principal_id, product_id, qty_on_hand)`.
- `StockMovement(id, tenant_id, principal_id, product_id, qty, type[IN/OUT/RETURN/ADJUST], ref)` — append-only; `qty_on_hand` is derived.

**Orders, delivery, invoice**
- `Order(id, client_uuid, tenant_id, outlet_id, sr_id, status, created_at)` — one SR visit; may span principals.
- `OrderLine(id, order_id, product_id, qty, unit_price, scheme_id?)` — principal comes via the product.
- `Invoice(id, tenant_id, principal_id, outlet_id, order_id, total, status)` — **one per principal** (dues are per principal).
- `InvoiceLine(…)`.

**Ledgers (the wedge — append-only, balances derived)**
- `CompanyLedgerEntry(id, tenant_id, principal_id, type[PURCHASE/PAYMENT/RETURN], amount, ref, date)` — what the distributor owes each principal.
- `OutletLedgerEntry(id, client_uuid, tenant_id, outlet_id, principal_id?, type[INVOICE/COLLECTION/RETURN/ADJUST], amount, ref, date)` — baki. **Aging** is computed from unsettled INVOICE entries.

**Field & location**
- `Visit(id, client_uuid, tenant_id, outlet_id, sr_id, lat, lng, at)` — check-in, geofence-validated server-side.
- `LocationPing(id, tenant_id, sr_id, lat, lng, at)` — for the live map / day trail.

**Schemes & incentives (phase 2 — model the tables now)**
- `Scheme(id, tenant_id, principal_id, type, config_json, valid_from, valid_to)`.
- `Influencer(id, tenant_id, name, type, phone)`, `InfluencerIncentiveEntry(…)`.
- `SRTarget(id, sr_id, period, target)` — commission derived.

## Offline sync design (the hard part — get this right)
**Principle: the SR app writes EVENTS / DOCUMENTS (orders, visits, collections, pings); it never mutates shared balances directly.** Server-side balances (`qty_on_hand`, outlet baki, company dues) are **derived** from append-only entries. This keeps sync safe and almost conflict-free.

- **Client-generated UUIDs** (`client_uuid`) on every offline-created record → server **upserts idempotently** (dedupe by `client_uuid`). Re-sending after a dropped connection never double-posts.
- **Push:** batched POST of new orders / visits / collections / pings with their `client_uuid`s.
- **Pull:** delta sync per table by `updated_at`, **scoped to role** — an SR pulls only his routes, their outlets, those outlets' prices and baki-as-of; the admin pulls the whole tenant.
- **Stock commits at DELIVERY/INVOICE (server-side), not at offline order booking.** Orders are demand; stock is decremented when the admin dispatches. This avoids offline overselling.
- **Pricing:** the SR books against the last-synced price snapshot; the server **re-prices at invoice time** and flags any change. Show the SR an "approx" total while offline.
- **Ledgers are append-only**, so collections and invoices are additive entries → no overwrite conflicts. Aging is derived from open invoice entries.
- **Master-data edits** (outlet details): server-wins / last-write-wins; SRs mostly read these.

## Build roadmap
The phases below say **what**. The **order** is in `docs/BUILD_PLAN.md`: a list of vertical slices, each built end to end (backend, web admin, mobile) before the next starts.

**Phase 0 — Foundations (done):** monorepo (`/backend`, `/mobile`, `/web`); Django + DRF + MySQL; `Tenant` + `User` + phone auth (JWT); multi-tenant base manager; role-based permissions; cPanel/Passenger deploy; seed-data script.

**Phase 1 — MVP (the wedge):** Principals, Products, Prices, Outlets, Routes, RouteAssignment. SR Flutter app (offline): my routes → outlets → book a multi-company order → check in → sync. Admin: receive orders → make per-principal invoice/challan (with Bluetooth thermal print) → record collection. `OutletLedger` (baki) with aging + `CompanyLedger` (dues). **This loop is what beats Sokrio/SalesLead for a multi-company distributor.**

**Phase 2 — Field + money depth:** schemes (buy X get Y, slabs), SR targets/commission, live SR map + geofenced check-ins + day replay, influencer incentives.

**Phase 3 — Modules (toggle per client):** batch/expiry (FEFO), serial/IMEI/warranty, van-sales reconciliation, retailer self-order app, reports/BI, ERP export.

## MVP acceptance (Phase 1 is done when this works end-to-end)
An admin sets up his principals, products, prices, outlets and routes, and assigns an SR to a route. The SR, **fully offline**, opens his route, books an order at a shop covering products from several companies, checks in with GPS, and syncs. The admin turns that order into a **per-company** invoice, prints it, records a **partial cash collection**, and sees the shop's **baki with aging** and **what he owes each company** — all in Bengali.

## How we work (for the coding agent)
- The data model above is the source of truth — propose migrations, don't silently diverge.
- **Build in vertical slices, in the order of `docs/BUILD_PLAN.md`.** A slice is done only when its backend (models, API, permissions, tests), its web admin screens and its Flutter screens all work together and its "done when" demo passes. Don't start the next slice before then, and don't build ahead in one layer.
- One branch / PR per slice. Tick the slice off in `docs/BUILD_PLAN.md` in the same PR.
- New tenant data models subclass `TenantScopedModel`; never query them with `all_tenants` in API views.
- Every web-admin view uses `@management_view` (`apps/webadmin/decorators.py`). Business rules shared by the API and the web admin live in an app's `services.py`, not in a view, serializer or form.
- Each slice adds its Bengali strings: Django `locale/bn/LC_MESSAGES/django.po` (commit the `.mo`), Flutter `mobile/lib/l10n/app_bn.arb` + `app_en.arb`.
- Seed data for testing: one tenant, 2 principals, ~20 products, 10 outlets, 2 routes, 1 SR.
- **Tests on ledger math and sync idempotency are non-negotiable.**
