# Gate 3 controlled-attempt evidence

Result: **BLOCKED before PostgreSQL start**. See the [technical report](../../phase3b-gate3-report.md).
One exact container was created and retained. The mount contract refused omitted false keys.
No initdb, SQL, WAL, monitor window, backup or restore ran; no stop signal was necessary.

| Artifact | Scope |
| --- | --- |
| [result.json](result.json) | Sanitized preflight, real creation/refusal, final state and capacity |
| [units-before.txt](units-before.txt) | Reviewed pre-execution suite, 1127 passed in 4.70s |
| [units-after.txt](units-after.txt) | Post-refusal suite, 1128 passed in 4.88s |
| [checks.json](checks.json) | Static, historical-preservation and privacy outcomes |
| [commands.json](commands.json) | Actual safe checks and sanitized operational request/command outcomes |
| [artifacts.sha256](artifacts.sha256) | Hashes of these public evidence files |

Complete native snapshots, current source hashes, controller console, HMAC-bound Gate 2
references, consumed approval/creation evidence, mount diagnostics and durable HOLD remain
private under .local/phase3b-gate3-execution/ and .local/phase3b-final/. The private permit
and credentials remain in .local/phase3/, excluded from Git. No challenge, password, signing
material or private host path is copied here. No AI conversation/session transcript is included.

New CPU/process/shutdown/log tests use synthetic data and fake transports. Their passing
status is not live PostgreSQL verification. The omitted-false test reproduces the current
safe refusal; it does not fix the interoperability blocker. Initial lint failures and a
preflight approval timeout remain attributed separately. Only one Docker creation occurred;
there was no operational retry, start, SIGKILL, cleanup, new volume/network, image build/pull
or modification of historical laboratories. Old reports/evidence are unchanged.

The created-state ExitCode=0 is a default field, not successful PostgreSQL termination.
Required external review must address the serialization contract and the retained never-started
container before any new execution permission. Gate 3, Phase 3B and BK-01 remain incomplete.
