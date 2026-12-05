# Corrective command inventory

These are actual argv and outputs, with structured redactions explicitly identified in each
metadata record. Placeholders must be replaced with reviewed local equivalents before use.
Exact private argv are retained beside private output; never publish those private records.
All safe tests deny real database/infrastructure access. No integration/crash command was run.

## unit-existing-3d5d1702-9bdf-4744-b563-29431d419d36

UTC: 2026-10-25T07:14:37.390393+00:00 to 2026-10-25T07:14:39.014112+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-existing-3d5d1702-9bdf-4744-b563-29431d419d36/command.json), [complete sanitized output](commands/unit-existing-3d5d1702-9bdf-4744-b563-29431d419d36/output.txt).

## unit-regressions-first-53074c21-d22e-48dc-9237-bb656c7f3f82

UTC: 2026-10-25T07:21:51.830014+00:00 to 2026-10-25T07:21:54.016657+00:00; exit: **1**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-regressions-first-53074c21-d22e-48dc-9237-bb656c7f3f82/command.json), [complete sanitized output](commands/unit-regressions-first-53074c21-d22e-48dc-9237-bb656c7f3f82/output.txt).

## unit-regressions-second-95a6e062-06dd-46bc-a9f3-d19893c31805

UTC: 2026-10-25T07:23:17.120071+00:00 to 2026-10-25T07:23:19.234565+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-regressions-second-95a6e062-06dd-46bc-a9f3-d19893c31805/command.json), [complete sanitized output](commands/unit-regressions-second-95a6e062-06dd-46bc-a9f3-d19893c31805/output.txt).

## unit-regressions-third-bd2a2b47-10f2-468c-a240-bedfa79cfea2

UTC: 2026-10-25T07:27:40.969231+00:00 to 2026-10-25T07:27:43.088158+00:00; exit: **1**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-regressions-third-bd2a2b47-10f2-468c-a240-bedfa79cfea2/command.json), [complete sanitized output](commands/unit-regressions-third-bd2a2b47-10f2-468c-a240-bedfa79cfea2/output.txt).

## unit-regressions-fourth-6adb54e1-4cb0-4fe7-84b2-70828f97a729

UTC: 2026-10-25T07:29:31.833994+00:00 to 2026-10-25T07:29:33.833762+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-regressions-fourth-6adb54e1-4cb0-4fe7-84b2-70828f97a729/command.json), [complete sanitized output](commands/unit-regressions-fourth-6adb54e1-4cb0-4fe7-84b2-70828f97a729/output.txt).

## unit-final-f57622c3-9ec5-4db1-adb1-07525741f389

UTC: 2026-10-25T07:33:09.539079+00:00 to 2026-10-25T07:33:11.492621+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-final-f57622c3-9ec5-4db1-adb1-07525741f389/command.json), [complete sanitized output](commands/unit-final-f57622c3-9ec5-4db1-adb1-07525741f389/output.txt).

## shell-final-265a3c39-624e-4011-9a6a-1f9a5f236e45

UTC: 2026-10-25T07:36:36.489047+00:00 to 2026-10-25T07:36:36.493007+00:00; exit: **0**.

```text
bash -n infra/postgres/phase2-bootstrap.sh
```

[Metadata](commands/shell-final-265a3c39-624e-4011-9a6a-1f9a5f236e45/command.json), [complete sanitized output](commands/shell-final-265a3c39-624e-4011-9a6a-1f9a5f236e45/output.txt).

## format-final-606f7102-6c89-4f95-99c9-ac1b0c5b6731

UTC: 2026-10-25T07:36:36.500940+00:00 to 2026-10-25T07:36:36.515969+00:00; exit: **0**.

```text
.venv/bin/ruff format --check src scripts tests
```

[Metadata](commands/format-final-606f7102-6c89-4f95-99c9-ac1b0c5b6731/command.json), [complete sanitized output](commands/format-final-606f7102-6c89-4f95-99c9-ac1b0c5b6731/output.txt).

## lint-final-2e9fdffa-3aef-439c-91ea-423f5131cc6d

UTC: 2026-10-25T07:36:36.548274+00:00 to 2026-10-25T07:36:36.562674+00:00; exit: **0**.

```text
.venv/bin/ruff check src scripts tests
```

[Metadata](commands/lint-final-2e9fdffa-3aef-439c-91ea-423f5131cc6d/command.json), [complete sanitized output](commands/lint-final-2e9fdffa-3aef-439c-91ea-423f5131cc6d/output.txt).

## unit-final-v2-9d5ea5a4-93f3-4336-b0f3-76062fdd5032

UTC: 2026-10-25T07:38:16.201966+00:00 to 2026-10-25T07:38:18.231866+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-final-v2-9d5ea5a4-93f3-4336-b0f3-76062fdd5032/command.json), [complete sanitized output](commands/unit-final-v2-9d5ea5a4-93f3-4336-b0f3-76062fdd5032/output.txt).

## unit-complete-97533511-f411-4cf7-8d3b-e7dcc2b6401c

UTC: 2026-10-25T07:40:36.560928+00:00 to 2026-10-25T07:40:38.628475+00:00; exit: **1**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-complete-97533511-f411-4cf7-8d3b-e7dcc2b6401c/command.json), [complete sanitized output](commands/unit-complete-97533511-f411-4cf7-8d3b-e7dcc2b6401c/output.txt).

