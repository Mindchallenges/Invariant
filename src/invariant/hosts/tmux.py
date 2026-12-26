"""The tmux launch host: a window invariant opens runs in a detached tmux session (ADR-042 D3).

A fourth module for the launch beside ``claude_code_launch`` and
``terminal_tabs``, because tmux is another place a window can run, not
another part of Claude Code or of Terminal. It changes when tmux's commands
do, and only then.

:class:`TmuxLauncher` is the second ``Launcher`` (``patterns.rst#gof.strategy``,
beside ``TerminalLauncher``). It runs the plan's own typed line, ``exec env -u
… /bin/sh <launch file>``, as the command of ``tmux new-session -d -s
invariant-<name>``: the launch file, the claim token, the host markers unset,
the checkout the file enters and the successor watch are the Terminal
launch's, and the session ends with the launch file, which ends with Claude.
The ``invariant-`` prefix (:data:`SESSION_PREFIX`) is what marks a session as
invariant's own (ADR-042 ruling 4): nothing here reads, types into or
addresses any other.

**A window is addressed by its tty.** The tty is what the host's process
facts give a ``claude``, in a Terminal tab or a tmux pane alike, so every
caller keeps the key it has. :class:`TmuxPanes` finds the tty among the panes
of the sessions named ``invariant-``, and :class:`TmuxTyper` and
:class:`TmuxReader` address the pane found by its id. Each is one link of a
chain (``patterns.rst#gof.chain-of-responsibility``): a tty no such pane
holds goes on to the typer or reader behind it, Terminal's in the CLI's
composition, with the same answers, so a caller cannot tell which link
answered. No tmux, no server or a failed listing is "not mine", never an
error of its own.

**No shell-only refusal.** Terminal refuses a tab where only a shell runs, so
a line never reaches a prompt. An invariant session's pane runs the launch
file, which ends with Claude, so no shell is ever at its prompt; a pane whose
process has died answers ``no_claude``.

Every ``tmux`` call goes through :class:`Tmux`, the one runner: found on
``PATH``, run without ``LAUNCH_UNSET`` (a tmux server it starts keeps that
environment for every session, the person's own included), bounded by
:data:`TMUX_TIMEOUT_SECONDS`. The suite injects its ``run`` and asserts the
argv; no test starts tmux.

**What the launch host needs on this machine** (ADR-042 D6, increment 7):
:class:`TmuxProgram`, tmux as ``doctor``'s row and ``init``'s question ask
after it, found through the same runner, installed through the Homebrew
facade the CLI hands it.

**Open in Terminal** (ADR-042 D4, increment 5). :meth:`TmuxPanes.attachable`
answers the oracle scan's ``WindowProbe``: which live window runs in one of
invariant's own sessions, by its tty. :meth:`TmuxPanes.named` finds such a
session by its name. :func:`attach` has the opener the CLI hands it (Terminal's)
run ``tmux attach-session`` on one of them in a new window. Closing that
window hangs up the client, which detaches; nothing here signals a process.

**The reaper** (ADR-042 D5, increment 6). :class:`TmuxSessions` answers the
oracle reaper's ``ReapWindows``: the same attachable panes, and the end of
one of invariant's own sessions by its exact name, which the reaper asks for
only once that session's Claude has ended.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from ..core.errors import InvariantError
from .claude_code_launch import (
    LAUNCH_UNSET,
    MOVE_KEYS,
    NAMED_KEYS,
    LaunchPlan,
    is_tty_name,
)

#: The program, found on ``PATH``.
TMUX = "tmux"

#: What every session invariant starts is named with, and the only sessions it
#: touches (ADR-042 ruling 4).
SESSION_PREFIX = "invariant-"

#: A detached session has no client to size it, so it is drawn this large: what
#: the reader captures is a full screen, as a Terminal window's is. A client
#: that attaches resizes it.
COLUMNS = 200
ROWS = 50

#: Seconds between a typed line and the Return that submits it: Terminal's pause
#: before its second Return, for a line Claude Code took in as a paste.
TYPE_PAUSE_SECONDS = 0.5

#: Seconds any one ``tmux`` call may take.
TMUX_TIMEOUT_SECONDS = 10

#: What installs tmux, as the refusal of a launch without it names it (ADR-042 D6).
INSTALL_FIX = "brew install tmux"

#: What ``init`` asks before it runs :data:`INSTALL_FIX` (ADR-042 ruling 2).
INSTALL_QUESTION = "Install tmux with Homebrew now?"

#: The manual step, for a machine with no Homebrew (ADR-042 ruling 2).
MANUAL_STEP = (
    "install tmux with your system's package manager "
    "(https://github.com/tmux/tmux/wiki/Installing), or install Homebrew "
    "(https://brew.sh) and then run brew install tmux"
)

#: One pane per line: its tty, its session, its id and whether its process died.
PANE_FORMAT = "#{pane_tty}\t#{session_name}\t#{pane_id}\t#{pane_dead}"

#: tmux's own names for the keys a typer is asked for, by the names
#: ``NAMED_KEYS`` and ``MOVE_KEYS`` give them. tmux writes each as the pane's
#: program reads it, so no key's bytes are built here.
KEY_NAMES: Mapping[str, str] = {"escape": "Escape", "up": "Up", "down": "Down"}

#: The variable tmux sets inside a pane. An attach runs without it, so a
#: Terminal.app started from inside tmux still attaches rather than refusing
#: to nest.
TMUX_ENV = "TMUX"

#: Where a text waits in tmux until it is put down, and the column of an empty input line's
#: cursor: behind the prompt sign and its blank (seen on Claude Code 2.1.358).
DRAFT_BUFFER = "invariant-line"
INPUT_COLUMN = 2

#: The answer of a link with nothing behind it, for a tty it does not hold.
NO_TAB = ("no_tab", "")

#: The characters tmux takes in a session name; any other becomes ``-``.
_NOT_IN_A_NAME = re.compile(r"[^A-Za-z0-9_-]")

_TYPED = ("typed", "")
#: What tmux says of :meth:`TmuxTyper.draft`.
_DRAFTS = {"drafted": ("drafted", ""), "changed": ("changed", "")}


def exact(name: str) -> str:
    """A target naming the session ``name`` exactly: tmux reads ``=<name>`` as
    the whole name, never a prefix of another session's."""
    return "=" + name


