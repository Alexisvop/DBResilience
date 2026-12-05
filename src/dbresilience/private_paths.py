"""Private directory traversal using pinned descriptors and exclusive no-follow creation."""

import os
import stat
from contextlib import contextmanager
from pathlib import Path

from dbresilience.config import ConfigurationError


def _require(condition):
    if not condition:
        raise ConfigurationError("Unsafe private directory ownership, permissions or path.")


class PrivateDirectory:
    def __init__(self, root, parts):
        self.root = Path(root).absolute()
        self.parts = tuple(parts)
        self.path = self.root.joinpath(*self.parts)
        self.descriptors = []
        self.bindings = []

    def _check_fd(self, fd, *, private=False):
        info = os.fstat(fd)
        _require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid())
        _require(not info.st_mode & (0o077 if private else 0o022))

    def check(self):
        _require(self.root.resolve() == self.root and self.path.resolve().is_relative_to(self.root))
        for index, fd in enumerate(self.descriptors):
            self._check_fd(fd, private=index == len(self.parts))
        for parent, name, child in self.bindings:
            current = os.stat(name, dir_fd=parent, follow_symlinks=False)
            pinned = os.fstat(child)
            _require(
                stat.S_ISDIR(current.st_mode)
                and (current.st_dev, current.st_ino) == (pinned.st_dev, pinned.st_ino)
            )

    def open(self):
        _require(
            bool(self.parts)
            and all(
                type(p) is str and p not in {"", ".", ".."} and Path(p).name == p
                for p in self.parts
            )
        )
        _require(self.root.resolve() == self.root)
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        try:
            parent = os.open(self.root, flags)
            self.descriptors.append(parent)
            self._check_fd(parent)
            for index, name in enumerate(self.parts, 1):
                try:
                    child = os.open(name, flags, dir_fd=parent)
                except FileNotFoundError:
                    # Validate all existing pinned parents before creating the next component.
                    for fd in self.descriptors:
                        self._check_fd(fd)
                    for ancestor, part, fd in self.bindings:
                        current = os.stat(part, dir_fd=ancestor, follow_symlinks=False)
                        _require(
                            (current.st_dev, current.st_ino)
                            == (os.fstat(fd).st_dev, os.fstat(fd).st_ino)
                        )
                    os.mkdir(name, mode=0o700, dir_fd=parent)
                    child = os.open(name, flags, dir_fd=parent)
                self.descriptors.append(child)
                self.bindings.append((parent, name, child))
                self._check_fd(child, private=index == len(self.parts))
                parent = child
            self.check()
            return self
        except (OSError, ConfigurationError):
            self.close()
            raise ConfigurationError(
                "Private path validation failed; no resource startup allowed."
            ) from None

    def create_file(self, name):
        _require(type(name) is str and name not in {"", ".", ".."} and Path(name).name == name)
        self.check()
        fd = os.open(
            name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=self.descriptors[-1],
        )
        try:
            self.check()
            info = os.fstat(fd)
            _require(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.getuid()
                and not info.st_mode & 0o077
            )
        except BaseException:
            os.close(fd)
            raise
        return os.fdopen(fd, "w")

    def close(self):
        for fd in reversed(self.descriptors):
            os.close(fd)
        self.descriptors.clear()


@contextmanager
def private_directory(root, *parts):
    directory = PrivateDirectory(root, parts).open()
    try:
        yield directory
    finally:
        directory.close()
