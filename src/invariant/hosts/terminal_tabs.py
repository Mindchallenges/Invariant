"""The terminal-app port: a window invariant launched closes its own tab (ADR-031 D16).

The launch (``claude_code_launch``) types ``exec env … /bin/sh <launch file>``
into a new Terminal tab, so the tab's processes end with the launch file. What
is left is Terminal's: under a profile that does not close a window whose
shell exited, the tab stays as "[Process completed]". The person's profiles
are out of bounds, so the launch file closes its own tab, through this port.

:class:`TerminalTabs` is the port (``patterns.rst#gof.strategy``): what a
launch file runs once ``claude`` has returned (``arm_lines``), and the close
of the tab on a tty that the closers keep as their fallback (``close``).
:class:`TerminalAppTabs` is Terminal.app's adapter, the first.

**How Terminal.app's tab closes itself.** The launch file's last line runs
this module's ``arm`` mode in the foreground, with the file's tty as its
standard input. :func:`arm` acts only for a launch file Terminal itself runs
(the shell that ran it is under ``login``, under Terminal.app), so a launch
file run by hand or from a test asks Terminal nothing. While the file still
holds the tty, so the tty can belong to no one else, it asks Terminal for the
``id`` of the window whose tab is on it, and starts this module's ``settle``
mode detached: a session of its own, no terminal, none of the file's streams,
so the child is not one of the tab's processes. The file then exits 0 and the
tab is empty. :func:`settle` asks Terminal, every :data:`TAB_POLL_SECONDS`
for up to :data:`TAB_SETTLE_SECONDS`, to close the tab only if it is still in
the window with that ``id``, still on that tty, and has no process left; a
window with that tab alone closes whole. Window ids are not reused while
Terminal runs, so a tty another window's tab took is never touched, and a tab
of the same window that took it has its own shell, so it is busy and left.
Any other answer leaves the window, and nothing is raised into the file.

A host may not import the oracle, so the settle's bounds are this module's
own, equal to the closers' (BUG_098). Every Terminal call goes through
``run_tab_script``, the tty and the window id as ``on run argv`` arguments,
never as script text.

**A new window running one line** (ADR-042 D4, increment 5):
:func:`open_window`, the opener ``invariant oracle attach`` hands
``hosts/tmux.attach``. The line is the script's one ``on run argv`` argument,
as the tty is the tab scripts'.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Protocol

from ..core.errors import InvariantError
from .claude_code_launch import (
    OSASCRIPT_TIMEOUT_SECONDS,
    SELF_CLOSING,
    TAB_ENV,
    TERMINAL_APP,
    TerminalTabCloser,
    environment_words,
    is_tty_name,
    parent_process,
    process_environment,
    run_tab_script,
    without_host_markers,
)

__all__ = [
    "SELF_CLOSING",
    "TAB_ENV",
    "TerminalAppTabs",
    "TerminalTabs",
    "arm",
    "main",
    "open_window",
    "self_closing",
    "settle",
]

#: How often the settle asks again while the tab is still busy.
TAB_POLL_SECONDS = 0.5

#: How long the settle asks for: the launch file has exited by the first ask
#: or two, and a tab still busy after this is not the empty one it armed.
TAB_SETTLE_SECONDS = 5.0

#: The process ``login`` runs as, the parent of a Terminal tab's shell.
LOGIN = "login"

#: The window whose tab is on the tty given as the one argument:
#: ``window <id>``, or why not. A Terminal that is not running is left so.
TERMINAL_WINDOW_SCRIPT = """on run argv
	set target to item 1 of argv
	if application "Terminal" is not running then return "not_running"
	tell application "Terminal"
		repeat with w in windows
			repeat with t in tabs of w
				if tty of t is target then return "window " & ((id of w) as text)
			end repeat
		end repeat
	end tell
	return "no_tab"