def session_name(name: str) -> str:
    """The tmux session a window named ``name`` runs in: ``invariant-<name>``.

    tmux refuses ``.`` and ``:`` in a session name; anything but letters,
    digits, ``_`` and ``-`` becomes ``-``, so the name is one tmux keeps as
    given.
    """
    return SESSION_PREFIX + _NOT_IN_A_NAME.sub("-", name)


def where(plan: LaunchPlan) -> str:
    """Where a plan's window runs, as the lines a start prints say it."""
    name = session_name(plan.name)
    return f"a detached tmux session, {name} (tmux attach -t {name} to watch it)"


@dataclass(frozen=True)
class Ran:
    """What one ``tmux`` call answered (``patterns.rst#domain.value-object``)."""

    code: int
    out: str
    err: str


class Tmux:
    """The one way this module runs tmux (``patterns.rst#gof.facade``).

    Finding ``tmux`` on ``PATH``, the environment less ``LAUNCH_UNSET``, the
    timeout and the answer as a :class:`Ran` stand behind one call, ``tmux
    <args>``, the only operation the launcher, the pane finder and the links
    need. ``run`` is ``subprocess.run``, ``which`` finds the program, and
    ``environ`` is the environment tmux is run in, less ``LAUNCH_UNSET``;
    each defaults to this process's own.
    """

    def __init__(self, run: Callable[..., Any] = subprocess.run,
                 which: Callable[[str], str | None] | None = None,
                 environ: Mapping[str, str] | None = None) -> None:
        self.run = run
        self.which = which if which is not None else shutil.which
        self.environ = environ

    def path(self) -> str | None:
        """The ``tmux`` on ``PATH``, or ``None``."""
        return self.which(TMUX)

    def version(self) -> str | None:
        """``tmux -V``'s line (``tmux 3.4``), or ``None`` when tmux is not on
        ``PATH``, cannot be run, or does not say."""
        if self.path() is None:
            return None
        try:
            ran = self("-V")
        except OSError:
            return None
        line = ran.out.strip()
        return line if ran.code == 0 and line else None

    def __call__(self, *args: str) -> Ran:
        """Run ``tmux <args>``. Raises ``OSError`` when tmux cannot be run at all."""
        binary = self.path()
        if binary is None:
            raise FileNotFoundError(TMUX)
        environ = self.environ if self.environ is not None else os.environ
        try:
            proc = self.run(
                [binary, *args],
                capture_output=True,
                text=True,
                check=False,
                timeout=TMUX_TIMEOUT_SECONDS,
                env={k: v for k, v in environ.items() if k not in LAUNCH_UNSET},
            )
        except subprocess.TimeoutExpired:
            return Ran(124, "", f"tmux did not answer within {TMUX_TIMEOUT_SECONDS} s")
        return Ran(proc.returncode, proc.stdout or "", proc.stderr or "")


