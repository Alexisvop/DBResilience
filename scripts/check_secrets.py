"""Scan deliverable text for local secrets without displaying matching contents."""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
excluded = {
    ".env",
    ".venv",
    ".local",
    ".git",
    ".aws",
    ".codex",
    ".agents",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--env-file", type=Path, action="append", default=[])
args = parser.parse_args()
secrets = [
    line.split("=", 1)[1]
    for path in [ROOT / ".env", *args.env_file]
    for line in path.read_text().splitlines()
    if "PASSWORD=" in line or "TOKEN=" in line
]
checked = 0
violations = []
for path in ROOT.rglob("*"):
    relative = path.relative_to(ROOT)
    if any(part in excluded or part.endswith(".egg-info") for part in relative.parts):
        continue
    if not path.is_file():
        continue
    data = path.read_bytes()
    checked += 1
    if any(secret.encode() in data or secret[:16].encode() in data for secret in secrets):
        violations.append(str(relative))
if violations:
    raise SystemExit("Secret match in files: " + ", ".join(violations))
print(f"Scanned {checked} deliverable files: no current local secret or 16-character prefix found.")
print("This is an exact local-secret check, not a comprehensive secret-detection product.")
