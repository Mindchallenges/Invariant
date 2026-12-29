"""A project's house rules, read into rules again where anything they were made from is another
(DEC_ADR_050_D7).

Validating a ruleset takes up to a tenth of a second, and a read of the machine asks for each project's.
:class:`KeptRules` stands before ``core/guidelines.load``, a Proxy (``patterns.rst#gof.proxy``), with its
arguments and its errors. What it is made from is known in full: the ruleset's text, every file the text
names (its registries and its catalogue, which the ruleset lists with a digest of what was read), what
else the caller hands in, and the project's files where the load asked for them. All of it is looked at
each time. A gate, a landing and a command load for themselves.
"""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..core import guidelines
from ..core.guidelines import Ruleset

#: How many rulesets are held. Each is of one file, so this is as many projects.
RULESETS = 32


@dataclass(frozen=True)
class _Loaded:
    given: tuple[Any, ...]
    #: The project's files, where the load asked for them, else ``None``.
    files: tuple[tuple[str, ...] | None] | None
    ruleset: Ruleset


class KeptRules:
    """The last ruleset of each file, until it would be another. One that is refused is not kept. The
    rules are values nobody can change, so everybody is given the same."""

    def __init__(self, load: Callable[..., Ruleset] = guidelines.load) -> None:
        self._load = load
        self._held: OrderedDict[str, _Loaded] = OrderedDict()

    def __len__(self) -> int:
        return len(self._held)

    def load(self, path: Path, *, registered: Collection[str], root: Path | None = None,
             engines: Collection[str] | None = None, sources: Collection[str] | None = None,
             files: Callable[[], Iterable[str] | None] | None = None) -> Ruleset:
        """As ``core/guidelines.load``."""
        key = str(path)
        given = (frozenset(registered), str(root), None if engines is None else frozenset(engines),
                 None if sources is None else frozenset(sources), files is None)
        held = self._held.get(key)
        if held is not None and held.given == given and _still(held, Path(path), root, files):
            return held.ruleset
        self._held.pop(key, None)
        asked: list[tuple[str, ...] | None] = []

        def listed() -> Iterable[str] | None:
            asked.append(_listed(files))
            return asked[-1]

        ruleset = self._load(path, registered=registered, root=root, engines=engines, sources=sources,
                             files=None if files is None else listed)
        self._held[key] = _Loaded(given, (asked[-1],) if asked else None, ruleset)
        while len(self._held) > RULESETS:
            self._held.popitem(last=False)
        return ruleset


def _listed(files: Callable[[], Iterable[str] | None] | None) -> tuple[str, ...] | None:
    found = files() if files is not None else None
    return None if found is None else tuple(found)


def _still(held: _Loaded, path: Path, root: Path | None,
           files: Callable[[], Iterable[str] | None] | None) -> bool:
    """Whether everything ``held`` was made from says what it said."""
    named = [(path, held.ruleset.digest)]
    named += [(Path(root or "") / one.path, one.digest)
              for one in (*held.ruleset.registries, held.ruleset.catalogue) if one is not None]
    try:
        if any(guidelines.digest_of(file.read_bytes()) != digest for file, digest in named):
            return False
    except OSError:
        return False
    return held.files is None or held.files[0] == _listed(files)
