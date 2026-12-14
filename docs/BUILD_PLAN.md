# Build plan: vertical slices

We build **one feature at a time, end to end**: backend (models, API, permissions, tests), then the **web admin** screens (Django + HTMX), then the **Flutter** screens, then a short demo. Only then do we start the next slice. Each slice leaves the product usable, and each one is a branch + PR that ticks its box here.

- **Web admin** = the owner/admin office screens (setup, inbox, invoices, ledgers).
- **Mobile** = the Flutter app (SR in the field, and later the owner's phone panel).
- "—" means that layer has nothing to do in this slice.

## Phase 0: Foundations

- [x] **S0 · Foundations.** Backend: tenant, phone login, JWT, roles, tenant-scoped base model, Bengali i18n, paisa money helpers, cPanel deploy, CI on MySQL. Web: —. Mobile: —.

## Phase 1: MVP (the wedge)

- [x] **S1 · Login and role home (লগইন)**: built and tested. Still to do: try it on a real Android phone against the cPanel deployment.
  - Backend: session login for the web admin, which also sets the tenant context; staff (SR) management API is already there.
  - Web: Bengali login page, the admin layout (menu, header with the distributor name), staff list and add/deactivate SR.
  - Mobile: Flutter project, Bengali/English i18n, login screen, secure token storage with auto-refresh, routing by role to an SR home or owner home.
  - Done when: the owner logs in on the web and adds an SR, and that SR logs into the app and lands on the SR home, in Bengali.

- [x] **S2 · Companies (কোম্পানি / principals)**: done. A company is never deleted (ledgers will point at it), only deactivated.
  - Backend: `Principal` model + CRUD API (management only).
  - Web: company list, add/edit.
  - Mobile: —.
  - Done when: the owner adds 2 companies.

- [ ] **S3 · Products and prices (পণ্য ও দাম)**
  - Backend: `Product` (per company, unit, pack size), `Price` with history (`valid_from`), a "current price" lookup, amounts in paisa.
  - Web: product list filtered by company, add/edit, set a new price with the history visible.
  - Mobile: —.
  - Done when: 20 products across 2 companies have prices, and changing a price keeps the old one in history.

- [ ] **S4 · Routes and shops (রুট ও দোকান)**
  - Backend: `Route`, `Outlet` (owner, phone, location, credit limit), `RouteAssignment`.
  - Web: routes, shops per route, and assigning an SR to a route.
  - Mobile: —.
  - Done when: 10 shops on 2 routes, with the SR assigned to one route.

- [ ] **S5 · SR offline catalogue: pull sync (অফলাইন তথ্য)**
  - Backend: `/api/sync/pull/` delta by `updated_at`, scoped by role (the SR gets only their routes and those shops). Tests prove an SR never receives another route's shops or another tenant's data.
  - Web: last sync time per SR on the staff page.
  - Mobile: Drift database, pull-sync engine, My routes → shops → shop detail, and products by company. All of it works in airplane mode.
  - Done when: the SR syncs once, goes offline, and can still browse routes, shops and products.

- [ ] **S6 · Offline order booking: push sync (অর্ডার)**
  - Backend: `Order` and `OrderLine` with `client_uuid`, and an idempotent `/api/sync/push/`. Tests prove a re-sent batch never doubles an order.
  - Web: orders inbox, with each order's lines grouped by company.
  - Mobile: a cart grouped by company with an approximate total, saved offline in an outbox, pushed when online, with a per-order sync status.
  - Done when: the SR books an order covering 2 companies while offline and syncs twice, and exactly one order appears in the admin inbox.

- [ ] **S7 · GPS check-in (চেক-ইন)**
  - Backend: `Visit` with `client_uuid`. The server checks the geofence against the shop's location and flags check-ins that are too far away.
  - Web: visits per SR per day, with flagged ones highlighted.
  - Mobile: a check-in button that records GPS and queues offline. If a shop has no location yet, the SR can capture it.
  - Done when: a check-in at the shop shows up in the admin, and one made far away is flagged.

- [ ] **S8 · Stock received from companies (স্টক গ্রহণ)**
  - Backend: append-only `StockMovement` (IN), stock on hand derived per company, `CompanyLedgerEntry` PURCHASE.
  - Web: a "receive goods" form (company, products, qty, cost) and a stock view per company.
  - Mobile: —.
  - Done when: after receiving goods from company A, stock shows per product and the amount owed to A goes up.

- [ ] **S9 · Per-company invoice / challan (চালান)**
  - Backend: an order becomes **one invoice per company**. Items are re-priced at invoice time, with changes flagged. Stock goes OUT, and the outlet ledger gets an INVOICE entry. Tests cover the ledger math.
  - Web: "make invoices" from an order, an invoice view, and printable A4 and 80 mm pages.
  - Mobile: the SR sees the final price of their order after sync.
  - Done when: an order covering 2 companies produces 2 invoices, stock drops, price changes are flagged, and the invoices print from the browser.

- [ ] **S10 · Bluetooth thermal printing (থার্মাল প্রিন্ট)**
  - Backend: a print-payload endpoint for an invoice.
  - Web: —.
  - Mobile: a delivery/owner panel listing today's invoices, printing the challan on a 58/80 mm Bluetooth printer. Bengali text is printed as an image.
  - Done when: a Bengali challan prints from the phone.

- [ ] **S11 · Collections and baki with aging (বাকি ও আদায়)**
  - Backend: an outlet ledger COLLECTION entry (with `client_uuid`), allocation to the oldest open invoices, aging buckets (0–7 / 8–15 / 16–30 / 30+ days), and a credit-limit check. Tests on allocation and aging are required.
  - Web: record a collection, a shop's baki statement, and an aging report across shops.
  - Mobile: collect cash at the shop offline, baki as of the last sync on the shop screen, and a warning while booking over the credit limit.
  - Done when: after a partial cash collection, baki and aging are correct on the web and in the app after sync.

- [ ] **S12 · What we owe each company (কোম্পানির দেনা)**
  - Backend: `CompanyLedgerEntry` PAYMENT/RETURN and a balance per company.
  - Web: record a payment to a company, and a dues statement per company.
  - Mobile: dues summary on the owner home.
  - Done when: the owner sees exactly what he owes each company.

- [ ] **S13 · Owner dashboard and MVP acceptance (ড্যাশবোর্ড)**
  - Backend: summary endpoint (today's orders, collections, total baki, dues per company).
  - Web: dashboard home.
  - Mobile: owner home with the same numbers.
  - Done when: the MVP acceptance in CLAUDE.md runs end to end in Bengali on the cPanel deployment.

## Phase 2: Field and money depth

- [ ] **S14 · Returns and adjustments.** Shop returns (stock RETURN plus an outlet ledger RETURN), returns to the company, and stock adjustments.
- [ ] **S15 · Schemes.** Buy X get Y, and slab discounts per company, applied in booking and invoicing.
- [ ] **S16 · SR targets and commission.** Targets per period, with achievement and commission derived.
- [ ] **S17 · Live SR map and day replay.** Location pings, a map that refreshes by polling (shared hosting has no websockets), and a day trail.
- [ ] **S18 · Influencer incentives.** Mistri / painter / electrician payouts.

## Phase 3: Modules (toggle per client)

Batch/expiry (FEFO) · serial/IMEI/warranty · van-sales reconciliation · retailer self-order app · reports/BI · ERP export. Each is planned as its own slice when we get there.
