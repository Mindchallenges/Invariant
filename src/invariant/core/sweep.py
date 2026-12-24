"""The sweep's pure half: its record, the diff against the last one, and age.

A sweep runs the whole suite on a cadence and files what it finds (ADR-010
D4). Everything here is arithmetic over records and keys, apart from reading
committed records through ``core/git`` — the same shape as ``core/plan``, so
that a rule (``sweep.fresh``, and the advisory coverage verdict) can ask about
the last sweep without importing a domain. Running anything, filing anything
and committing anything is ``domains/sweep``'s.

A finding is named by one KEY, and the key is what deduplicates it across
sweeps and machines: ``test:<id>`` a test red again when run alone,
``flaky:<id>`` one green alone, ``floor:<path>`` a held file under the floor,
``suite:red`` a red run whose failing tests cannot be named
(``suite:red:<ecosystem>`` where the suite is a further ecosystem's),
``removal:<run key>`` a red run of the plugins map's removal matrix (ADR-033
D16, DEC_ADR_033_I4), and ``build:<target>`` and ``integration:<target>`` a red
leg of the manifest's target matrix (ADR-041 D3, DEC_ADR_041_I3).

A project with several ecosystems has a suite for each (DEC_ADR_045_I3). A
record's flat fields are the primary's and its ``suites`` holds a part per
further one; :meth:`SweepRecord.suite` answers for any of them, so no reader
asks which is the primary. Each suite is compared with the last sweep that ran
it (:func:`last_run_of`, :func:`suite_diff`).
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from dataclasses import asdict, dataclass, field, fields, replace
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from . import git
from .manifest import project_relative

RECORD_VERSION = 1

#: At most this many new reds are re-run alone (ruling 8). Beyond it the run is
#: read as systemic — a broken build, a fixture, an environment leak — and one
#: ``suite:red`` item stands for all of them.
RERUN_CAP = 20

SUITE_RED = "suite:red"

#: The manifest command keys a sweep may run. The record names the key, never
#: the resolved command: that carries a per-run path under the state root.
COMMAND_KEYS = ("coverage", "test")

#: Item statuses that claim the defect is gone. An item in one of these whose
#: key is still red is a regression signal, named as such and never re-filed.
_CLAIMED_FIXED = frozenset({"fixed", "verified"})


def suite_red_key(ecosystem: str) -> str:
    """:data:`SUITE_RED` for a further ecosystem's suite: ``suite:red:<ecosystem>``."""
    return f"{SUITE_RED}:{ecosystem}"


def test_key(test_id: str) -> str:
    return f"test:{test_id}"


def flaky_key(test_id: str) -> str:
    return f"flaky:{test_id}"


def floor_key(path: str) -> str:
    return f"floor:{path}"


#: A removal run's outcomes in a record (DEC_ADR_033_I4): green, red (or one
#: that executed nothing), and one no selector names, never run.
REMOVAL_OUTCOMES = ("pass", "fail", "unfilled")


def removal_key(run_key: str) -> str:
    """The finding key of a red removal run: ``removal:<run key>``."""
    return f"removal:{run_key}"


def removal_reds(entries: Sequence[Mapping[str, Any]] | None) -> set[str]:
    """The finding keys of a recorded matrix's red runs; none for no matrix."""
    return {
        removal_key(str(entry.get("key")))
        for entry in entries or ()
        if isinstance(entry, Mapping) and entry.get("outcome") == "fail"
    }


#: A target's legs, in the order the sweep runs them (ADR-041 D3).
LEGS = ("build", "integration")

#: A target leg's outcomes in a record (ADR-041 D3, D4): green; red (a timeout,
#: a command that could not start, a hazard, or an integration leg that
#: executed nothing); the target's declared ``owed_exit``; and an integration
#: leg not run after its build was red or owed.
BUILD_OUTCOMES = ("pass", "fail", "owed", "unfilled")

#: The outcomes that judged nothing about the leg this sweep.
_UNJUDGED = frozenset({"owed", "unfilled"})


def leg_key(leg: str, target: str) -> str:
    """The finding key of a target leg: ``build:<target>`` or ``integration:<target>``."""
    return f"{leg}:{target}"


