# Gate 3 mount serialization remediation evidence

Scope: narrow validation correction, safe regressions and actual read-only inspections.
See the [technical report](../../phase3b-mount-remediation.md) for root cause and proposed
resolution alternatives. The retained container and original HOLD/expired permit remain;
there was no Docker mutation or bootstrap retry.

| Artifact | Evidence |
| --- | --- |
| [result.json](result.json) | Sanitized native before/after validation and preservation/capacity |
| [units.txt](units.txt) | Newly executed full safe suite, 1174 passed in 5.05s |
| [checks.json](checks.json) | Syntax, JSON, links, dependencies, privacy and preservation checks |
| [commands.json](commands.json) | Actual safe command templates, outcomes and output hashes |
| [sources.sha256](sources.sha256) | Corrected guard and regression source identities |
| [artifacts.sha256](artifacts.sha256) | This public evidence snapshot's hashes |

Original native metadata, source hashes and private control-file fingerprints are retained
under .local/phase3b-gate3-mount-remediation/. Existing operation records remain intact under
.local/phase3b-final/ and .local/phase3b-gate3-execution/. No credential, signing material,
permit nonce, approval challenge or private host path is published. Tests use temporary files,
synthetic observations and fake transports; native read-only checks are recorded separately.

The original HOLD hash is verified against its historical manifest. The permit's format,
identity, expiry, permissions and current-session unchanged hash are verified; no original
permit creation hash exists for historical comparison. Zero native volume size and absence
of any start do not prove live mounted permissions or byte-for-byte database preservation.

Correction does not authorize execution. Both resolution alternatives require a new reviewed
plan, narrow explicit authorization and new one-use grant. No generic resume/delete path or
HOLD bypass was implemented. PostgreSQL startup/initdb/SQL, live WAL, backup/restore, PITR
and RPO/RTO remain NOT RUN / NOT VERIFIED. Stop for independent review.
