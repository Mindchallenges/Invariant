"""Which shell commands signal processes picked by name rather than by number.

On a machine where several sessions run, ``pkill <pattern>`` and its like
reach every session's processes, not only those of the session that runs them
(BUG_202, ADR-042 D13). :func:`machine_wide` reads one shell call and answers
the first such kill in it, or ``None``; the rule
``session.no_machine_wide_kill`` in ``core/rules`` words the refusal.

**What counts.** ``pkill`` and ``killall`` picking by a pattern, a name, a
user or a terminal; ``kill`` given what ``pgrep``, ``pidof`` or a
whole-machine ``ps`` lists, in a substitution or through ``xargs``; and
``kill`` of pid ``-1``. A pick inside a parent's children, a pid file, a
process group or a session is bounded by a number and does not count, and
neither does a form that signals nothing.

**Options before the pattern only.** BSD ``pkill``, macOS's, stops reading
options at the first pattern, so ``pkill -f x -P 123`` matches ``x``, ``-P``
and ``123``. Linux takes them anywhere. The BSD reading is used for both,
because the form it accepts as bounded is bounded on both.

**A reading of the text, nothing else.** Nothing is run, listed or signalled,
and which system this is is never asked. What the text does not say is not
seen: a script file, a pid list held in a variable, a heredoc given to a
shell, another language's kill call.

Each kill program, each listing, each wrapper and each shell is an entry of a
table keyed by the program's name (``patterns.rst#gof.strategy``).
"""

from __future__ import annotations

import shlex
import signal
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath

from . import shell

#: How many scripts deep a command is read (``sh -c``, ``$(...)``). People
#: write two or three; a text nested further is not a kill made by a slip.
MAX_DEPTH = 12

#: The longest command quoted back, and the most patterns named.
_SHOWN_COMMAND = 120
_SHOWN_PATTERNS = 4

#: Stands for the arguments ``xargs`` reads from its pipe.
_FROM_PIPE = "(read from the pipe)"

_MACHINE = "every process on this machine"


@dataclass(frozen=True)
class WideKill:
    """A kill that picks its processes by name (``patterns.rst#domain.value-object``).

    ``command`` is the kill as written, less what stands in front of it;
    ``reach`` what it would signal, in words; ``note`` what its writer may
    have misread, or empty.
    """

    command: str
    reach: str
    note: str = ""


@dataclass(frozen=True)
class _Program:
    """A program and its arguments, the wrappers in front of it taken off
    (``patterns.rst#domain.value-object``).

    ``fed`` says ``xargs`` runs it, so what the pipe carries is among its
    arguments; :data:`_FROM_PIPE` stands for that at their end.
    """

    name: str
    args: tuple[str, ...]
    fed: bool = False


def machine_wide(command: str) -> WideKill | None:
    """The first kill in ``command`` that picks its processes by name, or ``None``."""
    return _first(command, 0)


def _first(script: str, depth: int) -> WideKill | None:
    if depth > MAX_DEPTH:
        return None
    stages: list[shell.SimpleCommand] = []
    for simple in shell.commands(script):
        if not simple.piped:
            stages = []
        program = _program(simple.words)
        for inner in (*simple.substitutions, *_scripts_of(program)):
            found = _first(inner, depth + 1)
            if found is not None:
                return found
        reader = _KILLS.get(program.name) if program is not None else None
        if reader is not None:
            listed = _listed_in(simple.substitutions, depth)
            if listed is None and program.fed:
                listed = next(filter(None, (_listed_by(s, depth) for s in stages)), None)
            found = reader(program, listed)
            if found is not None:
                return found
        stages.append(simple)
    return None


# -- what a command runs ----------------------------------------------------


@dataclass(frozen=True)
class _Wrapper:
    """A program that runs the command given to it
    (``patterns.rst#domain.value-object``).

    ``values`` are its options that take the next word, ``operands`` how many
    words of its own stand before the command, ``instead`` the options with
    which it runs nothing.
    """

    values: frozenset[str] = frozenset()
    operands: int = 0
    instead: frozenset[str] = frozenset()
    fed: bool = False

    def command(self, args: Sequence[str]) -> list[str]:
        at = 0
        while at < len(args) and args[at].startswith("-"):
            if args[at] in self.instead:
                return []
            if args[at] == "--":
                at += 1
                break
            at += 2 if args[at] in self.values else 1
        return list(args[at + self.operands:])


_TIMEOUT = _Wrapper(frozenset({"-s", "--signal", "-k", "--kill-after"}), operands=1)

