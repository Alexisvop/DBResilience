# Phase 2 runtime closure evidence

These are explicitly identified **sanitized derivatives**, not raw execution captures.
Validation: 2026-10-26 UTC; executed commit `52e7cf985fda7a1da9737cce721743adbd25d98b`.
See the [closure report](../../phase2-closure.md) and [runtime guide](../../runtime-validation.md).

- [summary.json](summary.json): whitelisted actual SQL/IPC/helper measurements, resource
  identities, snapshot hashes, integrity and separately labeled prior evidence.
- [unit-output.txt](unit-output.txt): actual complete new 385-pass pytest stdout, sanitized
  for known credentials and personal paths. Counts, duration and exit interpretation are unchanged.
- [provenance.json](provenance.json): private source paths and raw/public hashes for both
  derivatives. Private originals remain ignored with restrictive permissions.
- `public-files.sha256`: historical 399-entry closure snapshot published at
  `3808f786dd3f790e74ede5bd6e869cf9c7e0ab93`, excluding only itself. It remains unchanged.
  The [audit-remediation manifest](../phase2-audit-remediation/README.md) covers the current
  public selection. Never interpret later source edits as corruption of a historical snapshot.

Raw run: `.local/phase2-runtime-validation/runtime-probes-76e4d80bdb6144608a8395231cd4697a/`.
Private startup, snapshots, command/exit records, preservation, safe checks and release audit:
`.local/phase2-runtime-validation/post-reboot-20261026T025436Z-edd997c915e444f3aa49cf506464f973/`.
These paths name ignored evidence, not credentials or a published private receipt. Independent
auditors need approved local access for full raw verification. No raw file was overwritten.

The five-entry raw run manifest was verified. Result SHA-256:
`aa4e1d2fc9f5556d5b26dcd3d96320834a7797ac93959677bd820228ac65aa9e`.
Provenance hashes identify transformations; they do not constitute independent authentication
of the machine or replace external technical review. Raw helper signal syscalls were not traced.
The -9 exit and reviewed ownership/cleanup path support the stated helper termination result.

From the project root, read-only public verification:

```bash
sha256sum --check docs/evidence/phase2-audit-remediation/public-files.sha256
sha256sum --check docs/evidence/sanitized/derivatives.sha256
```

No server SIGKILL, integration reset, CR-02/CR-LOAD repeat or Phase 3 operation ran here.