def leg_outcome(exit_code: int | None, *, owed_exit: int | None, trusted: bool) -> str:
    """One leg's outcome (ADR-041 D4).

    No exit status (a timeout, a command that could not be formed or started)
    is ``fail``. The target's ``owed_exit`` is ``owed``, and nothing else ever
    is. Exit 0 is ``pass`` only where the leg's reading ``trusted`` it (no
    hazard, and for an integration leg tests executed); anything else fails.
    """
    if exit_code is None:
        return "fail"
    if owed_exit is not None and exit_code == owed_exit:
        return "owed"
    return "pass" if exit_code == 0 and trusted else "fail"


def _legs_with(entries: Sequence[Mapping[str, Any]] | None, outcomes: Collection[str]) -> set[str]:
    return {
        leg_key(str(entry.get("leg")), str(entry.get("target")))
        for entry in entries or ()
        if isinstance(entry, Mapping) and entry.get("outcome") in outcomes
    }


def leg_reds(entries: Sequence[Mapping[str, Any]] | None) -> set[str]:
    """The finding keys of a recorded target matrix's red legs; none for no matrix."""
    return _legs_with(entries, ("fail",))


def leg_unjudged(entries: Sequence[Mapping[str, Any]] | None) -> set[str]:
    """The keys of legs a sweep could not judge: owed, or unfilled after their
    build. Neither still broken nor recovered."""
    return _legs_with(entries, _UNJUDGED)


def test_id_of(key: str) -> str | None:
    """The test identity a ``test:`` or ``flaky:`` key names, else ``None``."""
    for prefix in ("test:", "flaky:"):
        if key.startswith(prefix):
            return key[len(prefix):]
    return None


def claiming_keys(key: str) -> tuple[str, ...]:
    """Every key an open item may carry that claims ``key`` (D7).

    A test is one defect whether it was filed red or flaky, so either form
    suppresses both: an item filed by hand claims a flaky test by carrying
    ``sweep_key: flaky:<id>``, and the sweep will not file its red form beside it.
    """
    test_id = test_id_of(key)
    if test_id is None:
        return (key,)
    return (test_key(test_id), flaky_key(test_id))


#: Where the records live when ``paths.sweeps`` is not set (ADR-010 D9).
DEFAULT_DIRECTORY = "docs/sweeps"

#: How late a sweep may be before it is called stale, when the manifest does
#: not say (ruling 5): the warning starts after day 10 on a weekly cadence.
DEFAULT_GRACE_DAYS = 3


def directory_of(manifest: Any) -> str:
    """``paths.sweeps``, spelled project-relative: the one spelling every reader uses."""
    declared = manifest.get("paths.sweeps") or DEFAULT_DIRECTORY
    return project_relative(declared, [Path(manifest.root)]) or DEFAULT_DIRECTORY


def cadence_of(manifest: Any) -> tuple[int | None, int]:
    """``(cadence_days, grace_days)`` as configured; ``None`` is no cadence."""
    schedule = manifest.get("methodology.gates.schedule") or {}
    return schedule.get("cadence_days"), int(schedule.get("grace_days", DEFAULT_GRACE_DAYS))


def utc_today() -> date:
    """Today as a bare UTC date, the only clock a record's age is read against."""
    return datetime.now(timezone.utc).date()


class SweepRecordError(ValueError):
    """A committed sweep record that does not have the version 1 shape."""


#: How many hex digits of a commit hash a sweep persists (BUG_090). A full
#: forty-digit hash is exactly what the opt-in ``device_ids`` privacy pattern
#: matches, so a record, a filed item or a commit message carrying one is
#: refused by the scan a project with that pattern runs on the sweep's output.
SHORT_HASH = 12

#: The shortest prefix a reader takes as naming a commit, git's own default.
MIN_PREFIX = 7


def short_hash(commit: str) -> str:
    """The first :data:`SHORT_HASH` hex digits: the one spelling a sweep writes."""
    return commit[:SHORT_HASH]


def same_commit(recorded: str, named: str) -> bool:
    """Whether ``named`` names the commit a record holds, by prefix either way.

    Records written before BUG_090 hold full hashes and later ones hold short
    hashes, so neither side is assumed to be the longer: a short name matches
    an old full hash, and a full one pasted from ``git log`` matches a new short
    hash. Fewer than :data:`MIN_PREFIX` digits on either side names nothing.
    """
    recorded, named = recorded.strip().lower(), named.strip().lower()
    if min(len(recorded), len(named)) < MIN_PREFIX:
        return False
    return recorded.startswith(named) or named.startswith(recorded)