_WRAPPERS: Mapping[str, _Wrapper] = {
    "env": _Wrapper(frozenset({"-u", "--unset", "-C", "--chdir", "-P"})),
    "command": _Wrapper(instead=frozenset({"-v", "-V"})),
    "builtin": _Wrapper(),
    "exec": _Wrapper(frozenset({"-a"})),
    "sudo": _Wrapper(
        frozenset({"-u", "--user", "-g", "--group", "-h", "--host", "-p", "--prompt", "-C",
                   "-D", "--chdir", "-R", "--chroot", "-r", "-t", "-T", "-U"}),
        instead=frozenset({"-l", "--list", "-e", "--edit", "-v", "--validate", "-V"}),
    ),
    "doas": _Wrapper(frozenset({"-u", "-C"})),
    "nohup": _Wrapper(),
    "nice": _Wrapper(frozenset({"-n", "--adjustment"})),
    "time": _Wrapper(frozenset({"-o", "-f"})),
    "timeout": _TIMEOUT,
    "gtimeout": _TIMEOUT,
    "setsid": _Wrapper(),
    "stdbuf": _Wrapper(frozenset({"-i", "-o", "-e"})),
    "caffeinate": _Wrapper(frozenset({"-t", "-w"})),
    "xargs": _Wrapper(
        frozenset({"-a", "-d", "-E", "-I", "-J", "-L", "-n", "-P", "-R", "-s", "-S",
                   "--arg-file", "--delimiter", "--max-args", "--max-lines", "--max-procs",
                   "--max-chars"}),
        fed=True,
    ),
}


def _program(words: Sequence[str]) -> _Program | None:
    """The program ``words`` runs in the end, through every wrapper."""
    fed = False
    left = list(words)
    while left:
        name, args = PurePosixPath(left[0]).name, left[1:]
        wrapper = _WRAPPERS.get(name)
        if wrapper is None:
            return _Program(name, (*args, *((_FROM_PIPE,) if fed else ())), fed)
        fed = fed or wrapper.fed
        left = list(shell.own_words(wrapper.command(args)))
    return None


def _shell_script(args: Sequence[str]) -> tuple[str, ...]:
    """The script of ``sh -c '<script>'``; none for a script file."""
    at, given = 0, False
    while at < len(args) and args[at][:1] in ("-", "+"):
        word = args[at]
        at += 1
        if word == "--":
            break
        short = not word.startswith("--")
        given = given or (short and word[0] == "-" and "c" in word)
        if (short and word[-1] in "oO") or word in ("--rcfile", "--init-file"):
            at += 1
    return tuple(args[at : at + 1]) if given else ()


def _trap_script(args: Sequence[str]) -> tuple[str, ...]:
    """The action of ``trap '<action>' <signal>...``."""
    given = args[1:] if args[:1] == ("--",) else args
    return (given[0],) if len(given) > 1 and not given[0].startswith("-") else ()


#: The programs given a script as text, and where in their arguments it is.
_SCRIPTS: Mapping[str, Callable[[Sequence[str]], tuple[str, ...]]] = {
    **dict.fromkeys(("sh", "bash", "zsh", "dash", "ksh"), _shell_script),
    "eval": lambda args: (" ".join(args),),
    "trap": _trap_script,
}


def _scripts_of(program: _Program | None) -> tuple[str, ...]:
    reader = _SCRIPTS.get(program.name) if program is not None else None
    return reader(program.args) if reader is not None else ()


# -- signals ----------------------------------------------------------------

_SIGNALS = frozenset(s.name.removeprefix("SIG") for s in signal.Signals)


def _is_signal(text: str) -> bool:
    """Whether ``text`` is a signal's number or name, ``SIG`` in front or not."""
    return text.isdecimal() or text.removeprefix("SIG") in _SIGNALS


def _is_nothing(sent: str | None) -> bool:
    """Whether the signal is ``0``, which asks after a process and ends none."""
    return sent is not None and sent.isdecimal() and int(sent) == 0


# -- pkill and pgrep --------------------------------------------------------

#: The options that take a value, BSD's and Linux's. The long ones by their letter.
_PICK_VALUES = frozenset("FGPUdgtusOr")
_PICK_LONG = {
    "--parent": "P", "--pidfile": "F", "--pgroup": "g", "--session": "s", "--euid": "u",
    "--uid": "U", "--group": "G", "--terminal": "t", "--older": "O", "--runstates": "r",
    "--delimiter": "d", "--signal": "signal", "--queue": "queue", "--ns": "ns",
    "--nslist": "nslist", "--cgroup": "cgroup", "--env": "env",
}
_PICK_FLAGS = {"--full": "f", "--inverse": "v", "--help": "help", "--version": "V"}

