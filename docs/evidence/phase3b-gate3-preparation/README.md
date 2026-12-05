# Gate 3 preparation evidence

Scope: authenticated read-only reboot reconciliation and safe bootstrap preparation.
No container, PGDATA initialization, SQL, pgBackRest, backup or restore was executed.
See the [technical report](../../phase3b-gate3-preparation.md) for the exact next gate,
unverified bootstrap behavior and finite-monitoring risks. Human execution approval is absent.

| Artifact | Meaning |
| --- | --- |
| [result.json](result.json) | Actual reconciliation, preservation/capacity and safe-test summary |
| [units.txt](units.txt) | Newly executed complete safe suite: 1111 passed, zero failed/skipped |
| [checks.json](checks.json) | Syntax, references, privacy, dependency and preservation checks |
| [commands.json](commands.json) | Sanitized actual verification commands, exit codes and output hashes |
| [sources.sha256](sources.sha256) | Reviewed bootstrap/reconciliation source identities |
| [artifacts.sha256](artifacts.sha256) | Hashes of this public evidence snapshot |

Full native snapshots, current boot journal, kernel interfaces/routes, signed Gate 2 receipt,
host outputs, plan and verification attempts remain private under .local/phase3b-gate3-reconciliation/
and .local/phase3b-gate3-preparation/. Credentials remain in .local/phase3/ and were not changed.
The supplied nftables screenshot is visual evidence only; no complete parsed ruleset or
network-flow proof is claimed. The historical baseline and prior public manifests are preserved.

Reconciliation was verified against real read-only native observations. Bootstrap success,
SQL authorization, remote mounted-path permissions and monitoring behavior were tested with
synthetic fixtures only. Initial focused fixture failures were fixed; some terminal-only
diagnostics lack independent complete log files. Captured initial full-unit and lint attempts
are retained separately; a preliminary link check ran before this index was written and
correctly failed for its then-missing reference. Final outcomes are separate, not substituted
for those attempts. No failure triggered a Docker mutation or reduced safety threshold.

Private hashes below attest retained bytes, not publisher authenticity or SQL recovery.
Canonical inventory hashes are distinct from on-disk JSON file SHA-256. Secret scanning covers
current plaintext/prefixes and legacy raw secret hashes; encoded forms and Git object history
are outside that check. No private host paths, passwords, signing material or session transcript
are published. Stop for external review; Gate 3 execution needs separate authorization.