def record_name(ran_on: str, head: str) -> str:
    """``<date>-<short head>.json``: one file per sweep."""
    return f"{ran_on}-{short_hash(head)}.json"


#: What a sweep did with an ecosystem's suite: ran it, or could not start it.
RAN = "ran"
UNRUN = "unrun"
SUITE_OUTCOMES = (RAN, UNRUN)


@dataclass(frozen=True)
class SuiteRun:
    """One ecosystem's suite in one sweep (DEC_ADR_045_I3).

    A value object (``patterns.rst#domain.value-object``). ``why`` says why a
    suite is ``unrun``, or how one that named no test ended. One that did not
    run is neither green nor red, so its ``passed`` is ``None``.
    """

    command: str
    outcome: str = RAN
    why: str = ""
    executed: int | None = None
    failed: int | None = None
    passed: bool | None = None
    failing: list[str] | None = None
    flaky: list[str] = field(default_factory=list)
    files: dict[str, float] = field(default_factory=dict)
    hazards: list[str] = field(default_factory=list)

    @property
    def ran(self) -> bool:
        return self.outcome == RAN

    @property
    def measured(self) -> bool:
        """Whether ``files`` are figures: a suite run without coverage has none."""
        return self.ran and self.command == "coverage"

    @classmethod
    def from_dict(cls, raw: Any) -> SuiteRun:
        """A part from its committed form, as strictly as the record is read."""
        if not isinstance(raw, Mapping):
            raise SweepRecordError("a suite in a sweep record is a JSON object")
        missing = [f.name for f in fields(cls) if f.name not in raw]
        if missing:
            raise SweepRecordError(f"a suite is missing field(s): {', '.join(missing)}")
        judged = bool if raw["outcome"] == RAN else type(None)
        checks = (
            ("command", lambda v: v in COMMAND_KEYS),
            ("outcome", lambda v: v in SUITE_OUTCOMES),
            ("why", lambda v: isinstance(v, str)),
            ("passed", lambda v: isinstance(v, judged)),
            ("failing", lambda v: v is None or _strings(v)),
            ("flaky", _strings),
            ("files", lambda v: isinstance(v, Mapping)),
            ("hazards", _strings),
        )
        for name, ok in checks:
            if not ok(raw[name]):
                raise SweepRecordError(f"a suite's {name!r} has the wrong shape: {raw[name]!r}")
        values = {f.name: raw[f.name] for f in fields(cls)}
        return cls(**{**values, "files": _figures(raw["files"])})


