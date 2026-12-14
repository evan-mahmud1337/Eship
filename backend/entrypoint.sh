#!/bin/sh
set -e
# Apply migrations on start (single API container). Move to a release step if you scale out.
if [ "${RUN_MIGRATIONS:-1}" = "1" ]; then
    python manage.py migrate --noinput
fi
exec "$@"
