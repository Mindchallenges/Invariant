"""Starting a NEW Claude Code session: the one place this library spawns a host.

A sibling of ``claude_code`` and ``claude_code_telemetry`` rather than a part of
either, because it is a third relationship with the same host. ``claude_code``
*drives* a running host through hooks and installed files; the telemetry module
*reads back* what a host already wrote; this one *starts* a host that does not
exist yet. Each changes for different reasons, and a change to one must not
touch the others (ADR-005 D3).

What Claude Code offers, and what it does not, decides the shape. Its CLI names
a session (``--name``), enables Remote Control on it (``--remote-control
[name]``) and takes the first prompt as a positional argument. It has no flag
for the working directory and none for a new window, so those two are this
module's: a launch file that changes into the project's main checkout and runs
``claude``, started by a shell line typed into a new Terminal window by
AppleScript.

**Quoting happens twice, and each layer has one owner.** The shell line is built
with ``shlex`` — every argument quoted for a POSIX shell, so a note carrying
spaces, colons, a middot, an arrow, an apostrophe or a ``$`` reaches ``claude``
byte for byte. That line is then embedded in an AppleScript string literal,
whose only escapes are the backslash and the double quote. Neither layer
re-implements the other's rules, and the suite proves the composition by
running the line through a real shell and the literal through ``osascript``.

**Nothing here decides anything.** Which session hands off, what the next one
is called and whether the note may be written down are ``domains/session``'s
questions; this module is handed the answers and turns them into a process.
The CLI injects it through one function so a test can replace it, and the
suite does so for every test that reaches the command: no test opens a window.

**The successor starts as a top-level host, not as this one's child.** The
command runs inside a Claude Code session, so its environment carries that
session's markers, and ``osascript`` — a child of it — hands them to a
Terminal.app it starts, which hands them to every window it opens afterwards
(BUG_068). An inherited ``CLAUDE_CODE_CHILD_SESSION`` turns the successor's
transcripts off, an inherited ``COLORTERM=truecolor`` makes it draw colour
the terminal cannot render, and an inherited ``GIT_EDITOR=true`` makes git skip
the editor (BUG_069). ``HOST_MARKERS`` names them, and they are removed
twice: ``env -u`` on the typed line, which cleans the successor even under a
Terminal.app that is already polluted, and from the environment ``osascript``
is run with, which keeps a Terminal.app started by the launch clean for the
windows the user opens by hand. Everything else — the user's own variables and
``HANDOFF_ENV`` — is left as it is.

**Once the successor is running, the old host ends (IDEA_009).** Claude Code
names its own process in ``CLAUDE_PID`` for the tools it runs, and after a
successful launch the CLI hands that pid to a closer of its own
(``cli/host_close``), which joins this module's process facts and tab closer
to the oracle's ``end_then_close_tab``: a ``ps`` check that the pid is still
the same ``claude`` at kill time, a SIGTERM, and once Claude has exited the
Terminal tab closed under the panel Close's rules (BUG_100). This module
supplies the facts (``process_name``, ``process_facts``,
``runs_in_terminal_app``) and ``TerminalTabCloser``; it never decides to end
anything. The CLI reaches the closer through one replaceable function, the
way it reaches the launcher, and the suite replaces it everywhere: no test
signals a process.

**The note never rides the typed line (BUG_075).** ``do script`` TYPES the
line into the new window's tty before its shell has started line editing, and
a tty in canonical mode holds at most ``MAX_CANON`` bytes of one line — 1024
on macOS — so a long note was cut mid-quote and no ``claude`` ever ran. The
plan writes a *launch file* instead: a short ``/bin/sh`` script holding
the whole ``claude`` command, in a private directory outside the project
(``launch_dir``, mode 0700, the file 0600), each named by capital letters alone
so that no user id and no word is in the path (BUG_202, ADR-042 D12): the
launch shell keeps that path on its command line for as long as ``claude``
runs, where a ``pkill -f`` meant for something else would find it. The typed
line only names it —
``exec env -u … INVARIANT_HANDOFF=<token> /bin/sh <launch file>``
— so its length no longer depends on the note, and ``plan_launch`` refuses a
line that would still not fit rather than let the tty cut it. The script
removes itself first, enters the main checkout and then runs ``claude``, so
the note is gone from disk
the moment the successor holds it, and the note stays ONE positional argument
quoted by ``shlex`` exactly as before. It is a file ``/bin/sh`` reads, not
syntax the window's shell parses, so the line means the same in zsh, bash or
fish. A file nobody ran — a launch that failed — is removed by the CLI, and
any older than ``LAUNCH_FILE_TTL_SECONDS`` is swept on the next staging.

**The launch file enters the checkout; the typed line carries no ``cd``
(BUG_129, ADR-005 D8).** ``do script`` types the line before the window's
shell has started, so a start-up step that reads the terminal (oh-my-zsh's
update prompt runs ``read -r -k 1``) can eat its first characters. The line
once began ``cd <main> &&``; with the ``c`` eaten, zsh ran oh-my-zsh's ``d``
(``dirs``), which succeeds without moving, and ``claude`` started in the
home directory. The line now begins with ``exec``, so one missing any of
``exec`` names no command and runs nothing, and one missing more either
fails or runs the launch file, whose ``cd -- <main> || …`` alone decides
the directory. A checkout it cannot enter prints ``LAUNCH_NO_CHECKOUT`` and
exits 1 without running ``claude``.

**The window ends with Claude (IDEA_035), and closes itself (ADR-031 D16).**
The typed line ``exec``-s the launch shell, so the tab's own shell is
replaced and nothing is left at a prompt once Claude exits. The launch file
runs ``claude`` as its child rather than ``exec``-ing it, so it can still
speak after Claude: on a failed start — a non-zero exit up to 128, not an
ending by a signal such as the closer's SIGTERM, within
``LAUNCH_PAUSE_SECONDS`` of starting — and only at a terminal, it prints
``LAUNCH_PAUSE`` and waits for Return, so a start-up error stays readable.
A plan given a terminal-app port (``hosts/terminal_tabs``) then ends the file
with the port's arm lines, which close the tab once it is empty, and marks
the typed line with ``TAB_ENV``, so the closers leave that tab to close
itself. Every path that ran ``claude`` then exits 0. The successor watch finds ``claude`` by its
flags, and the shell's own argv carries none. The by-hand line is never
``exec``-ed, because it is pasted into a shell that is already up.

**A launch counts only once a successor is seen alive.** Terminal accepting
the script proves nothing about what the window then runs, so the CLI asks a
``SuccessorWatch`` — a third seam, beside the launcher and the closer — for a
NEW process whose argv carries ``--name <slug>`` and ``--remote-control
<slug>``, still alive ``SUCCESSOR_GRACE_SECONDS`` after it was first seen,
and running in the main checkout (BUG_129): ``process_cwd`` reads its
directory and ``same_directory`` compares it. One elsewhere, or one whose
directory cannot be read, raises ``SuccessorNotPlaced``; it is named by its
pid and left running, never signalled (ADR-005 D8). Without a placed
successor the handoff fails, and the launching host is never signalled.

**Three callers, one plan (ADR-009 D16).** ``session handoff``, the oracle
dashboard's terminal step and ``oracle start-session`` all build their window
here, so the first prompt is optional, and every plan is checked twice over
by construction: it must enable Remote Control under its name, and it must
carry no flag that leaves Claude's default permission mode
(``PERMISSION_FLAGS``). A first prompt that starts with ``-`` is refused, as
``claude`` would read it as a flag. The typed line also unsets an inherited
``HANDOFF_ENV``, so only a launch that names a note can claim one.
"""

from __future__ import annotations

import calendar
import ctypes
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

from ..core.errors import InvariantError
from ..core.modelline import forbidden_entry
from .claude_code_telemetry import ClaudeCodeTranscripts, claude_home

if TYPE_CHECKING:
    from .terminal_tabs import TerminalTabs

#: The binary looked up on PATH. Resolved, never assumed: a bare ``claude`` in
#: the typed line would be resolved by whatever PATH the NEW window's login
#: shell builds, which is not necessarily the one this command ran under.
CLAUDE_BINARY = "claude"

#: The variable set in front of ``claude`` naming the note the new session was
#: launched to pick up (IDEA_008). A hook subprocess inherits the environment
#: its host was started with, so ``claude_code`` reads it back on the
#: PostToolUse that brackets that host's first ``session start`` or
#: ``session resume``, and the session domain marks exactly that note claimed.
HANDOFF_ENV = "INVARIANT_HANDOFF"

#: What a running Claude Code session sets in its children's environment and a
#: new top-level session must not inherit (BUG_068). Named one by one rather
#: than matched by the ``CLAUDE_CODE_`` prefix, because the same prefix carries
#: the user's own configuration — ``CLAUDE_CODE_USE_BEDROCK``,
#: ``CLAUDE_CODE_MAX_OUTPUT_TOKENS`` and their kin — which the new window's
#: login shell re-exports and the typed line runs AFTER: a prefix strip there
#: would erase the user's settings rather than the parent's markers. ``env -u``
#: takes names, not patterns, and a shell loop over the environment is spelled
#: differently in every shell the window might run. A marker Claude Code adds
#: later leaks until it is listed here, which is the behaviour before the list
#: existed, not a new failure. ``COLORTERM`` is here because Terminal.app never
#: sets it, so in the successor's window it can only be the launcher's.
#: ``CLAUDE_EFFORT`` and ``GIT_EDITOR`` are Claude Code's exports for its own
#: tool shells (BUG_069): the first would pin the successor's effort level (now
#: harmlessly, since every window passes ``--effort``, DEC_ADR_039_D4), and
#: ``GIT_EDITOR=true`` makes git skip the editor, so a ``git commit`` without
#: ``-m`` in the new window would finish silently. Unsetting it lets git fall
#: back to the user's own ``core.editor`` / ``VISUAL`` / ``EDITOR``.
HOST_MARKERS: tuple[str, ...] = (
    "CLAUDECODE",
    "CLAUDE_CODE_ENTRYPOINT",
    "CLAUDE_CODE_EXECPATH",
    "CLAUDE_CODE_CHILD_SESSION",
    "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_CODE_BRIDGE_SESSION_ID",
    "CLAUDE_CODE_SESSION_ATTENDED",
    "CLAUDE_CODE_SSE_PORT",
    "CLAUDE_CODE_MESSAGING_SOCKET",
    "CLAUDE_CODE_MESSAGING_TOKEN",
    "CLAUDE_PID",
    "AI_AGENT",
    "COLORTERM",
    "CLAUDE_EFFORT",
    "GIT_EDITOR",
    "INVARIANT_TAB",
)

