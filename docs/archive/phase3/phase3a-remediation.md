# Phase 3A safety remediation

Scope: A3-01 through A3-05 on Fase_3, starting at
`bb9bbac6f15192e90d7a3c1e45b64488873a1e38`. The approved merged baseline is
`4d278e6cd3b76d6f8c1c34e0a744cbf2ebff069f`; local main is not changed.
This correction package is for external review. It does not implement or authorize Phase 3B.
Physical backup, continuous archiving and BK-01/PITR-01/PITR-02 remain **NOT VERIFIED**.

## Corrected findings

| Finding | Correction | Regression coverage |
| --- | --- | --- |
| A3-01 | Nonblocking/no-follow credential opening through pinned parent descriptors; regular file, owner, 0600 and one link required. Parent/file bindings and file metadata rechecked around a bounded read. ExitStack closes descriptors. | FIFO without a writer, symlink/directory/hardlink, parent modes/symlinks/rebinding, ownership, secret format, cleanup and sanitized I/O errors |
| A3-02 | A shared repository number fixes commands and native-info validation to repo 1. The selected repo must be unique and healthy, and backup/database references must agree. | Repo 2, absent/duplicate/malformed keys, status/types/references, stanza/cluster/completeness failures and valid repo 1 |
| A3-03 | Consume argv once into an immutable tuple and execute that tuple. Read at most three words for the two-word allowlist. Reject malformed collections/elements. | Both approved probes, generators, changing iterables, extra words, infinite repeated words and iterator errors; mocked runner |
| A3-04 | Final PGDATA must have exactly 0700 or 0750; ancestor ownership/no-group/other-write checks remain separate. | Valid, public, group-writable and special-bit modes; ownership and nonempty target |
| A3-05 | Actual int timeline in 1 through 4294967295, excluding bool. | 0, 1, maximum, overflow, -1, True, False, None and string |