def literal(text: str) -> str:
    """``text`` as one argument tmux sends as it is.

    tmux reads an argument that ends in ``;`` as the end of a command and
    drops the ``;``; one that ends in ``\\;`` is a literal ``;``. Only that
    last character needs it: everything else in an argument after ``-l`` is
    sent as given.
    """
    return text[:-1] + "\\;" if text.endswith(";") else text


def _refusal(ran: Ran) -> str:
    return ran.err.strip() or f"tmux exited {ran.code}"


@dataclass(frozen=True)
class Pane:
    """A pane of a session invariant named: its tty (``ttys012``), its
    session, its id (``%7``) and whether its process has died
    (``patterns.rst#domain.value-object``)."""

    tty: str
    session: str
    id: str
    dead: bool


class TmuxPanes:
    """The panes of the sessions named ``invariant-``, read from ``tmux list-panes -a``.

    One read query the typer and reader share (:meth:`find`), which also
    answers the oracle scan's ``WindowProbe`` (:meth:`attachable`, ADR-042
    increment 5): the adapter (``patterns.rst#gof.adapter``) of tmux's pane
    listing to that port, which the CLI injects. It stores and writes
    nothing. Whenever tmux cannot say (not installed, no server, a listing
    it refuses) there are no panes, never an error.
    """

    def __init__(self, tmux: Tmux | None = None) -> None:
        self.tmux = tmux if tmux is not None else Tmux()

    def panes(self) -> list[Pane]:
        """Every pane of a session named ``invariant-``; ``[]`` when tmux cannot say."""
        try:
            ran = self.tmux("list-panes", "-a", "-F", PANE_FORMAT)
        except OSError:
            return []
        if ran.code != 0:
            return []
        found = []
        for line in ran.out.splitlines():
            fields = line.split("\t")
            if len(fields) != 4:
                continue
            pane_tty, session, pane_id, dead = fields
            if session.startswith(SESSION_PREFIX):
                found.append(Pane(tty=pane_tty.removeprefix("/dev/"), session=session,
                                  id=pane_id, dead=dead == "1"))
        return found

    def find(self, tty: Any) -> Pane | None:
        """The pane of one of invariant's own sessions on ``tty``, or ``None``.

        ``None`` too for what is not a tty's name, and whenever tmux cannot
        say: not installed, no server, a listing it refuses.
        """
        if not is_tty_name(tty):
            return None
        return next((pane for pane in self.panes() if pane.tty == tty), None)

    def attachable(self) -> dict[str, str]:
        """Each live pane's tty to the session a terminal attaches to it by:
        the oracle scan's ``WindowProbe`` (ADR-042 increment 5)."""
        return {pane.tty: pane.session for pane in self.panes() if not pane.dead}

    def named(self, target: str) -> str | None:
        """The session of invariant's own that ``target`` names, by its name
        (``invariant-<name>``) or the launch name it was made from; ``None``
        for any other, for one whose panes have all died, and whenever tmux
        cannot say."""
        if not target:
            return None
        wanted = {target, session_name(target)}
        return next((pane.session for pane in self.panes()
                     if pane.session in wanted and not pane.dead), None)