@dataclass(frozen=True)
class SweepRecord:
    """One sweep, as committed (ADR-010 D9).

    Short hashes, a bare date, project-relative paths, test identities and a
    manifest command key: nothing that is a clock time, a host, a session, an
    absolute path or a full commit hash, so the record is privacy-clean by
    construction under every shipped pattern (and scanned anyway before it is
    committed). ``head`` and ``previous`` are written short; a record committed
    before BUG_090 holds full hashes and is read as it is, so a reader compares
    them through :func:`same_commit`.
    """

    seq: int
    ran_on: str
    branch: str
    head: str
    previous: str | None
    command: str
    executed: int | None
    failed: int | None
    #: Whether the run exited green. Not derivable from ``failed``: an adapter
    #: that counts nothing reports ``None`` for both outcomes.
    passed: bool
    failing: list[str] | None
    flaky: list[str] = field(default_factory=list)
    files: dict[str, float] = field(default_factory=dict)
    floor: float = 0.0
    hazards: list[str] = field(default_factory=list)
    filed: list[dict] = field(default_factory=list)
    still_broken: list[dict] = field(default_factory=list)
    recovered: list[str] = field(default_factory=list)
    version: int = RECORD_VERSION
    #: The removal matrix (DEC_ADR_033_I4): one ``{key, mode, plugin, profile,
    #: selector, outcome}`` per run, ``None`` where it was not run. Additive:
    #: a record written before it has none and still reads at version 1.
    removal: list[dict] | None = None
    #: The target matrix (ADR-041 D3, DEC_ADR_041_I3): one ``{target, leg,
    #: ecosystem, outcome, failing}`` per declared leg, ``None`` where the
    #: manifest declares no target. Additive, as ``removal`` is.
    builds: list[dict] | None = None
    #: The ecosystem whose suite the flat fields are; ``None`` on a record from
    #: before, which :func:`read_records` gives its reader's. Additive.
    primary: str | None = None
    #: Every further ecosystem's suite, by name (DEC_ADR_045_I3); ``None``
    #: where the manifest declared none. Additive, as ``removal`` is.
    suites: dict[str, SuiteRun] | None = None

    @property
    def name(self) -> str:
        return record_name(self.ran_on, self.head)

    def suite(self, ecosystem: str) -> SuiteRun | None:
        """What this sweep did with ``ecosystem``'s suite, the primary's or a
        further one's; ``None`` where the record holds nothing of it."""
        if self.suites and ecosystem in self.suites:
            return self.suites[ecosystem]
        return self._flat_suite() if ecosystem == self.primary else None

    def _flat_suite(self) -> SuiteRun:
        """The flat fields as the suite they are."""
        return SuiteRun(
            command=self.command, executed=self.executed, failed=self.failed,
            passed=self.passed, failing=self.failing, flaky=self.flaky,
            files=self.files, hazards=self.hazards,
        )

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n"

    @classmethod
    def from_dict(cls, raw: Any) -> SweepRecord:
        """A record from its committed form, or :class:`SweepRecordError`.

        Strict, because a record is a BASELINE: a field read wrongly moves
        every finding of the next sweep between "new" and "still broken".
        """
        if not isinstance(raw, Mapping):
            raise SweepRecordError("a sweep record is a JSON object")
        if raw.get("version") != RECORD_VERSION:
            raise SweepRecordError(f"unsupported sweep record version {raw.get('version')!r}")
        missing = [f.name for f in fields(cls) if f.name not in raw and f.name not in _ADDED]
        if missing:
            raise SweepRecordError(f"missing field(s): {', '.join(missing)}")
        checks = (
            ("seq", lambda v: isinstance(v, int) and not isinstance(v, bool)),
            ("ran_on", lambda v: isinstance(v, str)),
            ("branch", lambda v: isinstance(v, str)),
            ("head", lambda v: isinstance(v, str) and bool(v)),
            ("previous", lambda v: v is None or isinstance(v, str)),
            ("command", lambda v: v in COMMAND_KEYS),
            ("passed", lambda v: isinstance(v, bool)),
            ("failing", lambda v: v is None or _strings(v)),
            ("flaky", _strings),
            ("files", lambda v: isinstance(v, Mapping)),
            ("hazards", _strings),
            ("recovered", _strings),
            ("filed", lambda v: isinstance(v, list)),
            ("still_broken", lambda v: isinstance(v, list)),
            ("removal", _matrix),
            ("builds", _legs),
            ("primary", lambda v: v is None or isinstance(v, str)),
            ("suites", lambda v: v is None or isinstance(v, Mapping)),
        )
        for name, ok in checks:
            if not ok(raw.get(name)):
                raise SweepRecordError(f"field {name!r} has the wrong shape: {raw.get(name)!r}")
        suites = raw.get("suites")
        values = {f.name: raw.get(f.name) for f in fields(cls)}
        values.update(
            files=_figures(raw["files"]),
            floor=_figures({"floor": raw["floor"]})["floor"],
            suites=None if suites is None else {
                str(ecosystem): SuiteRun.from_dict(part) for ecosystem, part in suites.items()
            },
        )
        return cls(**values)


def _figures(raw: Mapping[Any, Any]) -> dict[str, float]:
    """Figures by name, or :class:`SweepRecordError`."""
    try:
        return {str(k): float(v) for k, v in raw.items()}
    except (TypeError, ValueError) as exc:
        raise SweepRecordError(f"a figure is not a number: {exc}") from None


def _strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


#: Fields a record may lack, read as their default: added after version 1
#: shipped, without a version bump, since an older reader ignores them.
_ADDED = frozenset({"removal", "builds", "primary", "suites"})


