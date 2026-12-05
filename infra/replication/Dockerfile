# Phase 4 streaming-replication image: the pinned PostgreSQL 18.6 base plus configuration.
# Build context is the repository root, restricted by .dockerignore.
FROM postgres:18.6-bookworm@sha256:bbf83594798e144bff365a9c191c5d779f181fb3135902064ab8ff11918020fc

COPY infra/replication/postgresql.conf /etc/postgresql/repl.conf
COPY infra/replication/pg_hba.conf /etc/postgresql/pg_hba.conf
COPY infra/replication/init-primary.sh /docker-entrypoint-initdb.d/001-init-primary.sh
COPY infra/replication/standby-entrypoint.sh /usr/local/bin/standby-entrypoint.sh
COPY sql/001_schema.sql /opt/dbresilience/sql/001_schema.sql

RUN chmod 0644 /etc/postgresql/*.conf \
    && chmod 0755 /docker-entrypoint-initdb.d/001-init-primary.sh /usr/local/bin/standby-entrypoint.sh