#: The variable the typed line sets on a window whose launch file closes its
#: own tab (ADR-031 D16), and its one value. ``claude`` inherits it, so the
#: closers read it from the process's environment and leave the tab alone. It
#: is also one of ``HOST_MARKERS``: a window opened from a self-closing one,
#: or by hand from a Terminal.app a launch started, must not inherit it.
TAB_ENV = "INVARIANT_TAB"
SELF_CLOSING = "self_closing"


#: What the typed line unsets in front of the launch shell: the host markers,
#: and the claim token. A window opened from a host that was itself launched
#: by a handoff inherits that host's token through ``osascript`` and Terminal,
#: and a new session must claim only the note its own launch names (ADR-005
#: D6). ``env -u`` runs before ``env``'s assignments, so a plan that names a
#: token still sets it.
LAUNCH_UNSET: tuple[str, ...] = (*HOST_MARKERS, HANDOFF_ENV)


#: The variable naming the launching Claude Code process, which Claude Code
#: exports to the tools it runs (IDEA_009). It is also one of ``HOST_MARKERS``,
#: for the opposite reason: there it is a value the successor must not inherit,
#: here it is the process this handoff ends. Two concerns, two names, one
#: spelling — a rename on either side must not silently move the other.
HOST_PID_ENV = "CLAUDE_PID"

#: Seconds between a successful launch and the SIGTERM to the launching host.
#: The note is claimed and recorded BEFORE the launch (IDEA_008), so two things
#: are still in flight when the command returns: its output, which the host
#: shows as soon as the tool call ends, and the PostToolUse hook the host runs
#: on that call, which records it. The hook is bounded by the timeout this
#: library installs it with — 15 seconds — after which the host abandons it
#: anyway, so the delay is that budget plus a margin. A shorter one could end
#: the host while its hook is still writing; the suite pins the relation by
#: reading the installed timeout back.
CLOSE_DELAY_SECONDS = 20

#: The longest line the new window's tty accepts in canonical mode, newline
#: included: macOS ``MAX_CANON``. ``do script`` types the line before the
#: window's shell has switched its tty to line editing, so a longer one is cut
#: and the cut line runs nothing (BUG_075). ``plan_launch`` refuses to build a
#: plan whose typed line would not fit.
MAX_CANON = 1024

#: The program that runs the launch file. Named in full, and a program rather
#: than the window's own shell, so the typed line means the same whatever
#: shell the window opens.
LAUNCH_SHELL = "/bin/sh"

#: How long a launch file nobody ran may stay on disk. One the successor ran
#: has already removed itself, and one whose launch failed the CLI removes; this
#: bounds what a crash between the two leaves behind. An hour is far longer
#: than any window takes to open, and far shorter than a note stays useful.
LAUNCH_FILE_TTL_SECONDS = 3600

#: What a launch folder and a launch file are named with (ADR-042 D12). Capital
#: consonants alone: no digit, so no user id can be in a name, and no vowel, so
#: no word is. S, H and P are out (``sh``, ``ssh``, ``php``), and so is X, which
#: marks a preview. Sixteen, one per half-byte of a digest.
LAUNCH_LETTERS = "BCDFGJKLMNQRTVWZ"

#: The letters of a launch folder's name, 64 bits of a digest, and of a launch
#: file's, 32 random ones.
LAUNCH_DIR_LETTERS = 16
LAUNCH_FILE_LETTERS = 8

#: The name a preview gives the launch file: as long as a real one, never one.
LAUNCH_FILE_PREVIEW = "X" * LAUNCH_FILE_LETTERS

#: How many taken names a staging draws past before it gives up.
LAUNCH_FILE_ATTEMPTS = 100

#: A launch file's name, today's or that of versions before BUG_202: the only
#: names the sweep touches.
_LAUNCH_FILE_NAME = re.compile(
    rf"[{LAUNCH_LETTERS}]{{{LAUNCH_FILE_LETTERS}}}|handoff-.*\.sh", re.DOTALL)

#: Seconds to wait for the successor ``claude`` to appear after the launch: a
#: Terminal window opening and its login shell starting, which can be slow
#: under a heavy shell profile.
SUCCESSOR_TIMEOUT_SECONDS = 15

#: Seconds a successor must stay alive after it is first seen. A ``claude``
#: that refuses its arguments or its login exits within this, and a handoff to
#: it is a handoff to nothing.
SUCCESSOR_GRACE_SECONDS = 3

#: Seconds between two reads of the process table while waiting.
SUCCESSOR_POLL_SECONDS = 0.5

#: What the launch file prints when ``claude`` failed, before it waits for
#: Return (IDEA_035). ``%s`` is the exit status.
LAUNCH_PAUSE = "claude exited with status %s. Press Return to close this window."

#: Seconds after its start within which a failed ``claude`` is a failed start,
#: the only failure the launch file pauses for (ADR-031 D16). A later failure
#: is a crash mid-session, and its window closes like any other.
LAUNCH_PAUSE_SECONDS = 30

#: What the launch file prints when it cannot enter the main checkout, and so
#: runs no ``claude`` (BUG_129). ``%s`` is the checkout's path.
LAUNCH_NO_CHECKOUT = "invariant: cannot enter the main checkout %s; claude was not started."


@dataclass(frozen=True)
class LaunchPlan:
    """Everything a launch will do, computed before anything is done.

    ``--dry-run`` prints exactly this, so what is shown and what would run are
    one value rather than two renderings that could disagree.

    A plan cannot be built without Remote Control: ``argv`` must carry
    ``--remote-control <name>``, the way a successor is reached from the phone
    the handoff was usually started from. Construction refuses one that does
    not, so no later edit to ``plan_launch`` can drop it silently.
    """

    #: What ``claude`` receives: the binary, the documented flags, the note.
    argv: tuple[str, ...]
    #: The directory the new session starts in — the main checkout.
    cwd: str
    #: The line typed into the new window: ``exec env -u <marker> ...
    #: [NAME=value ...] /bin/sh <launch_file>``, quoted for a POSIX shell.
    #: It carries no note, so its length does not grow with one; it replaces
    #: the window's shell, so the window ends with Claude (IDEA_035); and it
    #: carries no ``cd``, which the launch file does (BUG_129).
    shell_line: str
    #: The script ``osascript`` runs to type ``shell_line`` into a new window.
    applescript: str
    #: Variables set for ``claude`` alone, as ``(name, value)`` pairs. Empty
    #: where nothing has been recorded for the new session to claim.
    env: tuple[tuple[str, str], ...] = ()
    #: The session name, given to ``--name`` and ``--remote-control`` alike.
    name: str = ""
    #: The launch file ``shell_line`` runs: the whole ``claude`` command.
    launch_file: str = ""
    #: What the launch file holds. Written to ``launch_file`` only when the
    #: plan was staged.
    script: str = ""
    #: Whether ``launch_file`` was written. A preview — a dry run, a refusal —
    #: writes nothing, and names the file a real run would write.
    staged: bool = False
    #: The same command as one self-contained line, the note inline, to run by
    #: hand in a shell that is already up — where line editing, not the tty,
    #: reads the input, so its length does not matter.
    by_hand: str = ""

    def __post_init__(self) -> None:
        require_remote_control(self.argv, self.name)
        require_default_permissions(self.argv)

    def discard(self) -> None:
        """Remove the launch file, if this plan wrote one and it is still there."""
        if self.staged and self.launch_file:
            Path(self.launch_file).unlink(missing_ok=True)


def require_remote_control(argv, name: str) -> None:
    """Refuse an argv that does not enable Remote Control under ``name``.

    The pair must be adjacent and the name non-empty: ``--remote-control``
    takes an OPTIONAL value, so a bare flag followed by anything else would
    name the session after whatever came next.
    """
    argv = tuple(argv)
    pairs = set(pairwise(argv))
    if not name or ("--remote-control", name) not in pairs:
        raise InvariantError(
            f"a launch must enable Remote Control: the command carries "
            f"no '--remote-control {name or '<name>'}'"
        )


#: The flags that would start ``claude`` in a permission mode other than its
#: default (ADR-009 D16). No launch this module plans carries one: every
#: permission prompt of a window the oracle opens reaches the person.
PERMISSION_FLAGS: tuple[str, ...] = (
    "--dangerously-skip-permissions",
    "--allow-dangerously-skip-permissions",
    "--permission-mode",
)


def require_default_permissions(argv) -> None:
    """Refuse an argv that carries any of ``PERMISSION_FLAGS``, in either spelling.

    Checked where ``require_remote_control`` is, on every ``LaunchPlan``, so
    no caller and no later edit to ``plan_launch`` can add one silently.
    """
    for word in argv:
        for flag in PERMISSION_FLAGS:
            if word == flag or str(word).startswith(f"{flag}="):
                raise InvariantError(
                    f"a launch runs claude in its default permission mode only; "
                    f"the command carries {flag}"
                )


