"""Generate local secrets without displaying them or overwriting configuration."""

import argparse
import os
import secrets
from pathlib import Path

from dbresilience.config import Config

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--env-file", type=Path, default=root / ".env")
parser.add_argument("--project", default="dbresilience_lab")
parser.add_argument("--port", type=int, default=55432)
parser.add_argument("--replication", action="store_true", help="also DBR_REPL_PASSWORD (Phase 4)")
args = parser.parse_args()
path = args.env_file.resolve()
if not path.is_relative_to(root):
    parser.error("The private environment file must remain inside this project.")
Config(args.port, "", "", "", project=args.project)
path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
content = f"DBR_PORT={args.port}\nDBR_PROJECT={args.project}\n" + "".join(
    f"{name}={secrets.token_hex(32)}\n"
    for name in ("DBR_ADMIN_PASSWORD", "DBR_APP_PASSWORD", "DBR_LAB_TOKEN")
    + (("DBR_REPL_PASSWORD",) if args.replication else ())
)
with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
    stream.write(content)
print("Created .env with mode 0600; values are not displayed.")
