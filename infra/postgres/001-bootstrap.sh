#!/usr/bin/env bash
# Sourced by the official entrypoint. Never enable xtrace: credentials are in the environment.
set -euo pipefail
export PGPASSWORD="$POSTGRES_PASSWORD"
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password DBR_APP_PASSWORD
CREATE ROLE dbresilience_owner NOLOGIN;
CREATE ROLE dbresilience_app LOGIN PASSWORD :'app_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
REVOKE ALL ON DATABASE dbresilience FROM PUBLIC;
GRANT CONNECT ON DATABASE dbresilience TO dbresilience_app;
CREATE DATABASE dbresilience_test OWNER dbresilience_owner;
REVOKE ALL ON DATABASE dbresilience_test FROM PUBLIC;
GRANT CONNECT ON DATABASE dbresilience_test TO dbresilience_app;
SQL
for database in dbresilience dbresilience_test; do
    psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$database" \
      -f /opt/dbresilience/sql/001_schema.sql
done
