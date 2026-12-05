"""Monotonic budgets for Phase 2 subprocesses, IPC and nonblocking psycopg waits."""

import json
import math
import selectors
import socket
import struct
import subprocess
import time
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps

import psycopg
from psycopg import generators, waiting
from psycopg.conninfo import make_conninfo


class DeadlineExpired(TimeoutError):
    pass


class Deadline:
    def __init__(self, timeout=None, *, expires=None):
        self.expires = time.monotonic() + timeout if expires is None else expires

    def remaining(self):
        remaining = self.expires - time.monotonic()
        if remaining <= 0:
            raise DeadlineExpired("Phase 2 operation deadline expired.")
        return remaining

    def check(self):
        self.remaining()


_ACTIVE = ContextVar("phase2_deadline", default=None)


def current_deadline():
    return _ACTIVE.get()


@contextmanager
def deadline_scope(timeout=None, *, deadline=None, inherit=True, check_exit=True):
    selected = deadline or Deadline(timeout)
    parent = current_deadline()
    if inherit and parent is not None and parent.expires < selected.expires:
        selected = parent
    token = _ACTIVE.set(selected)
    try:
        selected.check()
        yield selected
        if check_exit:
            selected.check()
    finally:
        _ACTIVE.reset(token)


def bounded(timeout):
    def decorate(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            with deadline_scope(timeout):
                return function(*args, **kwargs)

        return wrapper

    return decorate


def run_command(command, *, timeout=120, capture_output=False, input=None, check=False, **kwargs):
    with deadline_scope(timeout) as budget:
        if capture_output:
            if "stdout" in kwargs or "stderr" in kwargs:
                raise ValueError("capture_output cannot be combined with explicit output streams.")
            kwargs.update(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if input is not None:
            if "stdin" in kwargs:
                raise ValueError("input cannot be combined with an explicit input stream.")
            kwargs["stdin"] = subprocess.PIPE
        budget.check()
        process = subprocess.Popen(command, **kwargs)
        failure = None
        try:
            stdout, stderr = process.communicate(input=input, timeout=budget.remaining())
            budget.check()
        except BaseException as error:
            failure = error
            # subprocess.run() drains pipes without a timeout after killing. A descendant
            # holding a pipe open must not make this supervisor wait indefinitely.
            try:
                with deadline_scope(2, inherit=False) as cleanup:
                    if process.poll() is None:
                        process.kill()  # Only the Popen child created immediately above.
                    process.wait(timeout=cleanup.remaining())
                    cleanup.check()
            except Exception as cleanup_error:
                error.add_note(f"Owned command cleanup incomplete: {type(cleanup_error).__name__}")
            if isinstance(error, subprocess.TimeoutExpired):
                failure = DeadlineExpired(
                    "Subprocess deadline expired; action completion is unverified."
                )
                for note in getattr(error, "__notes__", ()):
                    failure.add_note(note)
                raise failure from error
            raise
        finally:
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except OSError as close_error:
                        if failure is None:
                            raise
                        failure.add_note(
                            f"Command pipe cleanup failed: {type(close_error).__name__}"
                        )
        result = subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
        if check:
            result.check_returncode()
        return result


class DeadlineConnection(psycopg.Connection):
    def wait(self, gen, interval=0.1, timeout=None):
        budget = current_deadline()
        if budget is None:
            raise psycopg.OperationalError("Phase 2 connection used outside its deadline scope.")
        try:
            remaining = budget.remaining()
            if timeout is not None:
                remaining = min(remaining, timeout)
            result = waiting.wait(
                gen, self.pgconn.socket, interval=min(interval, remaining), timeout=remaining
            )
            budget.check()
            return result
        except BaseException as error:
            self.pgconn.finish()
            if isinstance(error, DeadlineExpired):
                # Preserve the Phase 1 unknown-COMMIT contract for a lost/timed-out driver wait.
                raise psycopg.OperationalError("Phase 2 database deadline expired.") from None
            raise


def deadline_connect(*, autocommit, row_factory, **kwargs):
    budget = current_deadline()
    if budget is None:
        raise psycopg.OperationalError("A Phase 2 connection deadline is required.")
    pgconn = None
    gen = None
    try:
        remaining = budget.remaining()
        kwargs["connect_timeout"] = max(1, math.ceil(remaining))
        gen = generators.connect(make_conninfo(**kwargs))
        pgconn = waiting.wait_conn(gen, interval=min(0.1, remaining), timeout=remaining)
        budget.check()
        connection = DeadlineConnection(pgconn, row_factory=row_factory)
        connection.autocommit = autocommit
        return connection
    except BaseException:
        if pgconn is not None:
            pgconn.finish()
        raise
    finally:
        if gen is not None:
            gen.close()


class Channel:
    """Small framed JSON messages; no blocking send or partial-frame recv without a budget."""

    MAX_FRAME = 65536

    def __init__(self, sock):
        self.socket = sock
        self.socket.setblocking(False)

    def _ready(self, event, budget, timeout=None):
        remaining = budget.remaining()
        with selectors.DefaultSelector() as selector:
            selector.register(self.socket, event)
            ready = bool(selector.select(remaining if timeout is None else min(timeout, remaining)))
        budget.check()
        return ready

    def poll(self, timeout=0):
        with deadline_scope(timeout if timeout > 0 else 30) as budget:
            # A zero-time poll is only a readiness observation, never a success deadline.
            return self._ready(selectors.EVENT_READ, budget, timeout=timeout)

    def send(self, value):
        data = json.dumps(value).encode()
        if len(data) > self.MAX_FRAME:
            raise ValueError("IPC frame exceeds the bounded message size.")
        data = memoryview(struct.pack("!I", len(data)) + data)
        with deadline_scope(30) as budget:
            while data:
                if not self._ready(selectors.EVENT_WRITE, budget):
                    raise DeadlineExpired("IPC send deadline expired.")
                try:
                    sent = self.socket.send(data)
                except BlockingIOError:
                    continue
                if sent == 0:
                    raise BrokenPipeError("Experiment IPC channel closed.")
                data = data[sent:]
            budget.check()

    def _read(self, size, budget):
        parts = bytearray()
        while len(parts) < size:
            if not self._ready(selectors.EVENT_READ, budget):
                raise DeadlineExpired("IPC receive deadline expired.")
            try:
                data = self.socket.recv(size - len(parts))
            except BlockingIOError:
                continue
            if not data:
                raise EOFError("Experiment IPC channel closed.")
            parts.extend(data)
        return bytes(parts)

    def recv(self):
        with deadline_scope(30) as budget:
            size = struct.unpack("!I", self._read(4, budget))[0]
            if size > self.MAX_FRAME:
                raise ValueError("Invalid IPC frame size.")
            value = json.loads(self._read(size, budget))
            budget.check()
            return value

    def close(self):
        self.socket.close()


def channel_pair():
    first, second = socket.socketpair()
    return Channel(first), Channel(second)
