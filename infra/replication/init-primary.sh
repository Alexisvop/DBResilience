#!/usr/bin/env bash
# Executed by the official entrypoint on an empty primary PGDATA only. Phase 1 roles and
# schema plus a replication-only role. Never enable xtrace: credentials are in the environment.
set -euo pipefail
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv app_password DBR_APP_PASSWORD
\getenv repl_password DBR_REPL_PASSWORD
CREATE ROLE dbresilience_owner NOLOGIN;
CREATE ROLE dbresilience_app LOGIN PASSWORD :'app_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
CREATE ROLE replicator LOGIN REPLICATION PASSWORD :'repl_password'
  NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS;
REVOKE ALL ON DATABASE dbresilience FROM PUBLIC;
GRANT CONNECT ON DATABASE dbresilience TO dbresilience_app;
SQL
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -f /opt/dbresilience/sql/001_schema.sql
