"""Bounded lifecycle management for client subprocesses created by this experiment only."""

import os
import subprocess
import sys

from dbresilience.execution import DeadlineExpired, channel_pair, deadline_scope

_LAUNCH_TOKEN = object()


class CleanupIncomplete(RuntimeError):
    pass


class OwnedClient:
    def __init__(self, process, channel, *, token):
        self.process = process
        self.channel = channel
        self.pid = process.pid
        self.creator = os.getpid()
        self.command = tuple(process.args)
        self.token = token
        self.released = False
        self.cleanup_error = None

    def validate(self):
        if (
            self.token is not _LAUNCH_TOKEN
            or self.creator != os.getpid()
            or self.process.pid != self.pid
            or tuple(self.process.args) != self.command
        ):
            raise CleanupIncomplete("Refusing to manage an unowned or changed client identity.")

    @property
    def exitcode(self):
        self.validate()
        return self.process.poll()

    def is_alive(self):
        return self.exitcode is None

    def wait(self, budget):
        self.validate()
        try:
            result = self.process.wait(timeout=budget.remaining())
        except subprocess.TimeoutExpired:
            raise DeadlineExpired("Owned client did not exit before its deadline.") from None
        budget.check()
        return result

    def release(self):
        self.validate()
        if self.is_alive():
            raise CleanupIncomplete("A live client cannot be marked as cleaned up.")
        self.channel.close()
        self.released = True

    def cleanup(self):
        self.validate()
        if self.cleanup_error is not None:
            raise self.cleanup_error
        if self.released:
            return
        try:
            # Cleanup has its own budget even if the scenario's operation budget expired.
            with deadline_scope(5, inherit=False) as budget:
                if self.is_alive():
                    try:
                        with deadline_scope(1) as cooperative:
                            self.channel.send("abort")
                            self.wait(cooperative)
                    except (DeadlineExpired, BrokenPipeError, EOFError, OSError):
                        pass
                if self.is_alive():
                    self.validate()
                    self.process.terminate()
                    try:
                        with deadline_scope(min(2, budget.remaining())) as terminating:
                            self.wait(terminating)
                    except DeadlineExpired:
                        pass
                if self.is_alive():
                    self.validate()
                    self.process.kill()
                    self.wait(budget)
                self.release()
        except Exception as error:
            self.cleanup_error = CleanupIncomplete(
                "Owned client cleanup incomplete; no successful experiment result is allowed."
            )
            self.channel.close()
            raise self.cleanup_error from error


def launch_client(config, items, mode, deadline):
    parent, child = channel_pair()
    command = [sys.executable, "-m", "dbresilience.experiment_client", str(child.socket.fileno())]
    owned = None
    try:
        deadline.check()
        process = subprocess.Popen(command, pass_fds=(child.socket.fileno(),))
        owned = OwnedClient(process, parent, token=_LAUNCH_TOKEN)
        child.close()
        parent.send(
            {
                "env_file": str(config.env_file),
                "test": config.database == "dbresilience_test",
                "items": items,
                "mode": mode,
                "expires": deadline.expires,
            }
        )
        deadline.check()
        return owned, parent
    except BaseException as error:
        if owned is not None:
            try:
                owned.cleanup()
            except Exception as cleanup_error:
                error.add_note(f"Startup cleanup failed: {type(cleanup_error).__name__}")
        parent.close()
        child.close()
        raise