def require_prompt_is_not_a_flag(prompt: str) -> None:
    """Refuse a first prompt ``claude`` would parse as an option.

    The prompt is a positional argument, and ``claude`` reads a word that
    starts with ``-`` as a flag wherever it stands, so a prompt such as
    ``--dangerously-skip-permissions`` would change how the window runs
    rather than what it is asked. A prompt that only mentions a flag is data.
    """
    if prompt.startswith("-"):
        raise InvariantError(
            "the first prompt starts with '-', and claude would read it as a "
            "flag, not a prompt; reword its start"
        )


def require_allowed_model(model: str | None, forbidden=()) -> None:
    """Refuse a window model ``claude`` would misread, or one the list forbids.

    The launch half of the user's ruling 4 (DEC_ADR_030_D6): ``model`` is
    given to ``--model`` as one word, so a blank one, one with a line break
    or a space, and one that starts with ``-`` are refused before a plan is
    built, and so is one ``forbidden`` holds (``core/modelline.forbidden_entry``).
    ``None`` is no ``--model`` at all.
    """
    if model is None:
        return
    if not model.strip() or model.startswith("-") or len(model.split()) != 1:
        raise InvariantError(
            f"the window model must be one word that does not start with '-', got {model!r}"
        )
    entry = forbidden_entry(model, forbidden)
    if entry is not None:
        raise InvariantError(
            f"the window would run on {model}, and the forbidden-model list forbids it "
            f"(it holds {entry!r}); choose another model, or change host.forbidden_models"
        )


#: The effort levels ``claude --effort`` takes, lowest first (DEC_ADR_039_D1,
#: DEC_ADR_039_I1). The host's vocabulary, never the engine's: a level is
#: compared by its position here, and any other text is refused naming these.
EFFORT_LEVELS: tuple[str, ...] = ("low", "medium", "high", "xhigh", "max")


def require_known_effort(level, where: str = "the effort level") -> str:
    """``level`` when the host knows it; otherwise refused, naming the levels.

    ``where`` says where the level came from (``host.window_effort``,
    ``host.tier_effort.deep``, the person's choice), so the refusal points at
    the setting to change. A known level is one word, so it can never be read
    as another flag.
    """
    if isinstance(level, str) and level in EFFORT_LEVELS:
        return level
    raise InvariantError(
        f"{where} is {level!r}, which is not an effort level claude knows; its "
        f"levels, lowest first, are {', '.join(EFFORT_LEVELS)}"
    )


class Launcher(Protocol):
    """The seam the CLI is handed. A test passes a recorder."""

    def launch(self, plan: LaunchPlan) -> None: ...


def host_platform() -> str:
    """``sys.platform``, behind a name a test can replace."""
    return sys.platform


def resolve_claude() -> str | None:
    """The ``claude`` on this process's PATH, or ``None``."""
    return shutil.which(CLAUDE_BINARY)


def applescript_string(text: str) -> str:
    """``text`` as an AppleScript string literal.

    AppleScript has two escapes inside a double-quoted literal — ``\\\\`` and
    ``\\"`` — and the backslash must be doubled FIRST, or the backslash added
    in front of each quote would itself be doubled. Everything else, including
    non-ASCII, is literal: ``osascript`` reads its ``-e`` argument as UTF-8.
    """
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def without_host_markers(environ: dict[str, str]) -> dict[str, str]:
    """``environ`` with every ``HOST_MARKERS`` name removed, nothing else."""
    return {key: value for key, value in environ.items() if key not in HOST_MARKERS}


def user_folder(uid: int) -> str:
    """The launch folder's name for the user ``uid``, which it does not hold.

    One name per user, the same every time: on a shared temporary root a name
    all users share would be the first one's. It is a digest of the id spelled
    in :data:`LAUNCH_LETTERS`, so it hides nothing from somebody who computes
    it and only keeps the id, and every other digit, out of the path.
    """
    digest = hashlib.sha256(f"invariant launch files of user {uid}".encode()).hexdigest()
    return "".join(LAUNCH_LETTERS[int(half, 16)] for half in digest[:LAUNCH_DIR_LETTERS])


def launch_dir() -> Path:
    """Where launch files are written: private to this user, outside any tree.

    Under the system temporary directory — per user on macOS — and never under
    the project, so a launch file, which holds the note, cannot be committed.
    A function, so a test can point it somewhere of its own.
    """
    return Path(tempfile.gettempdir()) / user_folder(os.getuid())


def _is_own_directory(path: Path) -> bool:
    """Whether ``path`` itself, no link, is a directory this user owns.

    Raises ``FileNotFoundError`` where there is nothing.
    """
    info = os.lstat(path)
    return stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()


def _private_launch_dir() -> Path:
    """``launch_dir()``, created mode 0700 and proved to be this user's own.

    A directory under a shared temporary root could have been made by someone
    else, or be a link to somewhere else; a note is not written into either.
    Stale launch files are swept on the way, in the folder of earlier versions
    beside it too.
    """
    path = launch_dir()
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not _is_own_directory(path):
        raise InvariantError(
            f"refusing to write the handoff note under {path}: it is not a "
            f"directory this user owns"
        )
    os.chmod(path, 0o700)
    sweep_launch_files(path)
    _sweep_former_dir(path.parent)
    return path


def _sweep_former_dir(parent: Path) -> None:
    """Sweep the launch folder of versions before BUG_202, beside today's.

    Its name holds the user id, so it is only ever read here, never made and
    never put on a command line. A link, or a folder another user owns, is
    left alone.
    """
    former = parent / f"invariant-handoff-{os.getuid()}"
    try:
        own = _is_own_directory(former)
    except FileNotFoundError:
        return
    if own:
        sweep_launch_files(former)


def sweep_launch_files(path: Path, now: float | None = None) -> list[Path]:
    """Remove launch files in ``path`` older than ``LAUNCH_FILE_TTL_SECONDS``.

    Returns what was removed. Only this module's own names, today's and those
    of earlier versions (:data:`_LAUNCH_FILE_NAME`), are touched, the age is
    the entry's own and never that of a file it links to, and a file that
    vanishes mid-sweep is not an error.
    """
    cutoff = (time.time() if now is None else now) - LAUNCH_FILE_TTL_SECONDS
    removed = []
    for item in path.iterdir():
        if not _LAUNCH_FILE_NAME.fullmatch(item.name):
            continue
        try:
            if os.lstat(item).st_mtime < cutoff:
                item.unlink()
                removed.append(item)
        except FileNotFoundError:
            continue
    return removed


def _file_name() -> str:
    """A launch file's name: random letters, never a digit or a word."""
    return "".join(secrets.choice(LAUNCH_LETTERS) for _ in range(LAUNCH_FILE_LETTERS))


def _new_launch_file(directory: Path) -> tuple[int, Path]:
    """A new empty file in ``directory``, open for writing, and its path.

    Created 0600 and exclusively, as ``mkstemp`` does: nobody else can have it
    open, or have put a link where it lands. ``mkstemp`` itself is not used
    because its random names hold digits (ADR-042 D12).
    """
    for _ in range(LAUNCH_FILE_ATTEMPTS):
        path = directory / _file_name()
        try:
            return os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), path
        except FileExistsError:
            continue
    raise InvariantError(f"no free name for a launch file under {directory}")


def launch_script(launch_file: str, argv: tuple[str, ...], cwd: Path | str,
                  arm: tuple[str, ...] = ()) -> str:
    """The launch file: remove itself, enter ``cwd``, run ``claude``, pause only on a failed start.

    ``rm`` comes first, so the note leaves the disk before ``claude`` starts;
    ``/bin/sh`` already holds the file open and reads the rest from that open
    file. The file then changes into ``cwd`` ITSELF (BUG_129): the typed line
    carries no ``cd``, so where ``claude`` starts never depends on that line
    arriving whole. A ``cd`` that fails prints :data:`LAUNCH_NO_CHECKOUT` and
    exits 1 without running ``claude``; the non-zero status is what keeps the
    window and its message under a default Terminal profile. The note is one
    ``shlex``-quoted positional argument, exactly as on the typed line before
    BUG_075. ``claude`` is the shell's child, not its replacement (IDEA_035):
    a non-zero exit up to 128, at a terminal, prints :data:`LAUNCH_PAUSE` and
    waits for Return, so the window that ends with Claude does not take a
    start-up error with it, but only within :data:`LAUNCH_PAUSE_SECONDS` of
    the start (ADR-031 D16). A status above 128 is an ending by a signal (the
    closer's SIGTERM, a closed window) and never waits. Then the ``arm``
    lines, a terminal-app port's, run whatever ``claude`` returned. Every path
    that ran ``claude`` exits 0.
    """
    where = str(cwd)
    refusal = shlex.quote(LAUNCH_NO_CHECKOUT % where)
    return "\n".join(
        [
            "#!/bin/sh",
            f"rm -f -- {shlex.quote(launch_file)}",
            f"cd -- {shlex.quote(where)} || {{ printf '%s\\n' {refusal} >&2; exit 1; }}",
            "started=$(date +%s)",
            shlex.join(argv),
            "status=$?",
            ('if [ "$status" -ne 0 ] && [ "$status" -le 128 ] && [ -t 0 ] '
             f'&& [ $(( $(date +%s) - started )) -le {int(LAUNCH_PAUSE_SECONDS)} ]; then'),
            "    stty sane 2>/dev/null",
            f"    printf '\\n{LAUNCH_PAUSE}\\n' \"$status\"",
            "    read -r _",
            "fi",
            *arm,
            "exit 0",
            "",
        ]
    )


