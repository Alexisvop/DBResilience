# Gate 2 provisioning evidence

Scope: actual authorized creation/enrollment of four unused Phase 3 volumes, one bridge and
private credentials. No container/PostgreSQL operation ran. See the
[Gate 2 report](../../phase3b-gate2-report.md). This does not accept Phase 3B or BK-01.

| Artifact | Evidence |
| --- | --- |
| [result.json](result.json) | Sanitized native identities, capacity, preservation, credential/HMAC checks |
| [units-before.txt](units-before.txt) | New complete safe execution: 1023 passed in 3.23s, zero failed/skipped |
| [units-after.txt](units-after.txt) | Separate post-provision execution: 1023 passed in 3.32s, zero failed/skipped |
| [static-checks.json](static-checks.json) | Syntax, JSON, references, dependencies, privacy, preservation and Git checks |
| [commands.json](commands.json) | Sanitized actual command templates, outcomes and native request evidence hashes |
| [artifacts.sha256](artifacts.sha256) | SHA-256 of this evidence snapshot |

Full before/after native metadata, operational command output, source hashes, timings and
the corrected auxiliary log-recording attempt remain private under `.local/phase3b-gate2/`.
The signed enrollment receipt, exact repository/volume enrollment UUIDs and native creation
records remain under `.local/phase3b-final/`. Actual passwords/signing key exist only under
`.local/phase3/`. Private authentication/challenge material and credential fingerprints are
excluded from these public derivatives. The receipt itself is not execution authorization.

Four existing volumes including Oracle, seven existing networks, five images and all three
protected stopped containers retain their inspected metadata. No new financial-row or
byte-for-byte database preservation assertion is made. Unit tests use synthetic observations
and temporary files; actual provisioning is established by independent native inspection.
RPO/RTO, PostgreSQL bootstrap, stanza/check/WAL, backup, BK-01 restore and PITR are
**NOT VERIFIED / NOT RUN**. Original runtime locks remain active; Gate 3 needs separate review
and explicit startup authorization. Historical evidence is preserved unchanged.