def _matrix(value: Any) -> bool:
    """``removal`` is ``None`` or a list of entries, each with a string key and
    one of the outcomes."""
    if value is None:
        return True
    return isinstance(value, list) and all(
        isinstance(entry, Mapping) and isinstance(entry.get("key"), str)
        and entry.get("outcome") in REMOVAL_OUTCOMES
        for entry in value
    )


def _legs(value: Any) -> bool:
    """``builds`` is ``None`` or a list of entries, each naming its target by a
    string, one of the legs and one of the outcomes, its ``failing`` ``None`` or
    a list of test identities."""
    if value is None:
        return True
    return isinstance(value, list) and all(
        isinstance(entry, Mapping) and isinstance(entry.get("target"), str)
        and entry.get("leg") in LEGS and entry.get("outcome") in BUILD_OUTCOMES
        and (entry.get("failing") is None or _strings(entry.get("failing")))
        for entry in value
    )


def read_records(
    cwd: Path, ref: str, directory: str, primary: str | None = None
) -> tuple[list[SweepRecord], list[str]] | None:
    """Every committed record under ``directory`` at ``ref``, and the unreadable.

    Read from git, never from the working tree (D9): a record left uncommitted
    by a refused commit is not a baseline, and a worktree cut before the
    latest sweep still sees it through its base branch. Returns ``(records,
    paths that are not readable records)``; ``None`` when the ref cannot be
    read at all. Files that are not ``.json`` are not records and are ignored.
    ``primary`` is the project's, which a record that names none is read as.
    """
    directory = str(directory).strip().removeprefix("./").strip("/")
    paths = git.tree_paths(cwd, ref, directory)
    if paths is None:
        return None
    records: list[SweepRecord] = []
    unreadable: list[str] = []
    for path in sorted(paths):
        if not path.endswith(".json"):
            continue
        text = git.file_at(cwd, ref, path)
        try:
            record = SweepRecord.from_dict(json.loads(text or ""))
        except (ValueError, TypeError):
            unreadable.append(path)
            continue
        records.append(record if record.primary else replace(record, primary=primary))
    return records, unreadable


def latest(records: Sequence[SweepRecord], branch: str) -> SweepRecord | None:
    """The record with the highest ``seq`` among those on ``branch``."""
    mine = [r for r in records if r.branch == branch]
    return max(mine, key=lambda r: r.seq) if mine else None


def last_run_of(
    records: Sequence[SweepRecord], branch: str, ecosystem: str
) -> SweepRecord | None:
    """The last sweep on ``branch`` that ran ``ecosystem``'s suite: what its
    next run is compared with, however many sweeps could not start it since."""
    return latest(
        [r for r in records if (suite := r.suite(ecosystem)) is not None and suite.ran], branch
    )


def without_a_run(record: SweepRecord, declared: Sequence[str]) -> dict[str, str]:
    """The ``declared`` ecosystems whose suite ``record``'s sweep did not run,
    each with the reason: nothing else would say that one is not checked."""
    found: dict[str, str] = {}
    for ecosystem in declared:
        suite = record.suite(ecosystem)
        if suite is None:
            found[ecosystem] = "that sweep has no record of its suite"
        elif not suite.ran:
            found[ecosystem] = suite.why
    return found


@dataclass(frozen=True)
class LastSweep:
    """The last committed sweep on one branch, as a reader of it sees it.

    ``readable`` is False when git could not read the branch at all, which is
    a different answer from "no sweep recorded": the first is a question
    nobody could answer, and neither is a fresh sweep.
    """

    branch: str | None
    record: SweepRecord | None
    readable: bool = True
    unreadable: list[str] = field(default_factory=list)


def last_on(
    cwd: Path, branch: str | None, directory: str, primary: str | None = None
) -> LastSweep:
    """The latest record committed on ``branch``, read at that branch's tip.

    Read from the branch, not ``HEAD``: a session worktree is on its own
    branch, cut before the latest sweep landed on its base, and freshness is a
    question about the base (D9). ``branch`` ``None`` (a detached HEAD with no
    session to name a base) reads nothing and says so. ``primary`` is as
    :func:`read_records` takes it.
    """
    if not branch:
        return LastSweep(None, None, readable=False)
    read = read_records(cwd, branch, directory, primary)
    if read is None:
        return LastSweep(branch, None, readable=False)
    records, unreadable = read
    return LastSweep(branch, latest(records, branch), True, unreadable)


