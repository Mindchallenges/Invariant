"""The program that runs while its command has the turn (ADR-046 D18, DEC_ADR_046_I5).

It gets a process group of its own and a watcher: one small shell that waits on
a pipe whose other end only the holder has. When the holder says the run is
over, the watcher goes. When the pipe closes without that word the holder was
killed, and the watcher ends the group, whose tests nobody reads any more. It
has the lock file open until they are gone, so the turn is never free while
they still use every core, and is free right after.

A run is over when its command has ended, not when its output is closed: a
build daemon left behind has that open too, and would hold the turn of every
project for ever. So the output goes to files here, never to a pipe.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager, suppress
from pathlib import Path

from ..core.heavyturn import Holding

WATCHER_SHELL = "/bin/sh"

#: How long a program is asked to end before it is not asked, in seconds.
GRACE_SECONDS = 3

#: Read once the number of what to end, then wait for the word that ends the
#: run. Without it: ask, wait up to the grace, and no longer ask.
_WATCH = f"""
trap '' HUP INT TERM
read -r target || exit 0
read -r over && exit 0
kill -s TERM -- "$target" 2>/dev/null || exit 0
looks=0
while kill -s 0 -- "$target" 2>/dev/null; do
  looks=$((looks + 1))
  if [ "$looks" -gt {GRACE_SECONDS * 10} ]; then kill -s KILL -- "$target" 2>/dev/null; fi
  sleep 0.1
done
"""

#: What a shell answers for a program that is not there, or is none.
_NOT_FOUND = 127
_NOT_STARTED = 126


def captured(
    command: str, root: Path, env: Mapping[str, str], held: Holding,
    timeout: float | None = None,
) -> subprocess.CompletedProcess:
    """Run the shell line ``command`` in ``root`` and read what it printed.

    Past ``timeout`` it is ended with all it started, and
    :class:`subprocess.TimeoutExpired` carries what it had printed.
    """
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        with _watched(held) as follow:
            program = subprocess.Popen(
                command, shell=True, cwd=str(root), env={**env, **held.env},
                stdout=out, stderr=err, start_new_session=True,
            )
            target = -program.pid
            follow(target)
            try:
                code = program.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                _end(program, target)
                raise subprocess.TimeoutExpired(
                    command, timeout, output=_read(out), stderr=_read(err)) from None
            except BaseException:
                _end(program, target)
                raise
        return subprocess.CompletedProcess(command, code, _read(out), _read(err))


def as_it_is(
    words: Sequence[str], cwd: Path, held: Holding, *, at_terminal: bool | None = None
) -> int:
    """Run ``words`` with this process's own input and output; its exit code.

    At a terminal it stays in the terminal's group, so that Ctrl-C reaches it
    and it may ask something; then it alone is what the watcher ends.
    """
    if at_terminal is None:
        at_terminal = sys.stdin is not None and sys.stdin.isatty()
    with _watched(held) as follow:
        try:
            program = subprocess.Popen(list(words), cwd=str(cwd), env={**os.environ, **held.env},
                                       start_new_session=not at_terminal)
        except FileNotFoundError:
            print(f"{words[0]}: there is no such command", file=sys.stderr)
            return _NOT_FOUND
        except OSError as exc:
            print(f"{words[0]}: it could not be started: {exc}", file=sys.stderr)
            return _NOT_STARTED
        target = program.pid if at_terminal else -program.pid
        follow(target)
        try:
            code = program.wait()
        except BaseException:
            if at_terminal:  # the terminal's Ctrl-C has reached it already
                with suppress(subprocess.TimeoutExpired):
                    program.wait(timeout=GRACE_SECONDS)
            _end(program, target)
            raise
    return code if code >= 0 else 128 - code


@contextmanager
def _watched(held: Holding) -> Iterator:
    """A watcher over what the function yielded is told to follow; none where
    there is no turn to keep, or no shell to watch."""
    if held.lock is None:
        yield lambda target: None
        return
    read, write = os.pipe()
    try:
        watcher = subprocess.Popen(
            [WATCHER_SHELL, "-c", _WATCH], stdin=read, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, pass_fds=(held.lock,), start_new_session=True,
        )
    except OSError:
        watcher = None
    finally:
        os.close(read)

    def tell(line: str) -> None:
        with suppress(OSError):
            os.write(write, f"{line}\n".encode())

    try:
        yield tell
    finally:
        tell("0\nover")  # in one piece: a number to skip where none was told
        os.close(write)
        if watcher is not None:
            watcher.wait()


def _end(program: subprocess.Popen, target: int) -> None:
    """End ``target``, the number of the program or of its group: ask, then not."""
    deadline = time.monotonic() + GRACE_SECONDS
    sent = signal.SIGTERM
    while True:
        try:
            _signal(target, sent)
        except (ProcessLookupError, PermissionError):
            break
        program.poll()
        time.sleep(0.05)
        sent = 0 if time.monotonic() < deadline else signal.SIGKILL
    program.wait()


def _signal(target: int, sent: int) -> None:
    if target < 0:
        os.killpg(-target, sent)
    else:
        os.kill(target, sent)


def _read(file) -> str:
    """What was printed, its line ends read as ``subprocess`` reads text."""
    file.seek(0)
    text = file.read().decode("utf-8", errors="replace")
    return text.replace("\r\n", "\n").replace("\r", "\n")
