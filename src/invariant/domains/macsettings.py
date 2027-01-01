"""The Mac's own settings file, watched for what nobody allowed (ADR-045 I17).

The user's file passes no landing. What the user said yes to is kept beside it
(``core/accepted``), and a looser value than that is named before the chain
starts a task and at every landing. Two halves are watched: the Mac's own keys,
and the defaults the file gives every project, which are compared as what a
project that sets nothing resolves to with and without them.

:class:`MacSettings` is a Repository (``patterns.rst#enterprise.repository``)
over ``accepted.json``, which its owner alone may read, and the ``Watch`` a
change of that file asks (``domains/settingplaces``).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ..core import accepted, home, settings
from ..core.accepted import CONFIRMED, SIGNED, Accepted, Ledger, Unaccepted
from ..core.settings_walk import value_of
from ..core.store import JsonStore
from ..core.textfile import read_exact, write_exact
from .settingplaces import FactsOf, Word, empty_project


@dataclass
class MacSettings:
    """What the user's file says, what of it was accepted, and what was not."""

    facts_of: FactsOf
    env: Mapping[str, str]
    #: What was found last, and the files as they stood then (:meth:`watched`).
    _seen: tuple[Any, list[Unaccepted]] | None = field(default=None, repr=False, compare=False)

    @property
    def path(self) -> Path:
        return home.invariant_home(self.env) / accepted.FILE

    def stands(self) -> tuple[dict[str, Any], dict[str, Any]]:
        """The settings the file sets with what holds, and what would hold
        without them, where that is not simply nothing set."""
        config = home.load_user_config(self.env)
        blocks = {"chain": config.chain, "signing": config.signing, "storage": config.storage}
        now = {f"{block}.{key}": value for block, held in blocks.items()
               for key, value in held.items() if value not in (None, [])}
        if config.repos:
            now["repos"] = config.repos
        with_, without = (empty_project(one, self.env)
                          for one in (config, replace(config, defaults={})))
        bare: dict[str, Any] = {}
        for dotted in with_.provenance:
            if not with_.source_of(dotted).startswith("user:"):
                continue
            found = settings.catalogue().find(dotted)
            if found is None or (found.entry.family and found.part is None):
                continue
            key = dotted if found.entry.family else found.entry.key
            found = settings.find(key)
            now[key], bare[key] = value_of(with_, found), value_of(without, found)
        for key in self._kept_defaults(now):
            bare[key] = value_of(without, settings.find(key))
        return now, bare

    def _kept_defaults(self, now: Mapping[str, Any]) -> list[str]:
        """The projects' settings that were accepted once and are gone again."""
        ledger = self.ledger()
        return [key for key in (ledger.accepted if ledger is not None else ())
                if key not in now and (found := settings.catalogue().find(key)) is not None
                and found.entry.on == "project"]

    def ledger(self) -> Ledger | None:
        """What was accepted, ``None`` before watching began."""
        return accepted.parsed(read_exact(self.path))

    def begin(self, when: str) -> Ledger:
        """Take what stands as the first of it, where nothing is kept yet."""
        with JsonStore(home.invariant_home(self.env)).lock(accepted.FILE):
            ledger = self.ledger()
            if ledger is None:
                ledger = accepted.begun(self.stands()[0], when)
                self._keep(ledger)
        return ledger

    def accept(self, key: str, value: Any, how: str, by: str, when: str,
               record: str | None = None) -> None:
        """Keep the user's yes to a value."""
        with JsonStore(home.invariant_home(self.env)).lock(accepted.FILE):
            ledger = self.ledger() or Ledger()
            self._keep(ledger.with_(Accepted(key, value, how, when, by, record)))

    def keep(self, word: Word) -> None:
        """Keep the user's word for a value that was just written."""
        self.begin(word.date)
        self.accept(word.key, word.value, SIGNED if word.record is not None else CONFIRMED,
                    word.by, word.date, word.record)

    def owed(self, key: str) -> Unaccepted | None:
        """What stands there for ``key`` that nobody allowed."""
        return next((one for one in self.problems() if one.key == key), None)

    def accept_as_it_stands(self, key: str, how: str, by: str, when: str,
                            record: str | None = None) -> None:
        """Keep the user's yes to what a command of its own just wrote: a
        passkey added or revoked, a store linked. That command asks for itself,
        and ``config set`` never writes such a key. Before watching began nothing
        is kept, since its first look takes all that stands; and a value that is
        the accepted one keeps the word it has."""
        ledger, value = self.ledger(), self.stands()[0].get(key)
        if ledger is None or (key in ledger.accepted and ledger.accepted[key].value == value):
            return
        self.accept(key, value, how, by, when, record)

    def _keep(self, ledger: Ledger) -> None:
        write_exact(self.path, accepted.written(ledger), private=True)

    def problems(self) -> list[Unaccepted]:
        """What is looser than accepted, each with its sentence. Nothing before
        watching began. A list that cannot be read is refused, never empty."""
        ledger = self.ledger()
        if ledger is None:
            return []
        now, without = self.stands()
        return accepted.unaccepted(ledger, now, without, self.facts_of(None))

    def watched(self, when: str) -> list[Unaccepted]:
        """:meth:`problems`, with watching begun where it had not.

        What the chain asks at every tick and the landing at a merge, so the
        files are read again only once one of them changed.
        """
        stood = self._stood()
        if self._seen is None or self._seen[0] != stood:
            self._seen = None
            if self.ledger() is None:
                self.begin(when)
                stood = self._stood()
            self._seen = (stood, self.problems())
        return list(self._seen[1])

    def _stood(self) -> tuple[Any, ...]:
        """The user's file and the list beside it, by what changes when one is
        written."""
        found = []
        for path in (home.user_config_path(self.env), self.path):
            try:
                stat = path.stat()
            except (FileNotFoundError, NotADirectoryError):
                found.append(None)
            else:
                found.append((stat.st_ino, stat.st_mtime_ns, stat.st_size))
        return tuple(found)
