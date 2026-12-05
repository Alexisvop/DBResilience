# Documentation map

## Current guides

Start here; these describe the project as it is.

| Topic | Document |
| --- | --- |
| Scope and requirements | [Technical specification](technical-specification.md) |
| Components and labs | [Architecture](architecture.md) |
| Transfers, isolation, idempotency (Phase 1) | [Transaction model](transaction-model.md) |
| WAL and crash consistency (Phase 2) | [WAL and crash recovery](wal-and-crash-recovery.md) |
| Physical backup and PITR (Phase 3) | [Backup and PITR](backup-and-pitr.md) |
| Streaming replication and failover (Phase 4) | [Replication and failover](replication-and-failover.md) |
| Scenario verdicts | [Experiment catalog](experiments.md) and [`results/results.json`](../results/results.json) |
| How it is tested | [Testing](testing.md) |
| Safety controls | [Security and safety](security-and-safety.md) |
| What is not claimed | [Limitations](limitations.md) |
| Setup, CLI and tests for the Phase 1 lab | [Running the Phase 1 lab](local-lab.md) |
| Separate fresh Phase 1 cluster | [Fresh installation](fresh-install.md) |
| Decisions over time | [Engineering log](engineering-log.md) |
| Measured artifacts | [Evidence](evidence/) |

## Historical reports

Checkpoint-scoped records. They are kept unchanged and in place: hashed evidence READMEs
link to these paths, and editing or moving them would break those links. Their status
statements describe their own date, not the current state.

- Phase 1: [report](phase1-report.md), [corrective report](phase1-corrective-report.md),
  [reproducibility report](phase1-reproducibility-report.md), [first-commit review](first-commit-review.md),
  [runtime validation](runtime-validation.md).
- Phase 2: [report](phase2-report.md), [corrective report](phase2-corrective-report.md),
  [audit remediation](phase2-audit-remediation.md), [closure](phase2-closure.md),
  [sustained-load proposal](phase2-sustained-load-proposal.md).
- Phase 3: [architecture and design contracts](phase3-architecture.md), which is still the
  reference for target semantics and the RPO/RTO method, and the
  [retired gated-controller reports](archive/phase3/README.md).
- Documentation and privacy: [documentation review](documentation-review.md).
