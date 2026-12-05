#!/usr/bin/env bash
# Standby entrypoint (runs as postgres). On an empty volume only: take a base backup from the
# primary over the replication role, then configure streaming with a physical slot. It never
# runs initdb, and it refuses a non-empty directory that is not a cluster.
# Never enable xtrace: the replication password is in the environment.
set -euo pipefail
PGDATA=/var/lib/postgresql/18/docker
PASSFILE=/var/lib/postgresql/.pgpass
if [ ! -s "$PGDATA/PG_VERSION" ]; then
  if [ -d "$PGDATA" ] && [ -n "$(ls -A "$PGDATA")" ]; then
    echo "standby: refusing non-empty PGDATA without PG_VERSION" >&2
    exit 1
  fi
  : "${DBR_REPL_PASSWORD:?standby: DBR_REPL_PASSWORD is required}"
  umask 077
  printf 'primary:5432:replication:replicator:%s\n' "$DBR_REPL_PASSWORD" > "$PASSFILE"
  mkdir -p "$PGDATA"
  chmod 0700 "$PGDATA"
  PGPASSFILE="$PASSFILE" pg_basebackup --host=primary --port=5432 --username=replicator \
    --no-password --pgdata="$PGDATA" --wal-method=stream --checkpoint=fast \
    --create-slot --slot=standby1
  # Password stays in the 0600 passfile, never in postgresql.auto.conf.
  cat >> "$PGDATA/postgresql.auto.conf" <<CONF
primary_conninfo = 'host=primary port=5432 user=replicator passfile=$PASSFILE application_name=standby1'
primary_slot_name = 'standby1'
CONF
  touch "$PGDATA/standby.signal"
  echo "standby: base backup complete; starting as a streaming standby"
fi
unset DBR_REPL_PASSWORD
exec postgres -c config_file=/etc/postgresql/repl.conf