# -- the diff ----------------------------------------------------------------


def red_keys(
    passed: bool | None, failing: Sequence[str] | None, red_key: str = SUITE_RED
) -> set[str]:
    """The keys a run's reds are named by.

    A red run whose failing tests the adapter could not name — ``None``, or an
    empty list from a run that failed anyway — is one ``suite:red``, or the
    ``red_key`` of the suite's own ecosystem: there is no identity to file
    under, and inventing one would split one defect into several or merge
    several into one.
    """
    if passed:
        return set()
    if not failing:
        return {red_key}
    return {test_key(t) for t in failing}


def _recorded_reds(suite: SuiteRun, red_key: str) -> set[str]:
    """The red keys a suite on record stands for.

    As :func:`red_keys`, except that a red run whose every red was found flaky
    recorded no failing test and stands for nothing red: its flakes are in
    ``flaky``, and reading it as ``suite:red`` would report a recovery from a
    red that was never filed.
    """
    if not suite.passed and not suite.failing and suite.failing is not None and suite.flaky:
        return set()
    return red_keys(suite.passed, suite.failing, red_key)


def _floor_keys(below: Mapping[str, float] | None) -> set[str]:
    return {floor_key(p) for p in (below or {})}


@dataclass(frozen=True)
class Diff:
    """This sweep's findings against the last one, by key.

    ``baseline`` is a first sweep on the branch, or the first of one suite:
    nothing is new, nothing is filed (ruling 7). ``unbaselined`` holds floor keys with no previous figures
    to compare against — the last sweep ran no coverage — which are reported
    and never filed as drops.
    """

    baseline: bool
    current: list[str]
    new: list[str]
    still_broken: list[str]
    recovered: list[str]
    unbaselined: list[str]
    floor_drops: dict[str, float]

    @property
    def new_test_ids(self) -> list[str]:
        return sorted(t for k in self.new if (t := test_id_of(k)) is not None)


def diff(
    previous: SweepRecord | None,
    *,
    passed: bool,
    failing: Sequence[str] | None,
    below_now: Mapping[str, float],
    below_before: Mapping[str, float] | None,
    removal_reds: Collection[str] = (),
    leg_reds: Collection[str] = (),
    unjudged: Collection[str] = (),
    primary: str | None = None,
) -> Diff:
    """Classify this sweep's findings against ``previous``.

    ``below_now`` and ``below_before`` are the held files under the floor now
    and at the last sweep, judged by ONE policy (``core.rules.sweep_below_floor``)
    so a change of policy between sweeps cannot read as a drop. A floor drop is
    a file below now that was not below, or did not exist, last time (D4 step
    5). ``below_before`` is ``None`` when the last sweep measured no coverage.
    ``removal_reds`` are this sweep's red removal runs (``removal:<key>``,
    DEC_ADR_033_I4); against a last sweep that recorded no matrix they are
    reported and never new, as floor keys are against one with no coverage.
    ``leg_reds`` are this sweep's red target legs (ADR-041 D3), read the same
    way against a last sweep that recorded no ``builds``; ``unjudged`` are the
    legs it recorded owed or unfilled, which are neither still broken nor
    recovered.

    This is :func:`suite_diff` over the primary's suite beside
    :func:`matrix_diff`: a suite's keys and a matrix's never meet. ``primary``
    names the ecosystem whose suite was run; where ``previous`` was another's,
    its flat fields are not compared with it.
    """
    before = None
    if previous is not None:
        before = previous._flat_suite() if primary is None else previous.suite(primary)
    suite = suite_diff(
        before if before is not None and before.ran else None,
        SuiteRun(command="test", passed=passed, failing=None if failing is None else list(failing)),
        below_now=below_now, below_before=below_before,
    )
    matrices = matrix_diff(
        previous, removal_reds=removal_reds, leg_reds=leg_reds, unjudged=unjudged
    )
    return Diff(
        baseline=previous is None,
        current=sorted(suite.current + matrices.current),
        new=sorted(suite.new + matrices.new),
        still_broken=sorted(suite.still_broken + matrices.still_broken),
        recovered=sorted(suite.recovered + matrices.recovered),
        unbaselined=sorted(suite.unbaselined + matrices.unbaselined),
        floor_drops=suite.floor_drops,
    )


