# web/: admin web

The distributor's office screens are built as **Django templates + HTMX** inside the backend, so they deploy with the API as one cPanel Python app with no Node build step. This folder holds only notes. If a separate SPA is ever wanted, it would live here and call the same `/api/`.

The per-feature screens are listed in [docs/BUILD_PLAN.md](../docs/BUILD_PLAN.md).