## unit-verified-98d05038-8c68-4a0d-a88e-a445416a4557

UTC: 2026-10-25T07:41:27.629521+00:00 to 2026-10-25T07:41:29.810615+00:00; exit: **1**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-verified-98d05038-8c68-4a0d-a88e-a445416a4557/command.json), [complete sanitized output](commands/unit-verified-98d05038-8c68-4a0d-a88e-a445416a4557/output.txt).

## unit-final-confirmed-7586eb82-dece-4a3e-a854-814765eba852

UTC: 2026-10-25T07:41:44.210328+00:00 to 2026-10-25T07:41:46.311036+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-final-confirmed-7586eb82-dece-4a3e-a854-814765eba852/command.json), [complete sanitized output](commands/unit-final-confirmed-7586eb82-dece-4a3e-a854-814765eba852/output.txt).

## format-verified-73adc52a-dec7-4a66-bc1c-c7d1ad138a5f

UTC: 2026-10-25T07:46:00.320872+00:00 to 2026-10-25T07:46:00.334487+00:00; exit: **0**.

```text
.venv/bin/ruff format --check src scripts tests
```

[Metadata](commands/format-verified-73adc52a-dec7-4a66-bc1c-c7d1ad138a5f/command.json), [complete sanitized output](commands/format-verified-73adc52a-dec7-4a66-bc1c-c7d1ad138a5f/output.txt).

## lint-verified-3737bc54-d620-458b-970a-15f7533d2e40

UTC: 2026-10-25T07:46:00.344190+00:00 to 2026-10-25T07:46:00.358061+00:00; exit: **0**.

```text
.venv/bin/ruff check src scripts tests
```

[Metadata](commands/lint-verified-3737bc54-d620-458b-970a-15f7533d2e40/command.json), [complete sanitized output](commands/lint-verified-3737bc54-d620-458b-970a-15f7533d2e40/output.txt).

## secrets-verified-1d0ff72c-ba5e-424d-9bcb-e444d3bc557a

UTC: 2026-10-25T07:46:00.662841+00:00 to 2026-10-25T07:46:01.118239+00:00; exit: **0**.

```text
.venv/bin/python scripts/check_secrets.py --env-file '<PRIVATE_CONFIG>' --env-file '<PRIVATE_CONFIG>'
```

[Metadata](commands/secrets-verified-1d0ff72c-ba5e-424d-9bcb-e444d3bc557a/command.json), [complete sanitized output](commands/secrets-verified-1d0ff72c-ba5e-424d-9bcb-e444d3bc557a/output.txt).

## unit-deadline-complete-fce73f29-0e27-4b25-b0f8-6b88b3b0d695

UTC: 2026-10-25T18:04:26.456947+00:00 to 2026-10-25T18:04:28.628429+00:00; exit: **0**.

```text
env DBR_INTEGRATION=0 DBR_RESTART=0 DBR_PHASE2_TESTS=0 DBR_CRASH_TESTS=0 .venv/bin/pytest tests/unit -q '<PRIVATE_PATH>'
```

[Metadata](commands/unit-deadline-complete-fce73f29-0e27-4b25-b0f8-6b88b3b0d695/command.json), [complete sanitized output](commands/unit-deadline-complete-fce73f29-0e27-4b25-b0f8-6b88b3b0d695/output.txt).

## format-closure-d55ccf3c-02ed-45a2-9e88-c18a94d82440

UTC: 2026-10-25T18:04:51.900212+00:00 to 2026-10-25T18:04:51.921664+00:00; exit: **0**.

```text
.venv/bin/ruff format --check src scripts tests
```

[Metadata](commands/format-closure-d55ccf3c-02ed-45a2-9e88-c18a94d82440/command.json), [complete sanitized output](commands/format-closure-d55ccf3c-02ed-45a2-9e88-c18a94d82440/output.txt).

## lint-closure-30021367-a63d-487b-8045-a7fceb5f0340

UTC: 2026-10-25T18:04:51.901451+00:00 to 2026-10-25T18:04:51.919368+00:00; exit: **0**.

```text
.venv/bin/ruff check src scripts tests
```

[Metadata](commands/lint-closure-30021367-a63d-487b-8045-a7fceb5f0340/command.json), [complete sanitized output](commands/lint-closure-30021367-a63d-487b-8045-a7fceb5f0340/output.txt).

## Read-only closure inspection

The closure probe used read-only Git commands with `GIT_OPTIONAL_LOCKS=0`:

```bash
git branch --show-current
git rev-parse HEAD refs/heads/main refs/remotes/origin/Fase_2
git diff --cached --name-only
git status --short --untracked-files=all
git diff --stat
git diff --check
git ls-files -z
git ls-files --others --exclude-standard -z
git check-ignore .local/phase2/.env .venv/pyvenv.cfg PROJECT_SPEC.md
```

The actual local preservation/link/privacy probe was `.venv/bin/python
.local/phase2-corrections/validate.py`; its SHA-256 is recorded in validation.json. It requires
private originals and the pre-edit baseline, so a public clone cannot repeat that private part.
It hashes current protected files and historical run artifacts, checks public/raw command
provenance, checks links and secrets in memory, then writes only this new evidence directory.
The resulting current public checksum list is independently usable with sha256sum --check.
No raw experimental artifact, old manifest, Git index or resource is modified.