def plan_launch(
    claude: str,
    name: str,
    note: str | None,
    cwd: Path | str,
    token: str | None = None,
    *,
    stage: bool = True,
    model: str | None = None,
    forbidden=(),
    effort: str | None = None,
    tabs: TerminalTabs | None = None,
    resume: str | None = None,
    self_closing: bool = False,
) -> LaunchPlan:
    """The command, the launch file, the typed line and the script, for one handoff.

    ``--name`` and ``--remote-control`` both carry the name, so the session is
    the same thing in the terminal title, the session picker and the Remote
    Control list. The note is the LAST argument and is positional: that is the
    initial prompt. ``--remote-control`` takes an optional value, so the name
    is given to it explicitly rather than left for the note to be read as.
    ``LaunchPlan`` refuses an argv without that pair, and one that carries a
    permission flag (``PERMISSION_FLAGS``).

    ``note`` is the first prompt, and is optional: ``None`` or an empty
    string starts ``claude`` with no prompt (``oracle start-session``, ADR-009
    D16). One that starts with ``-`` is refused, because ``claude`` would read
    it as a flag.

    ``token`` names the recorded note, and is set as ``HANDOFF_ENV`` in front
    of the launch shell — a prefix assignment through ``env``, so it reaches
    that process, the ``claude`` it becomes and the hooks that spawns, and not
    the window's shell. ``None`` sets nothing, and an inherited token is
    unset: a launch that recorded no note has no note to name.

    The launch shell is run through ``env``, which first unsets
    ``LAUNCH_UNSET``. It is a program rather than shell syntax, so the line
    means the same in whichever shell the window opens, and an unset name is
    not an error.

    The typed line starts with ``exec`` and carries no ``cd`` (BUG_129): the
    launch file enters ``cwd`` itself. ``do script`` types the line before the
    window's shell has started, so a start-up step that reads the terminal
    (an update prompt, a ``read`` in an rc file) can eat its first
    characters; a line that has lost any of ``exec`` names no command and
    runs nothing, where ``d <main> && …`` once ran ``claude`` in the home
    directory. The by-hand line still starts with ``cd``: it is pasted into a
    shell that is already up, where nothing eats it.

    ``model`` is the window's model, given to ``--model`` before the note
    (DEC_ADR_030_D6); ``None`` passes none, and the window takes the host's
    own default. One that ``forbidden`` holds is refused
    (``require_allowed_model``).

    ``effort`` is the window's effort level, given to ``--effort`` right
    after the model (DEC_ADR_039_D4); ``None`` passes none. One the host does
    not know is refused before any plan is built (``require_known_effort``).

    ``tabs`` is the terminal-app port the window's tab closes itself through
    (ADR-031 D16): its ``arm_lines`` end the launch file, and, when it has
    any, the typed line sets ``TAB_ENV`` so the closers leave the tab to it.
    ``None`` (or a port with no lines) writes neither: the window behaves as
    before. ``self_closing`` marks the typed line with ``TAB_ENV`` with
    nothing armed, for a window whose host ends it with the launch file: a
    tmux session ends with its command (DEC_ADR_042_D3), so its closers
    leave it to do so too.

    ``resume`` is a host session id: the window resumes that conversation
    (``claude --resume <id>``, first on the line) instead of starting a new
    one, and the note is the first message sent into it. The oracle reopens a
    crashed chained window this way (ADR-038 D10); ``None`` starts afresh.

    ``stage`` writes the launch file. ``False`` builds a preview that writes
    nothing and names a file a real run would create. A typed line over
    ``MAX_CANON`` — only a very long launch-directory path can make one now —
    is refused before anything is written.
    """
    if note:
        require_prompt_is_not_a_flag(note)
    require_allowed_model(model, forbidden)
    if effort is not None:
        require_known_effort(effort, "the window's effort level")
    argv = (claude, *(("--resume", resume) if resume else ()),
            "--name", name, "--remote-control", name,
            *(("--model", model) if model is not None else ()),
            *(("--effort", effort) if effort is not None else ()), *((note,) if note else ()))
    require_remote_control(argv, name)
    env = ((HANDOFF_ENV, token),) if token else ()
    arm = tuple(tabs.arm_lines()) if tabs is not None else ()
    marks = ((TAB_ENV, SELF_CLOSING),) if arm or self_closing else ()
    unset = "".join(f"-u {marker} " for marker in LAUNCH_UNSET)
    assign = "".join(f"{key}={shlex.quote(value)} " for key, value in env)
    by_hand = f"cd {shlex.quote(str(cwd))} && env {unset}{assign}" + shlex.join(argv)
    # The typed line replaces the window's shell (IDEA_035); the by-hand line
    # runs in a shell somebody is still using, so it never does. The typed
    # line enters no directory: the launch file does (BUG_129).
    prefix = f"exec env {unset}" + "".join(f"{k}={v} " for k, v in marks) + assign

    # The preview path is exactly as long as a staged one, so the length check
    # below runs before anything is written and holds for the staged line too.
    launch_file = launch_dir() / LAUNCH_FILE_PREVIEW
    typed = len((prefix + shlex.join((LAUNCH_SHELL, str(launch_file))) + "\n").encode())
    if typed > MAX_CANON:
        raise InvariantError(
            f"the line typed into the new window would be {typed} bytes, and a "
            f"terminal accepts {MAX_CANON}; the launch directory's path is too "
            f"long to launch from. Run it by hand:\n    {by_hand}"
        )
    if stage:
        fd, launch_file = _new_launch_file(_private_launch_dir())
        script = launch_script(str(launch_file), argv, cwd, arm)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(script)
    else:
        script = launch_script(str(launch_file), argv, cwd, arm)
    shell_line = prefix + shlex.join((LAUNCH_SHELL, str(launch_file)))

    applescript = "\n".join(
        [
            'tell application "Terminal"',
            "    activate",
            f"    do script {applescript_string(shell_line)}",
            "end tell",
        ]
    )
    return LaunchPlan(
        argv=argv,
        cwd=str(cwd),
        shell_line=shell_line,
        applescript=applescript,
        env=env,
        name=name,
        launch_file=str(launch_file),
        script=script,
        staged=stage,
        by_hand=by_hand,
    )


class TerminalLauncher:
    """Opens a new macOS Terminal window running the plan's shell line.

    ``osascript`` is given the script as ONE argument, with no shell between
    this process and it, so the only quoting in play is the two layers the plan
    already applied. It runs without ``HOST_MARKERS``: a Terminal.app that this
    call starts takes ``osascript``'s environment, and keeps it for every window
    it opens until it is quit.
    """

    def launch(self, plan: LaunchPlan) -> None:
        proc = subprocess.run(
            ["osascript", "-e", plan.applescript],
            capture_output=True,
            text=True,
            check=False,
            env=without_host_markers(dict(os.environ)),
        )
        if proc.returncode != 0:
            raise InvariantError(
                f"osascript could not open a Terminal window: "
                f"{(proc.stderr or proc.stdout).strip() or 'no reason given'}\n"
                f"  Run it by hand:\n"
                f"    {plan.by_hand}"
            )


def host_pid(environ) -> int | None:
    """The launching Claude Code process named by ``HOST_PID_ENV``, or ``None``.

    Only a positive integer names a process. ``0`` and a negative value are
    refused rather than passed on, because ``kill`` reads both as a process
    GROUP — a signal to every process the user owns, in the ``-1`` case.
    """
    raw = (environ.get(HOST_PID_ENV) or "").strip()
    if not raw.isdigit():
        return None
    pid = int(raw)
    return pid if pid > 0 else None


def is_claude_process_name(name: str | None) -> bool:
    """Whether ``ps -o comm=`` output names a ``claude`` executable.

    Linux prints the bare name and macOS may print the full path, so the last
    path component is compared, exactly.
    """
    if not name:
        return False
    return name.strip().rsplit("/", 1)[-1] == CLAUDE_BINARY