class TmuxSessions:
    """invariant's own tmux sessions as the reaper reads and ends them (ADR-042 D5).

    The adapter (``patterns.rst#gof.adapter``) of :class:`TmuxPanes` and the
    :class:`Tmux` runner to the oracle reaper's ``ReapWindows`` port, which
    the CLI injects (increment 6): :meth:`attachable` is the panes' own
    answer, and :meth:`close` ends one session named ``invariant-``, by its
    exact name, and no other (ruling 4). It signals no process: the reaper
    asks it only once the session's Claude has ended.
    """

    def __init__(self, panes: TmuxPanes | None = None) -> None:
        self.panes = panes if panes is not None else TmuxPanes()

    def attachable(self) -> dict[str, str]:
        """Each live pane of invariant's own sessions: its tty to its session."""
        return self.panes.attachable()

    def close(self, name: str) -> bool:
        """``tmux kill-session -t =<name>``: whether a session was ended.

        A name not ``invariant-`` is refused before tmux is asked; a session
        tmux does not have (it ended with its launch file), no tmux and tmux
        that cannot run end nothing.
        """
        if not name.startswith(SESSION_PREFIX) or name == SESSION_PREFIX:
            return False
        try:
            ran = self.panes.tmux("kill-session", "-t", exact(name))
        except OSError:
            return False
        return ran.code == 0


class _Link:
    """What the two links of the chain share (``patterns.rst#gof.chain-of-responsibility``):
    the panes they find a tty among, the link behind them, and asking tmux."""

    def __init__(self, fallback: Any = None, panes: TmuxPanes | None = None) -> None:
        self.fallback = fallback
        self.panes = panes if panes is not None else TmuxPanes()

    def _send(self, pane: Pane, *args: str) -> tuple[str, str] | None:
        """``tmux send-keys -t <pane> <args>``: ``None`` once sent, else why not."""
        return self._ask("send-keys", "-t", pane.id, *args)[1]

    def _ask(self, *args: str) -> tuple[Ran | None, tuple[str, str] | None]:
        try:
            ran = self.panes.tmux(*args)
        except OSError as exc:
            return None, ("failed", str(exc))
        return ran, (None if ran.code == 0 else ("failed", _refusal(ran)))


