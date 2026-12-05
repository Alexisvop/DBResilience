"""Record a reviewed command with private originals and sanitized public metadata/output."""

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from dbresilience.config import Config
from dbresilience.execution import run_command
from dbresilience.private_paths import private_directory
from dbresilience.redaction import sanitize_command, sanitize_text
from dbresilience.safety import ROOT


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if not args.name or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-" for c in args.name):
        parser.error("A safe label is required.")
    if not args.command:
        parser.error("An explicit command is required.")
    run = f"{args.name}-{uuid4()}"
    public = ROOT / "docs/evidence/phase2-corrections/commands" / run
    values = []
    for path in (ROOT / ".env", ROOT / ".local/fresh-phase1/.env", ROOT / ".local/phase2/.env"):
        if path.exists():
            config = Config.load(path)
            values.extend((config.app_password, config.admin_password, config.token))
    metadata, redactions = sanitize_command(args.command, values, root=ROOT, home=Path.home())
    started = datetime.now(UTC).isoformat()
    result = run_command(args.command, cwd=ROOT, capture_output=True, text=True, timeout=300)
    raw = result.stdout + result.stderr
    with private_directory(ROOT, ".local", "phase2", "commands", run) as private:
        with private.create_file("output.txt") as stream:
            stream.write(raw)
        with private.create_file("argv.json") as stream:
            json.dump(args.command, stream)
            stream.write("\n")
        original = str((private.path / "output.txt").relative_to(ROOT))
    sanitized = sanitize_text(raw, redactions, root=ROOT, home=Path.home())
    public.mkdir(parents=True, exist_ok=False)
    (public / "output.txt").write_text(sanitized)
    record = {
        "schema_version": 2,
        **metadata,
        "started_at_utc": started,
        "finished_at_utc": datetime.now(UTC).isoformat(),
        "exit_code": result.returncode,
        "raw_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "public_sha256": hashlib.sha256(sanitized.encode()).hexdigest(),
        "derivative": True,
        "redactions": "Structured argv redaction; output removes identified values "
        "and personal paths.",
        "private_original": original,
    }
    (public / "command.json").write_text(json.dumps(record, indent=2) + "\n")
    print(sanitized, end="")
    print(f"Evidence: {public.relative_to(ROOT)}; exit code: {result.returncode}")
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