end run"""

#: Closes the tab on the tty given as the first argument, only in the window
#: whose id is the second, and only when it has no process left. The only tab
#: of its window closes with the window.
TERMINAL_WINDOW_TAB_SCRIPT = """on run argv
	set target to item 1 of argv
	set wanted to (item 2 of argv) as integer
	if application "Terminal" is not running then return "not_running"
	tell application "Terminal"
		try
			set n to count of tabs of window id wanted
		on error
			return "no_window"
		end try
		repeat with t in tabs of window id wanted
			if tty of t is target then
				if busy of t then return "busy"
				set procs to processes of t
				if (count of procs) > 0 then
					set AppleScript's text item delimiters to ","
					return "busy " & (procs as text)
				end if
				if n is 1 then
					close window id wanted
					return "closed_window"
				end if
				try
					close t
				on error message
					return "tab_not_closable " & message
				end try
				return "closed_tab"
			end if
		end repeat
	end tell
	return "no_tab"
end run"""

#: Opens a new Terminal window typing the line given as the one argument.
OPEN_WINDOW_SCRIPT = """on run argv
	tell application "Terminal"
		activate
		do script (item 1 of argv)
	end tell
end run"""

_ARM, _SETTLE = "arm", "settle"
_USAGE = "usage: terminal_tabs arm | settle <tty> <window id>"


class TerminalTabs(Protocol):
    """A terminal app's tabs, as the launch and the closers need them (ADR-031 D16).

    The strategy a launch plan and the closers are handed
    (``patterns.rst#gof.strategy``): ``arm_lines`` is what a launch file runs
    after ``claude`` returns so its tab closes itself, ``()`` for an app that
    cannot; ``close`` closes the tab on a tty, answering ``(code, detail)``
    as ``TerminalTabCloser`` does.
    """

    def arm_lines(self) -> tuple[str, ...]: ...

    def close(self, tty: str) -> tuple[str, str]: ...


class TerminalAppTabs:
    """Terminal.app's tabs: the arm helper, the settle's two asks, the close by tty.

    ``run`` is ``subprocess.run`` for ``osascript``; ``interpreter`` is the
    Python the launch file starts the helper with, this one, so it runs this
    installation of invariant (as ``DetachedCloser`` does).
    """

    def __init__(self, run=subprocess.run, interpreter: str | None = None) -> None:
        self.run = run
        self.interpreter = interpreter or sys.executable

    def arm_lines(self) -> tuple[str, ...]:
        helper = shlex.join([self.interpreter, "-m", __name__, _ARM])
        return (f"if [ -t 0 ]; then {helper} >/dev/null 2>&1; fi",)

    def close(self, tty: str) -> tuple[str, str]:
        return TerminalTabCloser(self.run).close(tty)

    def window_of(self, tty: str) -> tuple[str, str]:
        """``("window", "<id>")`` for the window whose tab is on ``tty``, or why not."""
        return run_tab_script(self.run, TERMINAL_WINDOW_SCRIPT, tty)

    def close_in_window(self, tty: str, window: str) -> tuple[str, str]:
        """Close the empty tab on ``tty`` in window ``window``: what Terminal answered."""
        if not window.isdigit():
            return "no_window", ""
        return run_tab_script(self.run, TERMINAL_WINDOW_TAB_SCRIPT, tty, window)


def self_closing(pid: int, run=subprocess.run) -> bool:
    """Whether a live ``pid``'s environment carries ``INVARIANT_TAB=self_closing``.

    Read from the two ``ps`` lines (``process_environment``), only after the
    argv, so a note that mentions it is not taken for it. Anything that cannot
    be read is ``False``: the closers' tab close stands.
    """
    lines = process_environment(pid, run)
    words = environment_words(*lines) if lines is not None else None
    return words is not None and f"{TAB_ENV}={SELF_CLOSING}" in words


def open_window(line: str, run=subprocess.run) -> None:
    """Open a new Terminal window running ``line`` (ADR-042 D4, increment 5).

    ``osascript`` runs without the host markers, so a Terminal.app it starts
    keeps none of them, and within ``OSASCRIPT_TIMEOUT_SECONDS``: the first
    call from an agent can raise macOS's Automation prompt. Raises
    ``InvariantError`` with the line to run by hand when no window opened.
    """
    by_hand = f"\n  Run it by hand in a terminal:\n    {line}"
    try:
        proc = run(["osascript", "-e", OPEN_WINDOW_SCRIPT, line], capture_output=True,
                   text=True, check=False, timeout=OSASCRIPT_TIMEOUT_SECONDS,
                   env=without_host_markers(dict(os.environ)))
    except subprocess.TimeoutExpired:
        raise InvariantError(
            f"osascript waited {OSASCRIPT_TIMEOUT_SECONDS} s for Terminal; a permission "
            f"prompt may be waiting on the Mac, so no window was opened" + by_hand
        ) from None
    except OSError as exc:
        raise InvariantError(
            f"osascript could not be run ({exc}), so no Terminal window was opened" + by_hand
        ) from exc
    if proc.returncode == 0:
        return
    error = (proc.stderr or proc.stdout or "").strip() or f"osascript exited {proc.returncode}"
    if "-1743" in error or "Not authori" in error:
        error = (f"macOS does not let invariant control Terminal ({error}); allow it under "
                 f"System Settings, Privacy & Security, Automation")
    raise InvariantError(f"Terminal did not open a window: {error}" + by_hand)


def _name(comm: str) -> str:
    return comm.strip().rsplit("/", 1)[-1]


def launched_by_terminal(shell: int, lookup=parent_process) -> bool:
    """Whether ``shell`` is a Terminal tab's own process: under ``login``, under Terminal.app."""
    row = lookup(shell)
    login = lookup(row[0]) if row is not None else None
    if login is None or _name(login[1]) != LOGIN:
        return False
    app = lookup(login[0])
    return app is not None and _name(app[1]) == TERMINAL_APP


def start_settle(tty: str, window: str) -> None:
    """Start :func:`settle` detached: its own session, no terminal, no streams."""
    subprocess.Popen(
        [sys.executable, "-m", __name__, _SETTLE, tty, window],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
        cwd="/",
    )


def arm(tty: str | None, shell: int, tabs: TerminalAppTabs,
        lookup=parent_process,
        start: Callable[[str, str], None] = start_settle) -> str:
    """Name the window whose tab holds ``tty`` and start the settle: what happened.

    ``shell`` is the launch file's shell, the helper's parent. Only a launch
    file Terminal runs is armed (``not_launched`` otherwise), only on a tty
    (``no_tty``), and only with a window id Terminal named; any other answer
    is returned, nothing is raised.
    """
    if not is_tty_name(tty):
        return "no_tty"
    if not launched_by_terminal(shell, lookup):
        return "not_launched"
    code, detail = tabs.window_of(tty)
    if code != "window":
        return code
    if not detail.isdigit():
        return "failed"
    try:
        start(tty, detail)
    except OSError:
        return "failed"
    return "armed"


def settle(tty: str, window: str, tabs: TerminalAppTabs,
           sleep: Callable[[float], None] = time.sleep,
           monotonic: Callable[[], float] = time.monotonic) -> str:
    """Ask Terminal to close the armed tab, again while it is busy, up to the bound."""
    deadline = monotonic() + TAB_SETTLE_SECONDS
    while True:
        try:
            code, _detail = tabs.close_in_window(tty, window)
        except Exception:  # noqa: BLE001 - nobody reads this process's errors
            return "failed"
        if code != "busy" or monotonic() >= deadline:
            return code
        sleep(TAB_POLL_SECONDS)


def own_tty() -> str | None:
    """The name of this process's standard input's terminal (``ttys004``), or ``None``."""
    try:
        return os.ttyname(0).removeprefix("/dev/")
    except OSError:
        return None


def main(argv: list[str] | None = None, tabs: TerminalAppTabs | None = None) -> int:
    """``arm`` (from a launch file) or ``settle <tty> <window id>`` (detached).

    Prints what happened; nobody reads it. Anything else is refused.
    """
    args = sys.argv[1:] if argv is None else argv
    tabs = tabs if tabs is not None else TerminalAppTabs()
    if args == [_ARM]:
        print(arm(own_tty(), os.getppid(), tabs))
        return 0
    if len(args) == 3 and args[0] == _SETTLE and args[2].isdigit():
        print(settle(args[1], args[2], tabs))
        return 0
    print(_USAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