class TmuxTyper(_Link):
    """Types into the pane of one of invariant's own sessions, by its tty.

    ``TerminalTyper``'s contract: :meth:`type`, :meth:`key` and :meth:`keys`
    answer ``(code, detail)``: ``typed``, ``no_claude`` (the pane's process
    has died), ``unknown_key`` or ``failed``. A tty no such pane holds goes
    to ``fallback``, the typer behind this one, or is ``no_tab`` with none.
    """

    def __init__(self, fallback: Any = None, panes: TmuxPanes | None = None,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        super().__init__(fallback, panes)
        self.sleep = sleep

    def type(self, tty: str, line: str) -> tuple[str, str]:
        """``line`` as literal text, then, after :data:`TYPE_PAUSE_SECONDS`, a Return."""
        pane = self.panes.find(tty)
        if pane is None:
            return self.fallback.type(tty, line) if self.fallback is not None else NO_TAB
        if pane.dead:
            return "no_claude", pane.session
        failed = self._send(pane, "-l", "--", literal(line))
        if failed is not None:
            return failed
        self.sleep(TYPE_PAUSE_SECONDS)
        return self._send(pane, "Enter") or _TYPED

    def draft(self, tty: str, line: str, row: int) -> tuple[str, str]:
        """``line`` as text and no Return: ``drafted``, so whoever asked can look before
        :meth:`keys` sends one (DEC_ADR_038_B198).

        tmux itself asks whether the cursor still stands at the start of the input line in
        ``row``, counted from 0, and pastes only then, both in one call: ``changed`` where it
        does not, and nothing was typed. ``failed`` leaves it open whether the text went out.
        """
        pane = self.panes.find(tty)
        if pane is None:
            return self.fallback.draft(tty, line, row) if self.fallback is not None else NO_TAB
        if pane.dead:
            return "no_claude", pane.session
        ran, failed = self._ask(
            "set-buffer", "-b", DRAFT_BUFFER, "--", literal(line), ";",
            "if-shell", "-F", "-t", pane.id,
            f"#{{&&:#{{==:#{{cursor_x}},{INPUT_COLUMN}}},#{{==:#{{cursor_y}},{row}}}}}",
            f"paste-buffer -p -d -b {DRAFT_BUFFER} -t {pane.id} ; display-message -p drafted",
            f"delete-buffer -b {DRAFT_BUFFER} ; display-message -p changed")
        if failed is not None:
            return failed
        said = ran.out.strip()
        return _DRAFTS.get(said, ("failed", "tmux did not say whether it typed"))

    def key(self, tty: str, name: str) -> tuple[str, str]:
        """One named key (``NAMED_KEYS``), as tmux names it; any other runs nothing."""
        if name not in NAMED_KEYS:
            return "unknown_key", str(name)
        pane = self.panes.find(tty)
        if pane is None:
            return self.fallback.key(tty, name) if self.fallback is not None else NO_TAB
        if pane.dead:
            return "no_claude", pane.session
        return self._send(pane, KEY_NAMES[name]) or _TYPED

    def keys(self, tty: str, names: Sequence[str], text: str = "") -> tuple[str, str]:
        """The moves ``names`` (``MOVE_KEYS``), then ``text`` as literal text,
        then a Return; no names and no text is a lone Return."""
        names = list(names)
        unknown = next((n for n in names if n not in MOVE_KEYS), None)
        if unknown is not None:
            return "unknown_key", str(unknown)
        pane = self.panes.find(tty)
        if pane is None:
            return self.fallback.keys(tty, names, text) if self.fallback is not None else NO_TAB
        if pane.dead:
            return "no_claude", pane.session
        steps: list[list[str]] = []
        if names:
            steps.append([KEY_NAMES[n] for n in names])
        if text:
            steps.append(["-l", "--", literal(text)])
        steps.append(["Enter"])
        for step in steps:
            failed = self._send(pane, *step)
            if failed is not None:
                return failed
        return _TYPED


class TmuxReader(_Link):
    """Reads what the pane of one of invariant's own sessions shows, by its tty.

    ``TerminalReader``'s contract: ``("contents", text)``, the pane's visible
    text (``capture-pane -p``), or ``no_claude`` or ``failed``. A tty no such
    pane holds goes to ``fallback``, or is ``no_tab`` with none.

    Handed ``styled``, it captures with the styles (``-e``) and the text is what
    that function makes of them (DEC_ADR_029_B248).
    """

    def __init__(self, fallback: Any = None, panes: TmuxPanes | None = None,
                 styled: Callable[[str], str] | None = None) -> None:
        super().__init__(fallback, panes)
        self.styled = styled

    def read(self, tty: str) -> tuple[str, str]:
        pane = self.panes.find(tty)
        if pane is None:
            return self.fallback.read(tty) if self.fallback is not None else NO_TAB
        if pane.dead:
            return "no_claude", pane.session
        with_styles = ("-e",) if self.styled is not None else ()
        ran, failed = self._ask("capture-pane", *with_styles, "-p", "-t", pane.id)
        if failed is not None:
            return failed
        return "contents", ran.out if self.styled is None else self.styled(ran.out)


class TmuxLauncher:
    """Opens a window as a detached tmux session running the plan's typed line.

    ``tmux new-session -d -s invariant-<name> -x COLUMNS -y ROWS -c <cwd>
    <typed line>``, through :class:`Tmux`. With no ``tmux`` on ``PATH`` the
    launch is refused before anything runs, naming the fix (ADR-042 D6); a
    session tmux will not start is refused with its reason. Either way the
    error carries the line to run by hand, as ``TerminalLauncher``'s does.
    """

    def __init__(self, tmux: Tmux | None = None) -> None:
        self.tmux = tmux if tmux is not None else Tmux()

    def launch(self, plan: LaunchPlan) -> None:
        name = session_name(plan.name)
        if self.tmux.path() is None:
            raise InvariantError(
                f"no tmux on PATH, and host.launch is tmux, so no window was opened. "
                f"Install it with {INSTALL_FIX}; where it is installed but this process "
                f"cannot find it (an oracle agent), run invariant oracle install, and "
                f"--web for the page; or set host.launch: terminal.\n"
                f"  Run it by hand:\n"
                f"    {plan.by_hand}"
            )
        try:
            ran = self.tmux("new-session", "-d", "-s", name, "-x", str(COLUMNS),
                            "-y", str(ROWS), "-c", plan.cwd, plan.shell_line)
        except OSError as exc:
            raise InvariantError(
                f"tmux could not be run: {exc}\n  Run it by hand:\n    {plan.by_hand}"
            ) from exc
        if ran.code != 0:
            raise InvariantError(
                f"tmux could not start the session {name}: {_refusal(ran)}\n"
                f"  Run it by hand:\n"
                f"    {plan.by_hand}"
            )


def attach(name: str, opener: Callable[[str], None], tmux: Tmux | None = None) -> str:
    """Open a window attached to ``name``, one of invariant's own sessions: the line it ran.

    ``opener`` opens a new terminal window running one line (Terminal's, which
    the CLI hands in); it raises ``InvariantError`` when it cannot. A name not
    ``invariant-`` is refused before tmux is asked (ADR-042 ruling 4), and so
    is one with no tmux on ``PATH``; then tmux is asked that the session
    exists, exactly, and the window runs ``exec env -u TMUX <tmux>
    attach-session -t =<name>``. Closing it hangs up the client, which
    detaches: the session and its Claude go on. Nothing here signals a process.
    """
    tmux = tmux if tmux is not None else Tmux()
    if not name.startswith(SESSION_PREFIX) or name == SESSION_PREFIX:
        raise InvariantError(
            f"{name or 'that'} is not a tmux session invariant launched; only sessions "
            f"named {SESSION_PREFIX}… are attached (ADR-042 ruling 4). Nothing was opened"
        )
    binary = tmux.path()
    if binary is None:
        raise InvariantError(
            f"no tmux on PATH, so {name} cannot be attached; install it with {INSTALL_FIX}. "
            f"Nothing was opened"
        )
    try:
        ran = tmux("has-session", "-t", exact(name))
    except OSError as exc:
        raise InvariantError(f"tmux could not be run: {exc}. Nothing was opened") from exc
    if ran.code != 0:
        raise InvariantError(
            f"tmux has no session {name}: {_refusal(ran)}. Its Claude may have ended. "
            f"Nothing was opened"
        )
    line = "exec " + shlex.join(["env", "-u", TMUX_ENV, binary, "attach-session", "-t",
                                 exact(name)])
    opener(line)
    return line


class TmuxProgram:
    """tmux, the program the tmux launch host needs (DEC_ADR_042_D6, DEC_ADR_042_I7).

    The adapter (``patterns.rst#gof.adapter``) of the :class:`Tmux` runner and
    the Homebrew facade the CLI hands it to the two roles ``cli/onboarding``
    owns: ``doctor``'s probe (``name``, ``fix``, :meth:`probe`) and ``init``'s
    install (the probe, :meth:`installable`, :meth:`install`, ``question``,
    ``manual``). It asks the person nothing; the CLI does.
    """

    name = TMUX
    fix = INSTALL_FIX
    question = INSTALL_QUESTION
    manual = MANUAL_STEP

    def __init__(self, brew: Any, tmux: Tmux | None = None) -> None:
        self.brew = brew
        self.tmux = tmux if tmux is not None else Tmux()

    def probe(self) -> tuple[str, str | None] | None:
        """``(path, version)`` of the ``tmux`` on ``PATH``, the version
        ``None`` where ``tmux -V`` does not say; ``None`` with no tmux."""
        path = self.tmux.path()
        return None if path is None else (path, self.tmux.version())

    def installable(self) -> bool:
        """Whether Homebrew, which installs it, is on ``PATH``."""
        return self.brew.path() is not None

    def install(self) -> int:
        """``brew install tmux``: its exit code."""
        return self.brew.install(TMUX)
