# Recovery B preparation evidence

Result: **READY FOR CONTROLLED RECOVERY B**, not execution permission. See the
[technical report](../../phase3b-recovery-b.md). The retained exact container, original HOLD,
expired permit and all persistent resources remain unchanged. No DELETE ran.

| Artifact | Meaning |
| --- | --- |
| [result.json](result.json) | Sanitized final dry-run plan/state, capacity and preservation |
| [units.txt](units.txt) | Newly executed complete safe suite, 1232 passed in 5.19s |
| [checks.json](checks.json) | Static, dependency, privacy, historical and Git checks |
| [commands.json](commands.json) | Actual safe command templates, exit codes/durations/output hashes |
| [sources.sha256](sources.sha256) | New controller, gate transport and regression identities |
| [artifacts.sha256](artifacts.sha256) | This public evidence snapshot's hashes |

Full qualification outputs remain private under .local/phase3b-recovery-b/. Authenticated
native observations and exact plans are under .local/phase3b-final/ in new dry-run records.
Old failed-operation, HOLD, permit and remediation originals remain intact. No credential,
signing material, challenge, permit nonce, private fingerprint or private host path is published.
Code pins historical manifest hashes as provenance, not as execution grants.

Positive/negative DELETE execution, receipt signing, grant expiry and unknown-result handling
use synthetic fixtures/fake transports only. The unit fixture rejects live infrastructure
commands/sockets. Actual discovery was read-only. No real intent/resolution file or new grant
was created. A signed future resolution would document retirement only, with bootstrap
authorization false. No original hold is cleared or silently ignored for creation/start.

Pending/unrecognized execution state blocks further attempts. HTTP 204 requires subsequent
native preservation/absence checks; client timeout never proves daemon cancellation. The
controller cannot atomically exclude another trusted Docker administrator's start/stop race.
Independent review/retirement-only permission is required, followed by separate permission
for new PostgreSQL creation/bootstrap. Gate 3, Phase 3B and BK-01 are not complete.