The schema assumptions follow the pinned
[pgBackRest 2.60.0 info implementation](https://github.com/pgbackrest/pgbackrest/blob/release/2.60.0/src/command/info/info.c):
stanza.repo[].key/status.code, backup[].database.id/repo-key, and
stanza.db[].id/repo-key/system-id/version. system-id is a JSON number; version is a string.
Fixtures are synthetic subsets, not real pgBackRest output. No native repository UUID field
is invented. The separate local repository receipt still needs runtime authentication.

Credential traversal is anchored at the trusted project working directory, then .local and
phase3. It creates no directories. O_NONBLOCK prevents the FIFO wait; O_NOFOLLOW is used where
supported. Only a validated regular file is read, at most 66 bytes: 64 lowercase hexadecimal
characters, optional newline and overflow detection. Tests use fake credentials exclusively.
These checks bound traversal/components and read size; they cannot impose a kernel I/O
deadline on an unavailable remote filesystem or defeat a hostile same-user/host administrator.

Numeric timeline validation does not prove ancestry, target reachability or WAL continuity.
Actual history-file and target-range validation belongs to the future reviewed runtime
adapter. RPO/RTO calculations and all execution locks are unchanged.

## Actual safe verification

The complete safe suite executed **689 tests: all passed in 2.36s**, with no failures or
skips. It contains the previous 593 cases plus **96 new remediation cases**. The new subset
passed independently in 0.19s before the full run and is not counted twice. Ruff lint passed;
format check accepted 54 Python files. Final static checks and provenance are indexed in the
[remediation evidence](../../evidence/phase3a-remediation/README.md).

The FIFO test checks nonblocking flags before the syscall, so a regression fails before
opening a blocking FIFO. Ownership failures require no chown. Subprocesses are mocked; no
actual pgBackRest executable, repository, PostgreSQL instance or SQL is used. Earlier 3A
evidence is retained unchanged and does not acquire new runtime qualification.

## Storage capacity scenarios

Initial remediation inspection measured **13467856896 available bytes**, approximately
12.54 GiB, on shared workspace/Docker/containerd device `/dev/nvme0n1p5`, ext4.
[Final checks](../../evidence/phase3a-remediation/checks.json) retain the final measurement.
Free bytes are observations, not reserved capacity. No Docker storage is modified.

### Conservative scenario

Keep the independent audit's **15 GiB estimate**: 11 GiB work space plus 4 GiB operational
margin, allowing two full backups and approximately one hour of bounded activity. No actual
build/backup measurement justifies reducing it. Current capacity does not meet this scenario.

### Minimal bounded experiment proposal

This is a planning estimate for one tiny synthetic primary, one verified full backup and one
independent recovery. It is neither implemented nor authorized here. Proposed prerequisites:

- Logical synthetic data at most 16 MiB and 10000 transfers; physical data excluding pg_wal
  at most 256 MiB. Confirm physical size explicitly rather than inferring it from row counts.
- Maximum 20 minutes from bootstrap to recovered integrity validation; exactly one full backup.
- Backup files including copied WAL at most 512 MiB; assume no compression savings.
- With default 16 MiB WAL segments, archive_timeout=60s can close about 320 MiB in 20 minutes
  of activity, before initialization, backup/check switches, checkpoints and higher write load.
  **A duration limit is not a guaranteed WAL storage bound.** max_wal_size is not a hard cap.

| Space allocation | GiB |
| --- | ---: |
| Incremental image/build and APT temporary files | 2.000 |
| Primary data excluding WAL | 0.250 |
| Primary pg_wal | 1.500 |
| One full backup including copied WAL | 0.500 |
| Archived WAL without assumed compression | 0.500 |
| Repository metadata | 0.125 |
| Recovery data and replay WAL | 1.500 |
| Restore temporary files | 0.500 |
| Evidence | 0.125 |
| Work-space subtotal | **7.000** |
| Minimum operational free-space reserve | **3.000** |
| Proposed minimum admission headroom | **10.000** |

At 12.54 GiB free, this could fit arithmetically, leaving approximately 5.54 GiB after the
estimated work. Nothing reserves it against other processes. Image/package, physical backup
and restored sizes remain unmeasured. Exceeding a budget invalidates the proposal, rather
than permitting truncation, expiration of historical evidence or deletion of required WAL.

The future monitor must sample filesystem free bytes, pg_wal, raw-equivalent archive size,
LSN-derived WAL production, archiver errors and dataset/backup sizes at least once per second
and before every operation. Proposed thresholds:

| Signal | Warning | Abort new work |
| --- | --- | --- |
| Free bytes | At or below 4 GiB | At or below 3 GiB |
| Primary pg_wal | At or above 768 MiB | At or above 1 GiB |
| Archive raw-equivalent size or generated WAL | At or above 384 MiB | At or above 448 MiB |
| Dataset / backup files | Approaching 256 / 512 MiB | At or above its budget |
| Duration | Approaching 20 minutes | At 20 minutes |
| Archive failures or missed monitoring samples | Immediate investigation | Fail closed; no new workload/restore |

Sampling and buffers cannot prevent every burst or unrelated disk consumer. Before runtime
authorization, review bounded cancellation of owned operations, halting synthetic submissions
and, if separately approved, graceful shutdown of only the new Phase 3 primary when WAL keeps
accumulating. No monitor, cancellation or shutdown controller is implemented here. Preserve
partial backups/restores, logs and resources. Cleanup, retry, expiration or deletion requires
separate, resource-specific approval. No protected laboratory may be altered as an abort action.

**Runtime remains BLOCKED** until actual sizing, enforceable bounds, monitoring/abort behavior,
immutable enrollment and external technical review supply the missing evidence. The smaller
estimate is a proposed alternative, not an exception to the execution lock or permission for 3B.

## Preservation and next review

Infrastructure, the entrypoint lock, CLI execution lock and Phase 1/2 implementation remain
unchanged. The shared unit isolation policy is unchanged; only the Phase 3 native-info fixture
gains its documented repository entry. Private originals are under ignored
.local/phase3-remediation/. Public artifacts are sanitized check derivatives with hashes,
not session transcripts. No real private credential is read by the remediation checks.

No image build/pull, volume creation, PostgreSQL lifecycle operation, real archive/backup/
restore, destructive SQL, WAL deletion, SIGKILL or Phase 3B/4/5 implementation is performed.
No Git staging, commit, push, branch switch, merge or PR is performed. Independent technical
review of this diff, the new regressions and the capacity plan remains required at this checkpoint.
