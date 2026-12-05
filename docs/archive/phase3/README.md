# Phase 3 archive: gated controller reports

These reports document the first Phase 3 implementation, from October 2026 to 2026-12-05.
It was a multi-gate controller with signed reservations, HMAC permits, one-use TTY
challenges and Recovery B/C reconciliation. Over several weeks it produced a verified image
(Gate 1), isolated storage (Gate 2) and one initialized primary (Stage C). It never ran
a backup, restore or PITR.

## Why it was retired

The authorization ceremony proved disproportionate to the risk of a local laboratory that
holds only synthetic data. Several incidents came from the control mechanism itself. Stage C
failed SQL readiness because the controller misclassified a normal startup state. Its stop
request was then discarded during initialization, and Recovery C waited weeks on a stop
operation that would never complete. See the [Recovery C closure](phase3b-recovery-c-closure.md).

On 2026-12-05 the controller code was removed from the working tree. It is preserved in Git
history and in the tag `phase3-gated-controller` (commit `fd66662`). Phase 3 continues with
a simpler controller in a new Compose project, `dbresilience_pitr`. That controller keeps
the specification's safety requirements:

- verified project, labels and volumes;
- separate storage;
- empty restore targets;
- no backup deletion;
- dry-run by default and operator confirmation before destructive steps.

It drops signed permits and TTY challenges. The Stage C volumes
(`dbresilience_phase3_pitr_*`) are retained untouched as evidence; the Stage C container,
network and image `dbresilience-phase3` were removed on 2026-12-05.

## Reports (chronological)

| Report | Scope |
| --- | --- |
| [3A report](phase3a-report.md), [3A remediation](phase3a-remediation.md) | Architecture, planners, simulated safety tests |
| [Runtime preparation](phase3b-runtime-preparation.md) | Read-only runtime inspection |
| [Gate 1](phase3b-gate1-report.md) | PostgreSQL 18.6 + pgBackRest 2.60.0 image build |
| [Provisioning](phase3b-provisioning.md), [Gate 2](phase3b-gate2-report.md) | Four labeled volumes and dedicated network |
| [Gate 3 preflight](phase3b-gate3-preflight.md), [preparation](phase3b-gate3-preparation.md), [first attempt](phase3b-gate3-report.md) | First primary creation (never started) |
| [Mount remediation](phase3b-mount-remediation.md) | Mount serialization correction |
| [Recovery B](phase3b-recovery-b.md), [execution](phase3b-recovery-b-execution.md), [reboot](phase3b-recovery-b-reboot.md) | Retirement of the never-started container |
| [Post-recovery bootstrap](phase3b-post-recovery-bootstrap.md) | Transition preparation |
| [Stage C](phase3b-gate3-stage-c-report.md) | Real initdb/start; readiness failed |
| [Recovery C](phase3b-recovery-c.md), [closure](phase3b-recovery-c-closure.md) | Unknown shutdown, resolved by the 2026-10-29 host poweroff |

## Evidence links

Each report's public evidence remains in `docs/evidence/phase3a*` and
`docs/evidence/phase3b-*`. The `README.md` files there are hashed by their own
`artifacts.sha256` manifests. To keep those manifests verifiable, they were not edited, so
their links back to a report still use the report's original location (`docs/<report>.md`).
Look up the report here instead.
