"""Where Claude Code puts its conversations' temporary folders, and whose each is (ADR-051 D3, D8).

Two layouts are in use, and one conversation can have a folder in each:

* ``<user's folder>/<project>/<conversation's id>``, which says itself whose it is;
* ``<user's folder>/s/<number>``, which says nothing. Claude Code writes the number
  into the conversation's own record, in the entry ``environment``, and that entry
  is the proof. A text that names a folder is none: anybody can speak of any.

These are Claude Code's own and no contract. Where they have changed nothing is found.
It measures and deletes nothing.
"""

from __future__ import annotations

import json
import os
import re
import stat
import time
from collections.abc import Callable, Iterator
from pathlib import Path

from ..domains.largetasks import Own
from .claude_code_launch import ClaudeCodeProbe, HostProcessRecord
from .claude_code_telemetry import claude_home

#: Moves the place the folders are made in, for Claude Code and so for this.
ROOT_ENV = "CLAUDE_CODE_TMPDIR"
#: The folder of the numbered ones.
_NUMBERED = "s"
_NUMBER = re.compile(r"\d{6,}")
#: What the entry that proves a numbered folder has, as it stands in the record.
_PROOF = b'"scratchpadDirectory"'


class ClaudeCodeFolders:
    """The open conversations and the folders of each (``patterns.rst#gof.adapter``)."""

    def __init__(self, root: Path | None = None, home: Path | None = None,
                 probe: ClaudeCodeProbe | None = None,
                 began: Callable[[HostProcessRecord], bool] | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self._root = root if root is not None else users_folder()
        self._home = home if home is not None else claude_home()
        self._probe = probe if probe is not None else ClaudeCodeProbe(home=self._home)
        self._runs = began if began is not None else self._is_running
        self._clock = clock

    def open_conversations(self) -> list[str]:
        """The conversations whose program runs now, by Claude Code's own record of its programs;
        none where that cannot be read."""
        try:
            records = self._probe.host_processes()
        except (OSError, ValueError):
            return []
        return list(dict.fromkeys(one.session_id for one in records if self._runs(one)))

    def folders_of(self, conversation: str, seconds: float) -> Own:
        """The temporary folders of ``conversation`` that are there, each proved to be its own, as far
        as ``seconds`` last."""
        if not conversation or os.sep in conversation or conversation.startswith("."):
            return Own(())
        until, found = self._clock() + seconds, {}
        for folder in self._looked_through(self._root.resolve(), conversation):
            if self._clock() >= until:
                return Own(tuple(found), whole=False)
            if folder is not None and _is_own(folder):
                found[folder] = None
        return Own(tuple(found))

    def _looked_through(self, root: Path, conversation: str) -> Iterator[Path | None]:
        """What may be a folder of ``conversation``, ``None`` for each place and each line of its record
        without one, so that whoever asks can stop at any of them: a record can be very long."""
        for project in _inside(root):
            yield project / conversation if project.name != _NUMBERED else None
        for project in _inside(self._home / "projects"):
            yield None
            try:
                with open(project / f"{conversation}.jsonl", "rb") as record:
                    for line in record:
                        yield _numbered_in(line, root) if _PROOF in line else None
            except OSError:
                continue

    def _is_running(self, record: HostProcessRecord) -> bool:
        """Whether its number is still that program's: a number can have been given to another."""
        facts = self._probe.process_facts(record.pid)
        if facts is None or not facts.is_host:
            return False
        return record.start is None or facts.start is None or record.start == facts.start


def users_folder() -> Path:
    """The folder Claude Code makes for this user, in which all of these lie."""
    return Path(os.environ.get(ROOT_ENV) or "/tmp") / f"claude-{os.getuid()}"


def _numbered_in(line: bytes, root: Path) -> Path | None:
    """The numbered folder below ``root`` the host's own entry ``line`` names, or ``None``."""
    try:
        entry = json.loads(line)
        attached = entry["attachment"]
        if entry["type"] != "attachment" or attached["type"] != "environment":
            return None
        named = Path(attached["snapshot"]["scratchpadDirectory"]).resolve()
    except (ValueError, KeyError, TypeError, OSError, RuntimeError):
        return None
    numbered = root / _NUMBERED
    folder = next((one for one in (named, *named.parents) if one.parent == numbered), None)
    return folder if folder is not None and _NUMBER.fullmatch(folder.name) else None


def _inside(folder: Path) -> list[Path]:
    """The folders directly in ``folder``; none where it cannot be read."""
    try:
        with os.scandir(folder) as found:
            return sorted(Path(one.path) for one in found if one.is_dir(follow_symlinks=False))
    except OSError:
        return []


def _is_own(folder: Path) -> bool:
    """Whether it is itself a folder of this user, and no link."""
    try:
        found = os.lstat(folder)
    except OSError:
        return False
    return stat.S_ISDIR(found.st_mode) and found.st_uid == os.getuid()