#: What names the processes to pick among by a number, and what else picks
#: when no pattern does.
_BOUNDS = "PFgs"
_CRITERIA = _BOUNDS + "uUGtOr"

#: The parents whose children are every program the system started.
_SYSTEM_PARENTS = frozenset({"0", "1", ""})


@dataclass(frozen=True)
class _Pick:
    """What the arguments of ``pkill`` or ``pgrep`` pick
    (``patterns.rst#domain.value-object``)."""

    patterns: tuple[str, ...]
    values: Mapping[str, str]
    flags: frozenset[str]

    @property
    def silent(self) -> bool:
        return _is_nothing(self.values.get("signal")) or bool(self.flags & {"help", "V"})

    @property
    def bounded(self) -> bool:
        if "v" in self.flags:
            return False
        parents = self.values.get("P")
        if parents is not None and _SYSTEM_PARENTS & set(parents.split(",")):
            return False
        return any(self.values.get(name) for name in _BOUNDS)

    @property
    def wide(self) -> bool:
        picks = self.patterns or any(name in self.values for name in _CRITERIA)
        return bool(picks) and not self.bounded

    @property
    def reach(self) -> str:
        if "v" in self.flags:
            return f"{_MACHINE} but those it names"
        if not self.patterns:
            return f"{_MACHINE} of the user, group, terminal or parent it names"
        what = "whole command line" if "f" in self.flags else "name"
        return f"{_MACHINE} whose {what} matches {_either(self.patterns)}"


def _pick(args: Sequence[str]) -> _Pick:
    """Read the options up to the first pattern; every word from it on is a pattern."""
    values: dict[str, str] = {}
    flags: set[str] = set()
    at = 0

    def following() -> str:
        nonlocal at
        at += 1
        return args[at - 1] if at <= len(args) else ""

    while at < len(args) and args[at].startswith("-") and args[at] != "-":
        word = args[at]
        at += 1
        if word == "--":
            break
        if word.startswith("--"):
            name, given, value = word.partition("=")
            if name in _PICK_LONG:
                values[_PICK_LONG[name]] = value if given else following()
            else:
                flags.add(_PICK_FLAGS.get(name, name))
            continue
        if _is_signal(word[1:]):
            values["signal"] = word[1:]
            continue
        for place, letter in enumerate(word[1:], start=2):
            if letter in _PICK_VALUES:
                values[letter] = word[place:] or following()
                break
            flags.add(letter)
    return _Pick(tuple(args[at:]), values, frozenset(flags))


def _pkill(program: _Program, listed: str | None) -> WideKill | None:
    pick = _pick(program.args)
    if pick.silent:
        return None
    if not pick.wide:
        return _wide(program, listed) if listed else None
    late = [word for word in pick.patterns[1:] if word.startswith("-") and word != "-"]
    return _wide(program, pick.reach, _late_note(late) if late else "")


def _late_note(late: Sequence[str]) -> str:
    return (
        f"{_either(late)} stands after the first pattern, and there macOS's pkill reads "
        "it as one more pattern, not as an option"
    )


# -- killall ----------------------------------------------------------------

_KILLALL_PICKS = frozenset("utc")
_KILLALL_VALUES = _KILLALL_PICKS | frozenset("noyZ")
_KILLALL_LONG_VALUES = frozenset(
    {"--user", "--signal", "--older-than", "--younger-than", "--context", "--ns"}
)
#: The forms that list, explain or rehearse. BSD's ``-d`` and ``-s`` rehearse.
_KILLALL_SILENT = frozenset({"-l", "--list", "-help", "--help", "-V", "--version"})


def _killall(program: _Program, _listed: str | None) -> WideKill | None:
    """``killall``, whose every pick is by name, user or terminal.

    ``-s`` rehearses on BSD and takes a signal on Linux. It is a signal's
    only where a signal and a further word follow it: ``killall -s KILL node``
    ends processes on one of the two, ``killall -s node`` on neither.
    """
    args = program.args
    picked, sent, at = False, None, 0
    while at < len(args) and args[at].startswith("-") and args[at] != "-":
        word = args[at]
        at += 1
        if word == "--":
            break
        if word in _KILLALL_SILENT:
            return None
        if word.startswith("--"):
            name, given, value = word.partition("=")
            if name in _KILLALL_LONG_VALUES and not given:
                value = "".join(args[at : at + 1])
                at += 1
            picked = picked or name == "--user"
            sent = value if name == "--signal" else sent
        elif _is_signal(word[1:]):
            sent = word[1:]
        elif word[1] in _KILLALL_VALUES:
            picked = picked or word[1] in _KILLALL_PICKS
            at += 1 if len(word) == 2 else 0
        elif word.endswith("s") and at + 1 < len(args) and _is_signal(args[at]):
            sent = args[at]
            at += 1
        elif set(word) & {"s", "d"}:
            return None
    names = args[at:]
    if _is_nothing(sent) or not (names or picked):
        return None
    if names:
        return _wide(program, f"{_MACHINE} named {_either(names)}")
    return _wide(program, f"{_MACHINE} of the user or terminal it names")


