"""Strict local configuration. Never evaluate shell content or print secrets."""

import os
import re
import stat
from dataclasses import dataclass, field
from pathlib import Path


class ConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    port: int
    app_password: str = field(repr=False)
    admin_password: str = field(repr=False)
    token: str = field(repr=False)
    database: str = "dbresilience"
    project: str = "dbresilience_lab"
    env_file: Path = field(default=Path(".env"), repr=False)
    phase: int = 1

    def __post_init__(self):
        if type(self.phase) is not int or self.phase not in {1, 2}:
            raise ConfigurationError("Only implemented lab phases are allowed.")
        if (self.phase == 2) != (self.project == "dbresilience_phase2_crash"):
            raise ConfigurationError("Phase 2 requires its exclusive experiment project.")
        if not re.fullmatch(r"dbresilience_[a-z0-9_]{1,35}", self.project):
            raise ConfigurationError("Invalid DBResilience Compose project identity.")
        if type(self.port) is not int or not 1024 <= self.port <= 65535:
            raise ConfigurationError("DBR_PORT must be between 1024 and 65535.")

    @property
    def volume(self):
        return f"{self.project}_pgdata"

    @classmethod
    def load(cls, path: Path | None = None, *, test: bool = False):
        path = Path(os.environ.get("DBR_ENV_FILE", ".env")) if path is None else path
        try:
            metadata = path.stat()
            if (
                path.is_symlink()
                or not stat.S_ISREG(metadata.st_mode)
                or metadata.st_mode & 0o077
                or metadata.st_uid != os.getuid()
            ):
                raise ConfigurationError(".env must be a regular private file (chmod 600).")
            values = {}
            for line in path.read_text().splitlines():
                if not line.strip() or line.startswith("#"):
                    continue
                key, value = line.split("=", 1)
                if key in values:
                    raise ConfigurationError("Duplicate configuration key.")
                values[key] = value
            secrets = [
                values[k] for k in ("DBR_APP_PASSWORD", "DBR_ADMIN_PASSWORD", "DBR_LAB_TOKEN")
            ]
            if any(len(v) != 64 or any(c not in "0123456789abcdef" for c in v) for v in secrets):
                raise ConfigurationError("Generate 64-character hexadecimal secrets locally.")
            port = int(values["DBR_PORT"])
            if not 1024 <= port <= 65535:
                raise ConfigurationError("DBR_PORT must be between 1024 and 65535.")
            return cls(
                port,
                *secrets,
                database="dbresilience_test" if test else "dbresilience",
                project=values.get("DBR_PROJECT", "dbresilience_lab"),
                env_file=path.resolve(),
                phase=int(values.get("DBR_PHASE", "1")),
            )
        except (OSError, KeyError, ValueError) as exc:
            if isinstance(exc, ConfigurationError):
                raise
            raise ConfigurationError("Invalid or missing private .env configuration.") from None
