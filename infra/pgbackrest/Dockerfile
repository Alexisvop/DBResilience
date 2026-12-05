# Phase 3 PITR image: PostgreSQL 18.6 + pgBackRest 2.60.0 (Gate 1 verified the same package).
# Build context is the repository root, restricted by .dockerignore.
FROM postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc

# Use the base image's PGDG signing key and APT signature verification; never disable it.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends pgbackrest=2.60.0-1.pgdg12+1 \
    && test "$(pgbackrest version)" = 'pgBackRest 2.60.0' \
    && rm -rf /var/lib/apt/lists/*

COPY infra/pgbackrest/pgbackrest.conf infra/pgbackrest/recovery.conf /etc/pgbackrest/
COPY infra/pgbackrest/postgresql.conf /etc/postgresql/pitr.conf
COPY infra/pgbackrest/pg_hba.conf infra/pgbackrest/pg_ident.conf /etc/postgresql/
COPY infra/pgbackrest/init-pitr.sh /docker-entrypoint-initdb.d/001-init-pitr.sh
COPY sql/001_schema.sql /opt/dbresilience/sql/001_schema.sql

# Named volumes copy this ownership on first mount. The repository and archive belong to the
# postgres OS user; the empty recovery directory is the only approved restore destination.
RUN install -d -o postgres -g postgres -m 0750 /var/lib/pgbackrest /var/lib/pgbackrest/archive \
    && install -d -o postgres -g postgres -m 0700 /var/lib/postgresql/18/recovery \
    && chmod 0644 /etc/pgbackrest/*.conf /etc/postgresql/*.conf \
    && chmod 0755 /docker-entrypoint-initdb.d/001-init-pitr.sh