# -- kill -------------------------------------------------------------------


def _kill(program: _Program, listed: str | None) -> WideKill | None:
    """``kill``, by pid: wide for pid ``-1``, or for pids a listing picked."""
    first, *rest = program.args or ("",)
    if first in ("-l", "-L", "--list", "--table"):
        return None
    if first in ("-s", "-n", "--signal"):
        sent, *rest = rest or ("",)
    elif first.startswith("-") and _is_signal(first[1:]):
        sent = first[1:]
    else:
        sent, rest = None, [first, *rest]
    if _is_nothing(sent):
        return None
    if "-1" in rest:
        return _wide(program, "every process this user may signal")
    return _wide(program, listed) if listed else None


#: Each kill program's reader: its invocation, and what a listing that hands
#: it pids reaches, to a :class:`WideKill` or none.
_KILLS: Mapping[str, Callable[[_Program, str | None], WideKill | None]] = {
    "pkill": _pkill,
    "killall": _killall,
    "kill": _kill,
}


# -- the listings a kill is fed from ----------------------------------------


def _pgrep(args: Sequence[str]) -> str | None:
    pick = _pick(args)
    return pick.reach if pick.wide else None


def _pidof(args: Sequence[str]) -> str | None:
    names = [word for word in args if not word.startswith("-")]
    return f"{_MACHINE} named {_either(names)}" if names else None


def _ps(args: Sequence[str]) -> str | None:
    """``ps``, unless it is asked after pids or a parent: what picks among the
    rest is a filter over names and command lines."""
    if any(word.startswith(("-p", "--pid", "--ppid")) for word in args):
        return None
    return "every process a filter picks from the whole machine's"


#: Each listing's reader: its arguments to what it reaches, or ``None`` when
#: a number bounds it.
_LISTINGS: Mapping[str, Callable[[Sequence[str]], str | None]] = {
    "pgrep": _pgrep,
    "pidof": _pidof,
    "ps": _ps,
}


def _listed_by(simple: shell.SimpleCommand, depth: int) -> str | None:
    """What an unbounded listing in ``simple`` reaches, its substitutions included."""
    program = _program(simple.words)
    reader = _LISTINGS.get(program.name) if program is not None else None
    reach = reader(program.args) if reader is not None else None
    if reach is not None:
        return f"{reach}, listed by {program.name}"
    return _listed_in(simple.substitutions, depth)


def _listed_in(scripts: Iterable[str], depth: int) -> str | None:
    if depth > MAX_DEPTH:
        return None
    for script in scripts:
        for simple in shell.commands(script):
            reach = _listed_by(simple, depth + 1)
            if reach is not None:
                return reach
    return None


# -- the words --------------------------------------------------------------


def _wide(program: _Program, reach: str, note: str = "") -> WideKill:
    given = [word for word in program.args if word != _FROM_PIPE]
    shown = " ".join(_as_written(word) for word in (program.name, *given))
    return WideKill(_cut(" ".join(shown.split()), _SHOWN_COMMAND), reach, note)


def _as_written(word: str) -> str:
    """``word`` quoted where a shell needs it; an expansion as it stands."""
    return word if word[:1] in ("$", "`") else shlex.quote(word)


def _either(words: Sequence[str]) -> str:
    """``'a', 'b' or 'c'``, the first few of them."""
    shown = [word if word == _FROM_PIPE else f"'{_cut(word, 40)}'"
             for word in words[:_SHOWN_PATTERNS]]
    more = len(words) - len(shown)
    if more:
        return f"{', '.join(shown)} and {more} more"
    if len(shown) == 1:
        return shown[0]
    return f"{', '.join(shown[:-1])} or {shown[-1]}"


def _cut(text: str, most: int) -> str:
    return text if len(text) <= most else text[: most - 3] + "..."
