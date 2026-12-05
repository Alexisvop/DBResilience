# Phase 3B Gate 1 evidence

Scope: one authorized image build and seven non-operational ephemeral inspections.
No database was initialized or started. BK-01/PITR-01/PITR-02 and real recovery remain
**NOT VERIFIED**. Operational runtime remains locked.

- [Admission](admission.json): gates A–L PASS, seven-file context, full 15 GiB future budget plus 3 GiB build peak allowance.
- [Build command](build-command.json), [complete normalized build log](build.log) and [result/samples](build-result.json): one build, exit 0, 8.002828079999745s.
- [Image metadata](image.json), [package provenance](package-provenance.json) and [validation](validation-result.json): actual versions, authenticated hashes and immutable identity.
- [Preservation](preservation.json): original stopped containers, volumes, networks and images retained; no financial query.
- [Complete new unit run](unit-output.txt): 923 passed, zero failed/skipped, 1.51s.
- [Ruff lint](ruff-check.txt), [Python format](ruff-format.txt) and [final static checks](checks.json).
- [Planner refusal](planner-refusal.json) and [entrypoint refusal](entrypoint-refusal.txt): expected exits 2 and 78.
- [Before filesystem capacity](storage-before.txt), [final capacity](storage-after.txt), [Docker before](docker-df-before.txt), [Docker after detail](docker-df-after.txt) and [final summary](docker-summary-after.txt).
- [Exact recorded commands](commands.json), [file inventory](files.txt), [source hashes](sources.sha256) and [artifact hashes](artifacts.sha256).

Private originals, selected public-image files, signed metadata, package archive, original
inventories, probe inspect results and audit helpers are under
.local/phase3b-gate1/run-2c23ee01435949738b4dbd3be9bb3d93/ (directory 0700, files 0600).
The untouched master specification and historical reports/evidence are checked against the
starting tracked-file hash inventory. No real private credential was read.

Public copies are sanitized derivatives. Terminal CR/CRLF and trailing whitespace are
normalized without omitting build-log events. Ledger output hashes refer to private originals;
artifact hashes refer to these reviewed public copies. Initial Git/host preflight outputs were
retained from tool captures; source/skill reads are identified separately rather than given
invented captured outputs. No prompt or conversation transcript is included.

Early read-only helpers encountered optional image fields, an absent xz index and a small-layer
account update. Their original sources/diagnostics are retained privately; corrected reads
succeeded. No build/probe retry or Dockerfile edit occurred. No host package or keyring was
changed. GPG operations used an isolated private metadata keyring only.

The tmpfs used by probes is read only, has no host source and creates no Docker volume.
Every probe's Docker configuration, volume inventory and removal were checked. The image's
official default entrypoint remains; Compose/CLI locks were not made operational.
Observed storage is transient; one-second samples do not prove a continuous peak or reserve
space against other host processes. Shared image/build layers must not be added twice.

See the [Gate 1 report](../../phase3b-gate1-report.md) for limits and the next authorization gate.
