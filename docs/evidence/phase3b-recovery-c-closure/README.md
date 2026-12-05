# Recovery C closure evidence

Read-only observations from 2026-12-05 UTC; see the [report](../../archive/phase3/phase3b-recovery-c-closure.md).
The Stage C primary exited cleanly (exit 0) on 2026-10-29 05:58:15 UTC after a host poweroff
made the Docker daemon send SIGINT. Authenticated SQL readiness remains NOT VERIFIED.

- [Container state (docker inspect fields)](container-state.json)
- [Final server shutdown log excerpt](final-shutdown-log.txt)
- [gitleaks summary and real-value cross-check](gitleaks-summary.json)
- [Unit suite result](units.txt)

The host journal was read locally to identify the poweroff; it is not published because it
contains host identifiers. No credential, hostname or private path is included here.
