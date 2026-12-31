#!/bin/sh
set -eu
database_url="${SPRING_DATASOURCE_URL:-${CATALOG_DATABASE_URL:-jdbc:postgresql://catalog-postgres:5432/catalog_db?currentSchema=catalog}}"
case "$database_url" in jdbc:postgresql://*) ;; *) echo "Catalog requires PostgreSQL" >&2; exit 1 ;; esac
export SPRING_DATASOURCE_URL="$database_url"
if [ -n "${CATALOG_DATABASE_PASSWORD_FILE:-}" ]; then
    CATALOG_DATABASE_PASSWORD="$(cat "$CATALOG_DATABASE_PASSWORD_FILE")"
    export CATALOG_DATABASE_PASSWORD
fi
exec "$@"