def process_name(pid: int) -> str | None:
    """``ps -o comm=`` for ``pid``, or ``None`` when there is no such process."""
    try:
        proc = subprocess.run(
            ["ps", "-p", str(int(pid)), "-o", "comm="],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    name = (proc.stdout or "").strip()
    return name if proc.returncode == 0 and name else None


#: The ``ps -o lstart`` spelling of a process's start, which Claude Code's
#: per-process record repeats as ``procStart``, in UTC. Parsed in the C
#: locale's names; a start in any other spelling is not compared at all.
LSTART_FORMAT = "%a %b %d %H:%M:%S %Y"

#: The zone ``ps`` prints ``lstart`` in for :func:`process_facts`. Claude
#: Code writes ``procStart`` in UTC while ``ps`` prints the machine's local
#: time (BUG_086), so ``ps`` is run with ``TZ=UTC`` and both sides spell one
#: instant one way. Neither side is ever converted between zones.
PS_ZONE = "UTC"

#: A per-process record larger than this is not a record this module knows.
#: The real ones are well under a kilobyte.
MAX_RECORD_BYTES = 64 * 1024

_LSTART = re.compile(r"^(\w{3}\s+\w{3}\s+\d{1,2}\s+\d{1,2}:\d{2}:\d{2}\s+\d{4})\s+(.*)$")


def process_start_token(text) -> str | None:
    """A process start in one spelling, ``YYYY-MM-DDTHH:MM:SS``, or ``None``.

    The record's ``procStart`` and ``ps -o lstart`` both print the start as
    ``Sun Oct  5 09:00:00 2026``, padded differently, and both in UTC: the
    record is written so, and :func:`process_facts` runs ``ps`` with
    ``TZ=UTC``. Both sides go through this, so the oracle compares two
    equal-or-not tokens and never parses a date. A spelling this does not
    read, such as another locale's, is ``None``: not comparable, rather than
    different.
    """
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        parsed = time.strptime(" ".join(text.split()), LSTART_FORMAT)
    except ValueError:
        return None
    # A UTC wall-clock reading, as both sides print it. It is a token for
    # equality, never a time this library reckons with.
    return time.strftime("%Y-%m-%dT%H:%M:%S", parsed)


@dataclass(frozen=True)
class HostProcessRecord:
    """One of Claude Code's per-process records, the fields the oracle reads.

    ``started`` is epoch seconds (the record's ``startedAt`` is
    milliseconds). ``start`` is the record's ``procStart`` as a
    :func:`process_start_token`, the guard against a reused pid. ``status``
    is Claude Code's own word for what the process is doing (``busy``,
    ``idle``, ``waiting`` as seen so far), passed on as written: the oracle
    decides what it means (BUG_087).
    """

    session_id: str
    pid: int
    name: str | None = None
    cwd: str | None = None
    started: float | None = None
    start: str | None = None
    status: str | None = None


@dataclass(frozen=True)
class ProcessFacts:
    """What one ``ps`` says about a live pid: is it ``claude``, when it
    started, and the terminal it runs on (``None`` when it has none).

    ``started`` is the same start as epoch seconds, for a caller that must
    order it against another time rather than compare it for equality: an
    attention pid is that host's only while its process started before the
    host's last write (BUG_099).
    """

    is_host: bool
    start: str | None = None
    tty: str | None = None
    started: float | None = None


def _epoch_of(token: str | None) -> float | None:
    """A :func:`process_start_token` as epoch seconds; it is spelled in UTC."""
    if token is None:
        return None
    return float(calendar.timegm(time.strptime(token, "%Y-%m-%dT%H:%M:%S")))


def process_facts(pid: int) -> ProcessFacts | None:
    """``ps -o tty=,lstart=,comm=`` for ``pid``, or ``None`` when it cannot say.

    One process-table read answers all three questions. ``comm`` is last
    because it may hold spaces (a full path), and ``lstart`` is a fixed five
    words; a line whose start does not read still answers the name and tty.
    ``ps`` runs in this process's environment with ``TZ`` set to
    :data:`PS_ZONE`, so its start is spelled as the record's ``procStart``.
    """
    try:
        proc = subprocess.run(
            ["ps", "-o", "tty=,lstart=,comm=", "-p", str(int(pid))],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            env={**os.environ, "TZ": PS_ZONE},
        )
    except (OSError, subprocess.SubprocessError):
        return None
    line = (proc.stdout or "").strip()
    return _facts_in(line) if proc.returncode == 0 and line else None


def _facts_in(line: str) -> ProcessFacts:
    """The facts in one line of ``ps -o tty=,lstart=,comm=``."""
    tty, _, rest = line.partition(" ")
    rest = rest.strip()
    match = _LSTART.match(rest)
    start, name = (process_start_token(match.group(1)), match.group(2)) if match else (None, rest)
    return ProcessFacts(
        is_host=is_claude_process_name(name),
        start=start,
        tty=None if tty in ("?", "??") else tty,
        started=_epoch_of(start),
    )


def facts_of_all(pids: Iterable[int]) -> dict[int, ProcessFacts]:
    """:func:`process_facts` of each of ``pids``, from one ``ps`` (DEC_ADR_050_D7).

    A pid that is not in the answer is one ``ps`` said nothing of; its caller asks for
    it alone, or takes it as unknown.
    """
    wanted = sorted({int(pid) for pid in pids})
    if not wanted:
        return {}
    try:
        proc = subprocess.run(
            ["ps", "-o", "pid=,tty=,lstart=,comm=", "-p", ",".join(map(str, wanted))],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
            env={**os.environ, "TZ": PS_ZONE},
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    found = {}
    for line in (proc.stdout or "").splitlines():
        pid, _, rest = line.strip().partition(" ")
        if pid.isdigit() and int(pid) in wanted and rest.strip():
            found[int(pid)] = _facts_in(rest.strip())
    return found


#: ``proc_pidinfo``'s question for where a process works, how long its answer is, and where in it the
#: path stands (``<sys/proc_info.h>``: a ``vnode_info`` of 152 bytes, then the path, for the working
#: directory and then for the root).
_PATHS_OF_A_PROCESS, _PATHS_SIZE, _PATH_AT, _PATH_SIZE = 9, 2352, 152, 1024


def _cwd_from_the_kernel(pid: int) -> str | None:
    """The working directory of ``pid`` as a Mac's kernel says it, asked for in this
    process: a few microseconds, where ``lsof`` takes a tenth of a second. ``None``
    where it does not answer in full."""
    try:
        said = ctypes.create_string_buffer(_PATHS_SIZE)
        length = ctypes.CDLL(None).proc_pidinfo(
            int(pid), _PATHS_OF_A_PROCESS, ctypes.c_uint64(0), said, _PATHS_SIZE)
    except (AttributeError, OSError, TypeError, ValueError, ctypes.ArgumentError):
        return None
    if length != _PATHS_SIZE:
        return None
    path = os.fsdecode(said.raw[_PATH_AT:_PATH_AT + _PATH_SIZE].split(b"\0", 1)[0])
    return path if path.startswith("/") else None


def process_cwd(pid: int) -> str | None:
    """The working directory of ``pid``, or ``None`` when nobody can say.

    A Mac's kernel says it (:func:`_cwd_from_the_kernel`). Elsewhere, and where it does not
    answer, ``lsof`` is asked.

    ``lsof -a -p PID -d cwd -Fn`` reads one file descriptor of one process
    the user owns: no privilege, about a tenth of a second. Its field output
    names the path on the line that starts with ``n``. Only an absolute path
    is an answer; anything else, a refusal or no ``lsof`` at all, is "cannot
    say", never a guess (BUG_099).
    """
    try:
        proc = subprocess.run(
            ["lsof", "-a", "-p", str(int(pid)), "-d", "cwd", "-Fn"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    for line in (proc.stdout or "").splitlines():
        if line.startswith("n/"):
            return line[1:]
    return None


def _record(path: Path, platform: str) -> HostProcessRecord | None:
    """One ``<pid>.json``, or ``None`` when it is not in the shape known here.

    Required: a JSON object whose ``pid`` is the positive integer the file is
    named after, and a non-empty ``sessionId``. A ``pidDomain`` other than
    this platform names a pid in another process namespace, which this
    machine's ``kill`` would misread. Everything else is optional and read
    only when it has the expected type.
    """
    try:
        if path.stat().st_size > MAX_RECORD_BYTES:
            return None
        body = json.loads(path.read_bytes())
    except (OSError, ValueError):
        return None
    if not isinstance(body, dict):
        return None
    pid = body.get("pid")
    session_id = body.get("sessionId")
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0 or str(pid) != path.stem:
        return None
    if not isinstance(session_id, str) or not session_id:
        return None
    domain = body.get("pidDomain")
    if domain is not None and domain != platform:
        return None
    started = body.get("startedAt")
    started_ok = isinstance(started, (int, float)) and not isinstance(started, bool)
    name, cwd, status = body.get("name"), body.get("cwd"), body.get("status")
    return HostProcessRecord(
        session_id=session_id,
        pid=pid,
        name=name if isinstance(name, str) else None,
        cwd=cwd if isinstance(cwd, str) else None,
        started=started / 1000.0 if started_ok else None,
        start=process_start_token(body.get("procStart")),
        status=status if isinstance(status, str) else None,
    )


def read_host_processes(home: Path, platform: str) -> list[HostProcessRecord]:
    """Every well-formed per-process record under ``<home>/sessions``.

    These are Claude Code internals, not a contract, so the reader is strict
    about shape and loud about being unusable: no directory raises
    ``FileNotFoundError``, and files of which none parse raise ``ValueError``.
    The caller reads either as "source not used", never as "host gone". An
    empty directory is a source with nothing running. Only ``<digits>.json``
    is opened: the ``<pid>.<hash>.key`` files beside them are never read.
    """
    directory = home / "sessions"
    if not directory.is_dir():
        raise FileNotFoundError("no sessions directory in the Claude Code home")
    candidates = [
        p for p in sorted(directory.glob("*.json")) if p.stem.isdigit() and p.is_file()
    ]
    records = [r for r in (_record(p, platform) for p in candidates) if r is not None]
    if candidates and not records:
        raise ValueError(
            f"{len(candidates)} per-process records, none in the expected shape"
        )
    return records


class ClaudeCodeProbe:
    """What the oracle needs to know about Claude Code, and nothing else.

    The oracle's scan defines the shape it reads — a project's transcripts,
    whether a live pid is still the host, the per-process records, what
    ``ps`` says about a pid, the working directory ``lsof`` reads for a
    pid no record describes (BUG_099), and which of
    :data:`INHERITED_MARKERS` a host inherited from Terminal.app (IDEA_035)
    — and the CLI injects this. It imports
    nothing from ``oracle/``, so no ``hosts -> oracle`` arrow exists (ADR-007
    D6, D11): the host answers questions, the layer above asks them.
    """

    def __init__(
        self, home: Path | None = None, name_of=None, facts_of=None, platform=None,
        cwd_of=None, env_of=None,
    ) -> None:
        self.home = home
        self.name_of = name_of if name_of is not None else process_name
        self.facts_of = facts_of if facts_of is not None else process_facts
        self.platform = platform if platform is not None else host_platform
        self.cwd_of = cwd_of if cwd_of is not None else process_cwd
        #: ``None`` reads with :func:`process_environment_markers`, looked up
        #: when asked, so the suite's guard stands in for it.
        self.env_of = env_of

    def transcripts(self, root: Path) -> ClaudeCodeTranscripts:
        return ClaudeCodeTranscripts(origin=Path(root), home=self.home)

    def is_host_process(self, pid: int) -> bool:
        return is_claude_process_name(self.name_of(pid))

    def host_processes(self) -> list[HostProcessRecord]:
        home = self.home if self.home is not None else claude_home()
        return read_host_processes(Path(home), self.platform())

    def process_facts(self, pid: int) -> ProcessFacts | None:
        return self.facts_of(pid)

    def facts_of_all(self, pids: Iterable[int]) -> dict[int, ProcessFacts]:
        """From one look at the process table; where ``facts_of`` was handed in, from that."""
        if self.facts_of is process_facts:
            return facts_of_all(pids)
        found = {pid: self.facts_of(pid) for pid in pids}
        return {pid: facts for pid, facts in found.items() if facts is not None}

    def process_cwd(self, pid: int) -> str | None:
        return self.cwd_of(pid)

    def inherited_markers(self, pid: int) -> tuple[str, ...] | None:
        return inherited_markers(pid, self.env_of)


#: How far up the parent chain :func:`find_host_pid` looks. A hook is the
#: host's child, or its grandchild through a shell; the bound only keeps a
#: chain with no ``claude`` in it from costing more than a handful of ``ps``.
HOST_PID_MAX_HOPS = 8


def parent_process(pid: int) -> tuple[int, str] | None:
    """``(ppid, comm)`` for ``pid`` from ``ps``, or ``None`` if it cannot say."""
    try:
        proc = subprocess.run(
            ["ps", "-o", "ppid=,comm=", "-p", str(int(pid))],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    ppid, _, name = (proc.stdout or "").strip().partition(" ")
    if not ppid.isdigit():
        return None
    return int(ppid), name.strip()


def find_host_pid(start: int, lookup, max_hops: int = HOST_PID_MAX_HOPS) -> int | None:
    """The nearest ``claude`` process at or above ``start``, by the parent chain.

    The fallback for a hook whose environment carries no ``HOST_PID_ENV``:
    Claude Code exports it to its hooks and tool shells, but not every build
    does (ADR-007 D7). ``lookup`` answers ``(ppid, comm)`` for a pid, or
    ``None`` — :func:`parent_process` in production, a table in the suite.
    """
    pid = start
    for _ in range(max_hops):
        if pid <= 0:
            return None
        row = lookup(pid)
        if row is None:
            return None
        ppid, name = row
        if is_claude_process_name(name):
            return pid
        if ppid == pid:
            return None
        pid = ppid
    return None


#: The process name macOS's Terminal.app runs as, the last component of its
#: ``ps -o comm=`` path.
TERMINAL_APP = "Terminal"

#: Seconds an ``osascript`` to Terminal may take. The first one from a
#: launchd agent can raise macOS's Automation prompt, which blocks it until
#: somebody answers at the Mac.
OSASCRIPT_TIMEOUT_SECONDS = 30

#: A terminal's name as ``ps -o tty=`` prints it: ``ttys004``.
_TTY_NAME = re.compile(r"tty[a-z]*[0-9]+")

#: Closes the Terminal tab on the tty given as its one argument, when only a
#: shell is left in it (IDEA_027 increment 6). The tty arrives through
#: ``on run argv``, never as text in the script. A Terminal that is not
#: running is left so: naming it in a ``tell`` would start it. A tab that is
#: its window's only tab closes with the window; one tab of several is
#: closed alone, which Terminal may refuse.
TERMINAL_TAB_SCRIPT = """on run argv
	set target to item 1 of argv
	if application "Terminal" is not running then return "not_running"
	set shells to {"login", "sh", "-sh", "zsh", "-zsh", "bash", "-bash", "fish", "-fish"}
	tell application "Terminal"
		repeat with w in windows
			set n to count of tabs of w
			repeat with t in tabs of w
				if tty of t is target then
					set procs to processes of t
					set others to false
					repeat with p in procs
						if shells does not contain (p as text) then set others to true
					end repeat
					if busy of t or others then
						set AppleScript's text item delimiters to ","
						return "busy " & (procs as text)
					end if
					if n is 1 then
						close w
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
		end repeat
	end tell
	return "no_tab"
end run"""


def runs_in_terminal_app(pid: int, lookup=parent_process,
                         max_hops: int = HOST_PID_MAX_HOPS) -> bool | None:
    """Whether ``pid`` runs under macOS's Terminal.app, by its parent chain.

    Claude in a Terminal tab runs under the tab's shell, ``login`` and
    Terminal itself. ``True`` when an ancestor is Terminal; ``False`` when the
    chain ends (at launchd, or a process that is its own parent) without
    one; ``None`` when ``ps`` cannot say, the chain is cut short, or it is
    longer than ``max_hops``. Asked before Claude is ended, while the chain
    still exists.
    """
    current = pid
    for _ in range(max_hops):
        row = lookup(current)
        if row is None:
            return None
        ppid, name = row
        if name.strip().rsplit("/", 1)[-1] == TERMINAL_APP:
            return True
        if ppid <= 0 or ppid == current:
            return False
        current = ppid
    return None


#: The two variables a host inherits from a polluted Terminal.app (IDEA_035):
#: one started from a Claude tool shell before BUG_068's scrub keeps them for
#: every window it opens. ``CLAUDE_CODE_CHILD_SESSION`` turns the host's
#: transcripts and its per-process record off (BUG_099), and
#: ``COLORTERM=truecolor`` makes it draw colour Terminal.app cannot show.
#: These are the only names the check reports; no other variable and no value
#: leaves :func:`environment_markers`.
INHERITED_MARKERS: tuple[str, ...] = ("CLAUDE_CODE_CHILD_SESSION", "COLORTERM")

#: The only ``COLORTERM`` value that counts.
TRUECOLOR = "truecolor"

def environment_markers(command: str, with_environment: str) -> frozenset[str] | None:
    """Which of :data:`INHERITED_MARKERS` a process's environment carries.

    ``command`` is ``ps -ww -o command=`` for the pid and ``with_environment``
    ``ps -E -ww -o command=``: the same argv followed by a space and the
    environment. Only what follows the argv is read, so a note on the command
    line that mentions a marker is never taken for one. ``None`` when the
    environment is not there to read: no argv, a second line that does not
    start with it (the process changed in between), or nothing after it,
    which is how ``ps`` shows another user's process. Words are split on
    spaces; a value holding a space and then a marker's spelling could be
    misread, and only as a marker, never as anything recorded.
    """
    words = environment_words(command, with_environment)
    if words is None:
        return None
    child, colour = INHERITED_MARKERS
    found = set()
    for word in words:
        name, eq, value = word.partition("=")
        if not eq:
            continue
        if name == child and value:
            found.add(child)
        elif name == colour and value == TRUECOLOR:
            found.add(colour)
    return frozenset(found)


def environment_words(command: str, with_environment: str) -> list[str] | None:
    """The words after the argv in ``ps -E``'s line: the environment, split on spaces.

    ``None`` when it is not there to read (see :func:`environment_markers`).
    The caller looks for the names it means and keeps nothing else.
    """
    command = command.rstrip("\n")
    full = with_environment.rstrip("\n")
    if not command or not full.startswith(command):
        return None
    rest = full[len(command):]
    if not rest.startswith(" ") or not rest.strip():
        return None
    return rest.split(" ")


def process_environment_markers(pid: int, run=subprocess.run) -> frozenset[str] | None:
    """:func:`environment_markers` for a live ``pid``, from two ``ps`` reads.

    The output is read for two names and dropped: nothing else in it is kept.
    """
    lines = process_environment(pid, run)
    return environment_markers(*lines) if lines is not None else None


def process_environment(pid: int, run=subprocess.run) -> tuple[str, str] | None:
    """``ps -ww`` and ``ps -E -ww`` of a live ``pid``: its argv, then its argv and environment.

    ``ps -E`` shows a process's environment as it was started, which a
    process of this user lets ``ps`` read without privilege; ``-ww`` keeps it
    whole. ``None`` when either read fails or says nothing.
    """
    lines = []
    for flags in (["-ww"], ["-E", "-ww"]):
        try:
            proc = run(
                ["ps", *flags, "-o", "command=", "-p", str(int(pid))],
                capture_output=True,
                text=True,
                errors="replace",
                timeout=5,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if proc.returncode != 0 or not (proc.stdout or "").strip():
            return None
        lines.append(proc.stdout)
    return lines[0], lines[1]


def top_level_in_terminal_app(pid: int, lookup=parent_process,
                              max_hops: int = HOST_PID_MAX_HOPS) -> bool | None:
    """Whether ``pid`` is a ``claude`` a Terminal.app tab started, no Claude between.

    The chain is read from ``pid``'s parent upward: Terminal.app reached
    first is ``True``; another ``claude`` first is ``False``, because a
    Claude started by Claude carries its parent's markers by design; a chain
    that ends without either is ``False`` (another terminal, an editor).
    ``None`` when ``ps`` cannot say, or the chain is longer than ``max_hops``.
    """
    row = lookup(pid)
    if row is None:
        return None
    current = row[0]
    for _ in range(max_hops):
        if current <= 0:
            return False
        row = lookup(current)
        if row is None:
            return None
        ppid, name = row
        if name.strip().rsplit("/", 1)[-1] == TERMINAL_APP:
            return True
        if is_claude_process_name(name):
            return False
        if ppid == current:
            return False
        current = ppid
    return None


def inherited_markers(pid: int, environment=None,
                      lookup=parent_process) -> tuple[str, ...] | None:
    """The markers a live ``claude`` inherited from Terminal.app, sorted (IDEA_035).

    Its OWN environment is read (``environment``, else
    :func:`process_environment_markers`), never the caller's: Claude Code
    sets markers on its tool shells, so a command run from a clean host's
    shell carries them and proves nothing. A marker counts only on a host
    Terminal.app started with no other Claude between
    (:func:`top_level_in_terminal_app`): iTerm and editors set ``COLORTERM``
    themselves, and a Claude started by a Claude inherits by design. ``()``
    is clean; ``None`` is "cannot say". The chain is read only when a marker
    was found.
    """
    read = environment if environment is not None else process_environment_markers
    found = read(pid)
    if found is None:
        return None
    if not found:
        return ()
    under = top_level_in_terminal_app(pid, lookup)
    if under is None:
        return None
    return tuple(sorted(found)) if under else ()


def claude_processes(table: str) -> list[tuple[int, str | None]]:
    """``(pid, tty)`` of every ``claude`` in a ``ps -axo pid=,tty=,comm=`` listing."""
    found = []
    for line in table.splitlines():
        words = line.split(None, 2)
        if len(words) < 3 or not words[0].isdigit():
            continue
        pid, tty, comm = words
        if is_claude_process_name(comm):
            found.append((int(pid), None if tty in ("?", "??") else tty))
    return found


def running_claude_processes(run=subprocess.run) -> list[tuple[int, str | None]] | None:
    """Every running ``claude`` and its terminal, from one ``ps``; ``None`` if it fails.

    The process table, not Claude Code's per-process records: a host that
    inherited ``CLAUDE_CODE_CHILD_SESSION`` writes no record (BUG_099), and
    it is the one ``doctor`` is looking for.
    """
    try:
        proc = run(
            ["ps", "-axo", "pid=,tty=,comm="],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return claude_processes(proc.stdout or "")


class TerminalTabCloser:
    """Closes the Terminal tab a Claude ran in, once Claude has ended: a leftover
    the panel closes, or the host that ran a handoff (BUG_100).

    ``osascript`` gets :data:`TERMINAL_TAB_SCRIPT` as one argument and the
    tty as another (``on run argv``), with no shell between, and runs without
    ``HOST_MARKERS``. :meth:`close` answers ``(code, detail)``: what the
    script said (``closed_tab``, ``closed_window``, ``busy``, ``no_tab``,
    ``not_running``, ``tab_not_closable``), or ``not_allowed`` when macOS's
    Automation permission refused it (error -1743) or a prompt for it went
    unanswered, or ``failed``. ``run`` is ``subprocess.run``; the suite
    replaces the whole closer, and the ``osascript`` guard is the backstop.
    """

    def __init__(self, run=subprocess.run) -> None:
        self.run = run

    def close(self, tty: str) -> tuple[str, str]:
        return run_tab_script(self.run, TERMINAL_TAB_SCRIPT, tty)


#: Types a line into the Terminal tab on a tty, as if typed there, then a lone
#: Return a moment later: a message a person sends from the page. Only a tab
#: where something other than a shell runs is typed into, so the line never
#: reaches a bare shell. ``do script ... in`` a tab sends its text as input to
#: the program in the foreground; the second, empty one is a Return on its
#: own, which submits the line when the first arrived as a paste.
TERMINAL_TYPE_SCRIPT = """on run argv
	set target to item 1 of argv
	set line to item 2 of argv
	if application "Terminal" is not running then return "not_running"
	set shells to {"login", "sh", "-sh", "zsh", "-zsh", "bash", "-bash", "fish", "-fish"}
	tell application "Terminal"
		repeat with w in windows
			repeat with t in tabs of w
				if tty of t is target then
					set procs to processes of t
					set others to false
					repeat with p in procs
						if shells does not contain (p as text) then set others to true
					end repeat
					if not others then
						set AppleScript's text item delimiters to ","
						return "no_claude " & (procs as text)
					end if
					do script line in t
					delay 0.5
					do script "" in t
					return "typed"
				end if
			end repeat
		end repeat
	end tell
	return "no_tab"
end run"""


#: What :meth:`TerminalTyper.draft` answers, and what the user is told by it.
NO_DRAFT = (
    "no_draft",
    "it runs in Terminal, which sends a Return with every text, so nothing was typed into it")


class TerminalTyper:
    """Types one line into the Terminal tab a Claude runs in (ADR-027 D7).

    The page's talk path; the oracle's own lines are not typed here (:meth:`draft`):
    ``osascript`` gets :data:`TERMINAL_TYPE_SCRIPT`, the
    tty and the line as arguments, with no shell between, and runs without
    ``HOST_MARKERS``. :meth:`type` answers ``(code, detail)``: ``typed``,
    ``no_tab``, ``no_claude`` (only a shell runs there), ``not_running``,
    ``not_allowed`` when macOS's Automation permission refused it or a prompt
    for it went unanswered, or ``failed``. :meth:`key` types one named key the
    same way (ADR-029 D4: the key's name an argument, never text in a script).
    The suite replaces the whole typer.
    """

    def __init__(self, run=subprocess.run) -> None:
        self.run = run

    def type(self, tty: str, line: str) -> tuple[str, str]:
        return run_tab_script(self.run, TERMINAL_TYPE_SCRIPT, tty, line)

    def draft(self, tty: str, line: str, row: int) -> tuple[str, str]:
        """Nothing: ``do script`` ends every text with a Return, so none can be put down and
        looked at before it is sent (DEC_ADR_038_B198)."""
        return NO_DRAFT

    def key(self, tty: str, name: str) -> tuple[str, str]:
        """Type one named key (:data:`NAMED_KEYS`) into the tab, as :meth:`type`
        answers. The name is the script's argument; the key's bytes are made
        inside the script, so no text a caller gives is ever typed as a key.
        A name not in :data:`NAMED_KEYS` is ``unknown_key`` and runs nothing."""
        if name not in NAMED_KEYS:
            return "unknown_key", str(name)
        return run_tab_script(self.run, TERMINAL_KEY_SCRIPT, tty, name)

    def keys(self, tty: str, names, text: str = "") -> tuple[str, str]:
        """Type the moves ``names`` (:data:`MOVE_KEYS`), then ``text``, as one
        script, which Terminal ends with a Return (ADR-029 increment 5: one
        step of a question's answer). No names and no text is a lone Return.
        The names and the text are the script's arguments; the moves' bytes are
        made inside the script. A name not in :data:`MOVE_KEYS` is
        ``unknown_key`` and runs nothing."""
        names = list(names)
        unknown = next((n for n in names if n not in MOVE_KEYS), None)
        if unknown is not None:
            return "unknown_key", str(unknown)
        return run_tab_script(self.run, TERMINAL_KEYS_SCRIPT, tty, text, *names)


#: The keys :meth:`TerminalTyper.key` can type, by name (ADR-029 increment 4).
#: ``escape`` is Esc as Claude Code 2.1 reads it in the CSI-u form, ``ESC [ 27
#: u``. Terminal's ``do script`` ends every text with a Return, and a bare Esc
#: followed by a Return arrives as Option-Return, which Claude Code takes for a
#: line break; in the CSI-u form it is Esc, and the Return after it does
#: nothing in a running turn, on an open prompt or menu, or on an empty input
#: line (seen on Claude Code 2.1.291).
NAMED_KEYS = ("escape",)

#: Types one named key into the Terminal tab on a tty, under the same
#: shell-only refusal as :data:`TERMINAL_TYPE_SCRIPT`. The key's name is the
#: second argument; its bytes are built here.
TERMINAL_KEY_SCRIPT = """on run argv
	set target to item 1 of argv
	set named to item 2 of argv
	if named is "escape" then
		set keys to (character id 27) & "[27u"
	else
		return "unknown_key " & named
	end if
	if application "Terminal" is not running then return "not_running"
	set shells to {"login", "sh", "-sh", "zsh", "-zsh", "bash", "-bash", "fish", "-fish"}
	tell application "Terminal"
		repeat with w in windows
			repeat with t in tabs of w
				if tty of t is target then
					set procs to processes of t
					set others to false
					repeat with p in procs
						if shells does not contain (p as text) then set others to true
					end repeat
					if not others then
						set AppleScript's text item delimiters to ","
						return "no_claude " & (procs as text)
					end if
					do script keys in t
					return "typed"
				end if
			end repeat
		end repeat
	end tell
	return "no_tab"
end run"""


#: The moves :meth:`TerminalTyper.keys` can type before its text, by name
#: (ADR-029 increment 5): the arrow keys in their CSI form, ``ESC [ A`` and
#: ``ESC [ B``, which Claude Code 2.1 reads as keys even when several and a
#: text arrive in one write (seen on 2.1.330).
MOVE_KEYS = ("up", "down")

#: Types moves, then a text, into the Terminal tab on a tty, in one ``do
#: script``, which ends it with a Return; under the same shell-only refusal as
#: :data:`TERMINAL_TYPE_SCRIPT`. The text is the second argument and every
#: later one names a move, whose bytes are built here. An empty text and no
#: moves is a lone Return.
TERMINAL_KEYS_SCRIPT = """on run argv
	set target to item 1 of argv
	set typed to item 2 of argv
	set keys to ""
	repeat with i from 3 to count of argv
		set named to item i of argv
		if named is "up" then
			set keys to keys & (character id 27) & "[A"
		else if named is "down" then
			set keys to keys & (character id 27) & "[B"
		else
			return "unknown_key " & named
		end if
	end repeat
	if application "Terminal" is not running then return "not_running"
	set shells to {"login", "sh", "-sh", "zsh", "-zsh", "bash", "-bash", "fish", "-fish"}
	tell application "Terminal"
		repeat with w in windows
			repeat with t in tabs of w
				if tty of t is target then
					set procs to processes of t
					set others to false
					repeat with p in procs
						if shells does not contain (p as text) then set others to true
					end repeat
					if not others then
						set AppleScript's text item delimiters to ","
						return "no_claude " & (procs as text)
					end if
					do script (keys & typed) in t
					return "typed"
				end if
			end repeat
		end repeat
	end tell
	return "no_tab"
end run"""


#: Reads what the Terminal tab on a tty shows (ADR-029 D6, increment 3): its
#: ``contents``, the visible text, after a first line ``contents``. Only a
#: tab where something other than a shell runs is read, and nothing is typed.
TERMINAL_READ_SCRIPT = """on run argv
	set target to item 1 of argv
	if application "Terminal" is not running then return "not_running"
	set shells to {"login", "sh", "-sh", "zsh", "-zsh", "bash", "-bash", "fish", "-fish"}
	tell application "Terminal"
		repeat with w in windows
			repeat with t in tabs of w
				if tty of t is target then
					set procs to processes of t
					set others to false
					repeat with p in procs
						if shells does not contain (p as text) then set others to true
					end repeat
					if not others then
						set AppleScript's text item delimiters to ","
						return "no_claude " & (procs as text)
					end if
					return "contents" & linefeed & (contents of t)
				end if
			end repeat
		end repeat
	end tell
	return "no_tab"
end run"""


class TerminalReader:
    """Reads the visible text of the Terminal tab a Claude runs in (ADR-029 D6).

    ``osascript`` gets :data:`TERMINAL_READ_SCRIPT` and the tty as arguments,
    with no shell between, and runs without ``HOST_MARKERS``. :meth:`read`
    answers ``("contents", text)``, or a code as :class:`TerminalTyper`'s do:
    ``no_tab``, ``no_claude``, ``not_running``, ``not_allowed`` or ``failed``.
    The suite replaces the whole talk seam; the ``osascript`` guard is the
    backstop.
    """

    def __init__(self, run=subprocess.run) -> None:
        self.run = run

    def read(self, tty: str) -> tuple[str, str]:
        return run_tab_script(self.run, TERMINAL_READ_SCRIPT, tty, contents=True)


def is_tty_name(tty) -> bool:
    """Whether ``tty`` is a terminal's name as ``ps`` prints it (``ttys004``), nothing else."""
    return isinstance(tty, str) and _TTY_NAME.fullmatch(tty) is not None


def run_tab_script(run, script: str, tty: str, *extra: str,
                   contents: bool = False) -> tuple[str, str]:
    """Run one of the Terminal tab scripts on ``tty`` and answer ``(code, detail)``.

    The script, the tty and every ``extra`` argument are ``on run argv``
    arguments, never text inside the script. With ``contents``, an answer
    whose first line is ``contents`` keeps the rest as it came, line breaks
    and all.
    """
    if not is_tty_name(tty):
        return "no_tab", ""
    try:
        proc = run(
            ["osascript", "-e", script, f"/dev/{tty}", *extra],
            capture_output=True,
            text=True,
            check=False,
            timeout=OSASCRIPT_TIMEOUT_SECONDS,
            env=without_host_markers(dict(os.environ)),
        )
    except subprocess.TimeoutExpired:
        return "not_allowed", (
            f"osascript waited {OSASCRIPT_TIMEOUT_SECONDS} s; a permission prompt may be "
            "waiting on the Mac"
        )
    except OSError as exc:
        return "failed", str(exc)
    raw = proc.stdout or ""
    said = raw.strip()
    if proc.returncode != 0:
        error = (proc.stderr or said).strip()
        if "-1743" in error or "Not authori" in error:
            return "not_allowed", error
        return "failed", error or f"osascript exited {proc.returncode}"
    if not said:
        return "failed", "osascript said nothing"
    if contents and raw.startswith("contents\n"):
        return "contents", raw[len("contents\n"):]
    code, _, detail = said.partition(" ")
    return code, detail.strip()


def carries_successor_flags(command: str, name: str) -> bool:
    """Whether a ``ps -o command=`` line is a ``claude`` named ``name`` with Remote Control.

    The line is argv joined by spaces, which a slug — no spaces by
    construction — survives. A word naming ``claude`` must come before the
    flags, so the shell that runs the launch file, a ``grep`` for the slug and
    a note that merely mentions the flags are not taken for the successor; a
    ``claude`` run by an interpreter (``node …/claude --name …``) still is.
    """
    words = command.split()
    for start, word in enumerate(words):
        if is_claude_process_name(word):
            rest = words[start + 1 :]
            pairs = set(pairwise(rest))
            return ("--name", name) in pairs and ("--remote-control", name) in pairs
    return False


#: The ``claude`` flags that carry a session's name: ``--name``/``-n`` and
#: ``--remote-control``/``--rc``. The second takes an optional value.
_NAME_FLAGS = ("--name", "-n")
_RC_FLAGS = ("--remote-control", "--rc")


def command_names(command: str) -> set[str]:
    """The ``--name`` and Remote Control names on one ``ps -o command=`` line.

    Only a line whose program is ``claude`` (or ``claude`` run by an
    interpreter, as :func:`carries_successor_flags` reads it) names anything.
    Both ``--flag value`` and ``--flag=value`` are read. A bare
    ``--remote-control`` followed by another flag names nothing; one followed
    by a word takes that word, which may over-count a prompt's first word as
    a name in use, and an over-count only costs a suffix.
    """
    words = command.split()
    start = next((i for i, w in enumerate(words) if is_claude_process_name(w)), None)
    if start is None:
        return set()
    found = set()
    rest = words[start + 1 :]
    for index, word in enumerate(rest):
        flag, eq, value = word.partition("=")
        if flag not in _NAME_FLAGS + _RC_FLAGS:
            continue
        if not eq:
            value = rest[index + 1] if index + 1 < len(rest) else ""
        if value and not value.startswith("-"):
            found.add(value)
    return found


def command_names_in_use(table: str) -> set[str]:
    """Every name a ``claude`` in a ``ps -axo pid=,command=`` listing was given."""
    found: set[str] = set()
    for line in table.splitlines():
        pid, _, command = line.strip().partition(" ")
        if pid.isdigit():
            found |= command_names(command)
    return found


def names_in_use(records, table: str, alive) -> set[str]:
    """The session names live ``claude`` processes hold, from both sources.

    ``records`` are Claude Code's per-process records, whose ``name`` counts
    only while ``alive(pid)`` holds (a record can outlive its process);
    ``table`` is the process table, whose ``--name`` and Remote Control
    values count as they stand. ``oracle start-session`` gives a new window
    a name none of these holds.
    """
    recorded = {r.name for r in records if r.name and alive(r.pid)}
    return recorded | command_names_in_use(table)


def successor_pids(table: str, name: str) -> set[int]:
    """The pids in a ``ps -axo pid=,command=`` listing that carry ``name``'s flags."""
    found = set()
    for line in table.splitlines():
        pid, _, command = line.strip().partition(" ")
        if pid.isdigit() and carries_successor_flags(command, name):
            found.add(int(pid))
    return found


def same_directory(found: str, expected: Path | str) -> bool:
    """Whether the directory ``found`` is ``expected``, the same one on disk.

    Compared as files, so a symbolic link, ``/private/var`` against ``/var``
    and a path spelled in another letter case on a case-insensitive volume
    all count as the place they name. A path that cannot be read is compared
    by its resolved spelling instead, which a missing directory never matches
    an existing one by.
    """
    try:
        return os.path.samefile(found, expected)
    except OSError:
        return os.path.realpath(found) == os.path.realpath(str(expected))


class SuccessorNotPlaced(InvariantError):
    """A live successor was found, but not proven to run in the main checkout (BUG_129).

    ``where`` is the directory it runs in, or ``None`` when that could not be
    read. Either way the launch has not succeeded: a successor counts only
    where it was asked to start. Nothing is done to the process; ``pid``
    names it so the person can find its window.
    """

    def __init__(self, pid: int, where: str | None, cwd: str) -> None:
        self.pid = pid
        self.where = where
        self.cwd = cwd
        if where is None:
            what = (
                f"a claude started (pid {pid}), but its working directory could "
                f"not be read, so it is not proven to run in the main checkout {cwd}"
            )
        else:
            what = (
                f"a claude started (pid {pid}) in {where}, not in the main "
                f"checkout {cwd}"
            )
        super().__init__(
            f"{what}. It was left running: close its window if it is not where "
            f"you want it."
        )


class SuccessorWatch(Protocol):
    """The seam that proves a successor started. A test passes a stub."""

    def running(self, name: str) -> set[int]: ...

    def wait_for(self, name: str, exclude: set[int], *, cwd: str) -> int | None: ...


class ProcessTableWatch:
    """Finds the successor in the process table, by its flags and its directory.

    ``running`` is read BEFORE the launch, so a session of the same name that
    was already up is never mistaken for the one just launched. ``wait_for``
    polls for a new one until ``timeout``, then waits ``grace`` and reads
    again: only a process seen both times is a live successor. It then counts
    only in ``cwd``, the main checkout (BUG_129): ``cwd_of`` (else
    :func:`process_cwd`, looked up when asked) reads where it runs, and
    :func:`same_directory` compares. A live successor elsewhere, or one whose
    directory cannot be read, raises :class:`SuccessorNotPlaced`, so the
    launch fails closed and nothing reads it as a handoff that worked.
    """

    def __init__(
        self,
        timeout: float = SUCCESSOR_TIMEOUT_SECONDS,
        grace: float = SUCCESSOR_GRACE_SECONDS,
        poll: float = SUCCESSOR_POLL_SECONDS,
        clock=time.monotonic,
        sleep=time.sleep,
        cwd_of=None,
    ) -> None:
        self.timeout = timeout
        self.grace = grace
        self.poll = poll
        self.clock = clock
        self.sleep = sleep
        self.cwd_of = cwd_of

    def table(self) -> str:
        try:
            proc = subprocess.run(
                ["ps", "-axo", "pid=,command="],
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError:
            return ""
        return proc.stdout if proc.returncode == 0 else ""

    def running(self, name: str) -> set[int]:
        return successor_pids(self.table(), name)

    def wait_for(self, name: str, exclude: set[int], *, cwd: str) -> int | None:
        deadline = self.clock() + self.timeout
        while True:
            seen = self.running(name) - set(exclude)
            if seen:
                break
            if self.clock() >= deadline:
                return None
            self.sleep(self.poll)
        self.sleep(self.grace)
        alive = seen & self.running(name)
        if not alive:
            return None
        read = self.cwd_of if self.cwd_of is not None else process_cwd
        places = {pid: read(pid) for pid in sorted(alive)}
        for pid, where in places.items():
            if where is not None and same_directory(where, cwd):
                return pid
        pid = min(places)
        raise SuccessorNotPlaced(pid, places[pid], str(cwd))
