"""One run per ecosystem: how a pipeline keeps them, and whose a file is.

A project may declare several ecosystems, each with a suite of its own, and a
gate has to ask the one that owns the file it judges (DEC_ADR_045_I3). A
pipeline's ``test_runs`` name their ecosystem; its coverage is kept in
``coverage_runs``, one ``{files, run}`` an ecosystem, so that the run of one
never overwrites the other's figures.

Every reader and writer of either comes here, so a record from before is read
in one place: it held one ``coverage`` and one ``coverage_run`` for the whole
pipeline, and that pair is the entry of the ecosystem its run names until that
ecosystem runs again. A run that names none, or one the project does not
declare (any more), is the primary's: with one ecosystem declared, every run
on record is its own, as it always was.

Pure functions over the record, so no pattern is named. An adapter's answer is
handed in, since this module imports none.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

#: The evidence field holding each ecosystem's last coverage run.
COVERAGE_RUNS = "coverage_runs"

#: Does this ecosystem own this path? ``Adapter.owns_path`` by ecosystem name.
Owns = Callable[[str, Path], bool]


def coverage_entry(files: Mapping[str, float], run: Mapping[str, Any]) -> dict[str, Any]:
    """One ecosystem's coverage as ``coverage_runs`` holds it: each file's
    figure, and the run that measured them."""
    return {"files": dict(files), "run": dict(run)}


def coverage_by_ecosystem(
    evidence: Mapping[str, Any], declared: Sequence[str]
) -> dict[str, dict[str, Any]]:
    """Each ecosystem's :func:`coverage_entry`, in declared order.

    An ecosystem with nothing recorded is absent, and so is an entry of the
    wrong shape, which says nothing a gate could use.
    """
    found: dict[str, dict[str, Any]] = {}

    def take(named: Any, files: Any, run: Any) -> None:
        entry = coverage_entry(_mapping(files), _mapping(run))
        if entry["files"] or entry["run"]:
            found[whose(named, declared)] = entry

    before = _mapping(evidence.get("coverage_run"))
    take(before.get("ecosystem"), evidence.get("coverage"), before)
    kept = _mapping(evidence.get(COVERAGE_RUNS))
    # The declared ones last, so one's own entry stands over a stray's.
    for named in sorted(kept, key=lambda name: name in declared):
        entry = _mapping(kept[named])
        take(named, entry.get("files"), entry.get("run"))
    return {ecosystem: found[ecosystem] for ecosystem in declared if ecosystem in found}


def last_tests(
    evidence: Mapping[str, Any], declared: Sequence[str]
) -> dict[str, Mapping[str, Any]]:
    """Each ecosystem's last test run, in declared order; one that ran none is
    absent."""
    runs = evidence.get("test_runs")
    last = {
        whose(run.get("ecosystem"), declared): run
        for run in (runs if isinstance(runs, list) else ())
        if isinstance(run, Mapping)
    }
    return {ecosystem: last[ecosystem] for ecosystem in declared if ecosystem in last}


def owner_of(path: str | Path, declared: Sequence[str], owns: Owns) -> str:
    """The ecosystem ``path``, spelled from the project's root, belongs to: the
    first declared one that says so, else the primary, as a selector nobody
    claims is (DEC_ADR_013_D2)."""
    return next((eco for eco in declared if owns(eco, Path(path))), declared[0])


def by_owner(
    paths: Iterable[str], declared: Sequence[str], owns: Owns
) -> dict[str, list[str]]:
    """``paths`` by :func:`owner_of`, in declared order; one that owns none of
    them is absent."""
    owned: dict[str, list[str]] = {}
    for path in paths:
        owned.setdefault(owner_of(path, declared, owns), []).append(path)
    return {ecosystem: owned[ecosystem] for ecosystem in declared if ecosystem in owned}


def asked(declared: Sequence[str], *groups: Iterable[str]) -> list[str]:
    """The ecosystems a gate asks, in declared order: those in any of
    ``groups``, which are the ones that ran and the ones a change touches."""
    named = {ecosystem for group in groups for ecosystem in group}
    return [ecosystem for ecosystem in declared if ecosystem in named]


def whose(named: Any, declared: Sequence[str]) -> str:
    """The declared ecosystem a run on record belongs to, ``named`` being what
    the record says: the primary where it says none the project declares."""
    return named if named in declared else declared[0]


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}