def suite_diff(
    before: SuiteRun | None,
    now: SuiteRun,
    *,
    below_now: Mapping[str, float],
    below_before: Mapping[str, float] | None,
    red_key: str = SUITE_RED,
) -> Diff:
    """One ecosystem's findings against the last sweep that ran its suite.

    ``before`` is that sweep's run of it (:func:`last_run_of`), ``None`` where
    none ever did: then its reds are told and not filed, as a first sweep's
    are. A suite that was not run ``now`` says nothing, so nothing of it is
    still broken or recovered. ``below_now`` and ``below_before`` are as
    :func:`diff` takes them, of this suite's files. ``red_key`` names a red
    whose tests have no names (:func:`suite_red_key` for a further ecosystem).
    """
    if not now.ran:
        return Diff(False, [], [], [], [], [], {})
    floors = _floor_keys(below_now)
    found = _compared(
        red_keys(now.passed, now.failing, red_key) | floors,
        None if before is None else _recorded_reds(before, red_key) | _floor_keys(below_before),
        floors if below_before is None else set(),
    )
    new = set(found.new)
    return replace(
        found, floor_drops={p: pct for p, pct in below_now.items() if floor_key(p) in new}
    )


def matrix_diff(
    previous: SweepRecord | None,
    *,
    removal_reds: Collection[str] = (),
    leg_reds: Collection[str] = (),
    unjudged: Collection[str] = (),
) -> Diff:
    """The removal and the target matrix's findings against the last sweep's,
    which run once a sweep whatever the ecosystems: as :func:`diff` says."""
    current = set(removal_reds) | set(leg_reds)
    if previous is None:
        return _compared(current, None, set())
    unbaselined = set(removal_reds) if previous.removal is None else set()
    if previous.builds is None:
        unbaselined |= set(leg_reds)
    before = _matrix_reds(previous.removal) | _legs_red(previous.builds)
    return _compared(current, before, unbaselined, unjudged)


def _compared(
    current: set[str],
    before: set[str] | None,
    unbaselined: set[str],
    unjudged: Collection[str] = (),
) -> Diff:
    """``current`` keys against those of ``before``; ``None`` is a baseline."""
    if before is None:
        return Diff(True, sorted(current), [], [], [], [], {})
    comparable = current - unbaselined
    return Diff(
        baseline=False,
        current=sorted(current),
        new=sorted(comparable - before),
        still_broken=sorted(comparable & before),
        recovered=sorted(before - current - set(unjudged)),
        unbaselined=sorted(unbaselined),
        floor_drops={},
    )


#: :func:`removal_reds` and :func:`leg_reds` under names
#: :func:`matrix_diff`'s parameters do not shadow.
_matrix_reds = removal_reds
_legs_red = leg_reds


def needs_reruns(found: Diff) -> bool:
    """Whether each new red is re-run alone, or the cap has been passed."""
    return not found.baseline and 0 < len(found.new_test_ids) <= RERUN_CAP


@dataclass(frozen=True)
class Settled:
    """The new findings once each new red's isolated re-run is known (D7)."""

    to_file: list[str]
    confirmed: list[str]
    flaky: list[str]
    over_cap: bool
    #: How many new test reds there were, re-run or not.
    reds: int = 0


def settle(
    found: Diff, red_again: Mapping[str, bool] | None, red_key: str = SUITE_RED
) -> Settled:
    """Turn new test reds into ``test:`` and ``flaky:`` keys, or one ``suite:red``.

    ``red_again`` maps a test id to whether its re-run was red. A test with no
    answer is kept as a red: a re-run that never happened proves nothing about
    flakiness. Beyond :data:`RERUN_CAP` no per-test key is filed at all, only
    ``red_key``. Each ecosystem's findings settle by themselves, so the cap
    counts each by itself.
    """
    if found.baseline:
        return Settled([], [], [], False)
    others = [k for k in found.new if test_id_of(k) is None]
    ids = found.new_test_ids
    if len(ids) > RERUN_CAP:
        keys = sorted(set(others) | {red_key})
        return Settled(keys, [], [], True, len(ids))
    answers = red_again or {}
    flaky = [t for t in ids if answers.get(t) is False]
    confirmed = [t for t in ids if t not in flaky]
    keys = others + [test_key(t) for t in confirmed] + [flaky_key(t) for t in flaky]
    return Settled(sorted(keys), confirmed, flaky, False, len(ids))


