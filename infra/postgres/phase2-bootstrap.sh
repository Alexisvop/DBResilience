#!/usr/bin/env bash
# Only sourced by initdb on a fresh, independently labeled Phase 2 volume.
set -euo pipefail
[[ "$DBR_PROJECT" == dbresilience_phase2_crash ]]
source /opt/dbresilience/001-bootstrap.sh
for database in dbresilience dbresilience_test; do
    psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$database" <<'SQL'
BEGIN;
ALTER TABLE lab.lab_metadata DROP CONSTRAINT lab_metadata_phase_check;
UPDATE lab.lab_metadata SET phase = 2 WHERE project = 'dbresilience_phase2_crash';
ALTER TABLE lab.lab_metadata ADD CONSTRAINT lab_metadata_phase_check CHECK (phase = 2);
COMMIT;
SQL
done