def dedup(
    keys: Sequence[str], open_items: Sequence[tuple[str, str, str]]
) -> tuple[list[str], list[dict]]:
    """Split ``keys`` into those to file and those an open item already holds.

    ``open_items`` is ``(sweep_key, item id, status)`` for every OPEN item —
    the item machine's non-terminal states, so ``fixed`` and ``verified``
    count (D4 step 7). A held key whose item claims the defect is gone is
    marked ``regression``.
    """
    by_key: dict[str, tuple[str, str]] = {}
    for key, item, status in open_items:
        by_key.setdefault(key, (item, status))
    to_file: list[str] = []
    held: list[dict] = []
    for key in keys:
        claim = next((by_key[k] for k in claiming_keys(key) if k in by_key), None)
        if claim is None:
            to_file.append(key)
            continue
        item, status = claim
        held.append(
            {"key": key, "item": item, "status": status, "regression": status in _CLAIMED_FIXED}
        )
    return to_file, held


# -- age (read by sweep.fresh) -----------------------------------------------


def age_days(ran_on: str, today: date) -> int | None:
    """Whole days from a record's bare date to ``today``; ``None`` if unreadable."""
    try:
        return (today - date.fromisoformat(str(ran_on))).days
    except ValueError:
        return None


def overdue(age: int | None, *, cadence_days: int | None, grace_days: int) -> bool:
    """Whether a sweep this old is past its cadence plus grace (D6).

    No cadence is never overdue. No sweep at all, or one whose age cannot be
    read, is overdue: evidence that is not held is not fresh.
    """
    if cadence_days is None:
        return False
    if age is None:
        return True
    return age > cadence_days + grace_days


@dataclass(frozen=True)
class OwedLeg:
    """A target leg owed on the last sweep, and for how long (ADR-041 D4).

    A value object (``patterns.rst#domain.value-object``): the leg, the
    ``ran_on`` of the first record of its unbroken owed run, that run's age in
    whole days (``None`` for a date that cannot be read), and the ``ran_on``
    of the last record in which it passed, ``None`` for never.
    """

    target: str
    leg: str
    since: str
    days: int | None
    last_pass: str | None


def owed_legs(records: Sequence[SweepRecord], branch: str, today: date) -> list[OwedLeg]:
    """Every leg the latest record on ``branch`` holds ``owed``, with its run.

    Read back through the committed records by ``seq`` (D4): the run goes on
    while the leg stays owed, and any other outcome, a record with no
    ``builds`` or one without that leg ends it. Nothing is stored outside the
    records, so a leg's next ``pass`` ends its run by being the latest.
    """
    mine = sorted((r for r in records if r.branch == branch), key=lambda r: r.seq, reverse=True)
    if not mine:
        return []
    found: list[OwedLeg] = []
    for leg, target in _owed_in(mine[0]):
        outcomes = [(_outcome_of(record, target, leg), record.ran_on) for record in mine]
        run = 0
        while run < len(outcomes) and outcomes[run][0] == "owed":
            run += 1
        since = outcomes[run - 1][1]
        last_pass = next((ran_on for outcome, ran_on in outcomes[run:] if outcome == "pass"), None)
        found.append(OwedLeg(target, leg, since, age_days(since, today), last_pass))
    return found


def _owed_in(record: SweepRecord) -> list[tuple[str, str]]:
    return [
        (str(entry.get("leg")), str(entry.get("target")))
        for entry in record.builds or ()
        if isinstance(entry, Mapping) and entry.get("outcome") == "owed"
    ]


def _outcome_of(record: SweepRecord, target: str, leg: str) -> str | None:
    """A leg's outcome in one record; ``None`` where the record holds none."""
    for entry in record.builds or ():
        if isinstance(entry, Mapping) and entry.get("target") == target and entry.get("leg") == leg:
            return entry.get("outcome")
    return None
