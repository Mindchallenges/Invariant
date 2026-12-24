"""The sweep domain — the whole suite on a cadence, and what it files (ADR-010 D4, D9).

Not an FSM, like ``stats``: there is no lifecycle to advance. A sweep is one
command that runs the suite once, through the same run-and-read seam a
recorded pipeline run uses (``domains/pipeline``), re-runs each new red alone,
diffs against the last COMMITTED sweep (``core/sweep``), files each new finding
through the work-item domain, and commits its own record and the items it
filed. The arithmetic is ``core/sweep``'s; this module owns the effects.

Two guarantees shape every step. It runs only where the commit range it
records is true of a committed tree: the main checkout, on a branch, with no
tracked change (ruling 11). And it never writes outside the stores the
manifest declares (``paths.sweeps``, ``items.path``), never commits anything
it did not write, and never pushes.

Where the project declares several ecosystems, each one's suite is run in
declared order (DEC_ADR_045_I3), the primary's as above and every further one
through the same seam with its own command, adapter and result folder. What it
found is compared, settled and filed by itself. A further suite that could not
be started is recorded as such, with the reason, and never costs the sweep the
rest of its record.

Where the guidelines ruleset's plugins map names a plug-in, the sweep also
runs the removal matrix (ADR-033 D16, D19; DEC_ADR_033_I4): each run
``core/rules.removal_matrix`` names, alone, after the suite, recorded in the
record's ``removal`` and filed like a red.

Where the manifest declares ``targets``, the sweep then runs the target matrix
(ADR-041 D3, D4; DEC_ADR_041_I3): each target's build and then its integration
leg, alone, bounded by the target's timeout, recorded in the record's
``builds``. A red leg is filed as ``build:<target>`` or
``integration:<target>``; an owed one is recorded and files nothing.
"""

from __future__ import annotations

import hashlib
import subprocess
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from datetime import date
from pathlib import Path
from typing import Any

from ..adapters import get_adapter
from ..core import git, needs
from ..core import sweep as core
from ..core.errors import LockTimeout, ManifestError, StateError, UsageError
from ..core.heavyturn import NoTurn, Run, Turn
from ..core.manifest import project_relative
from ..core.privacy import PrivacyScanner
from ..core.rules import removal_matrix, sweep_below_floor
from ..core.store import JsonStore
from .pipeline import (
    SuiteNotMeasured,
    ecosystem_of,
    fresh_bundle,
    joined_selectors,
    last_line,
    measure_coverage,
    run_command,
    run_hazards,
)
from .workitem import WorkItemDomain

#: The store document whose lock keeps two sweeps from filing at once.
LOCK = "sweep.json"


@dataclass
class SweepReport:
    """What one sweep found, filed and committed — the command's whole answer."""

    record: core.SweepRecord
    record_path: str
    baseline: bool
    dry_run: bool
    current: list[str]
    filed: list[dict]
    still_broken: list[dict]
    recovered: list[str]
    unbaselined: list[str]
    flaky: list[str]
    over_cap: bool
    committed: bool = False
    commit: str | None = None
    commit_error: str = ""
    privacy: list[str] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)
    outside_project: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def filed_refs(self) -> list[dict]:
        return [{"key": f["key"], "item": f["item"]} for f in self.filed]

    @property
    def regressions(self) -> list[str]:
        return [
            f"{s['key']} ({s['item']}, {s['status']})"
            for s in self.still_broken
            if s.get("regression")
        ]

    def to_dict(self) -> dict:
        data = asdict(self)
        data["record"] = self.record.to_dict()
        data["regressions"] = self.regressions
        return data


class SweepDomain:
    def __init__(
        self,
        manifest,
        store: JsonStore,
        *,
        runner: Callable | None = None,
        adapter=None,
        adapter_for: Callable[[str], Any] | None = None,
        today: date | None = None,
        turn: Turn | None = None,
    ) -> None:
        self.manifest = manifest
        self.store = store
        #: What runs a command in a folder. One handed in beside a real turn
        #: takes that turn's holding as ``held``, as ``run_command`` does.
        self.runner = runner or run_command
        #: What each run of a sweep waits for by itself, so that other projects'
        #: runs come in between (ADR-046 D18). Handed in beside the runner.
        self.turn = turn or NoTurn()
        #: An ecosystem's adapter, by name: injected by the composition root
        #: beside the runner (``patterns.rst#enterprise.dependency-injection``,
        #: ADR-041 D11), so the domain looks up no concrete adapter for a
        #: target itself. A caller injecting none gets the registry's lookup.
        self.adapter_for = adapter_for or _registry_lookup(manifest)
        #: The primary ecosystem's adapter; :meth:`_adapter_of` answers for any.
        self.adapter = adapter or self.adapter_for(manifest.primary_ecosystem)
        self.today = today or core.utc_today()
        self.root = Path(manifest.root)
        self._adapters = {manifest.primary_ecosystem: self.adapter}

    @property
    def directory(self) -> str:
        """``paths.sweeps``, spelled project-relative."""
        return core.directory_of(self.manifest)

    # -- reads ---------------------------------------------------------

    def records(self, ref: str = "HEAD") -> tuple[list[core.SweepRecord], list[str]]:
        read = core.read_records(
            self.root, ref, self.directory, self.manifest.primary_ecosystem
        )
        if read is None:
            raise UsageError(f"git could not read {ref!r} here, so no sweep record can be read")
        return read

    def status(self, branch: str | None = None) -> dict:
        """The last sweep on ``branch`` (default: this one), its age, and the cadence."""
        branch = branch or git.current_branch(self.root)
        records, unreadable = self.records()
        last = core.latest(records, branch) if branch else None
        cadence, grace = core.cadence_of(self.manifest)
        age = core.age_days(last.ran_on, self.today) if last else None
        return {
            "branch": branch,
            "last": last.to_dict() if last else None,
            "age_days": age,
            "cadence_days": cadence,
            "grace_days": grace,
            "overdue": core.overdue(age, cadence_days=cadence, grace_days=grace),
            "unreadable": unreadable,
        }

    def show(self, which: str | None, branch: str | None = None) -> core.SweepRecord:
        """One record: the latest, or one named by seq, file name or head prefix.

        A seq or a file name names one record. A head is matched by prefix
        either way (``core.same_commit``), because records before BUG_090 hold
        full hashes and later ones short hashes; a prefix that matches records
        of more than one commit is refused with their seqs rather than
        answered with the first, and one commit swept twice answers its latest.
        """
        branch = branch or git.current_branch(self.root)
        records, _ = self.records()
        mine = [r for r in records if r.branch == branch]
        if not mine:
            raise UsageError(f"no sweep recorded on {branch or 'a detached HEAD'}")
        if not which:
            return core.latest(mine, branch)
        wanted = which.strip().removesuffix(".json")
        exact = [
            r
            for r in mine
            if (wanted.isdigit() and r.seq == int(wanted)) or r.name.removesuffix(".json") == wanted
        ]
        by_head = [r for r in mine if core.same_commit(r.head, wanted)]
        found = exact or by_head
        if not found:
            raise UsageError(f"no sweep record on {branch} matches {which!r}")
        heads = {core.short_hash(r.head).lower() for r in found}
        if len(heads) > 1:
            seqs = ", ".join(str(r.seq) for r in sorted(found, key=lambda r: r.seq))
            raise UsageError(
                f"{which!r} names more than one swept commit on {branch} "
                f"(sweeps {seqs}); name one by seq or file name"
            )
        return core.latest(found, branch)

    # -- the sweep -----------------------------------------------------

    def run(self, dry_run: bool = False) -> SweepReport:
        branch = self._preconditions()
        # A dry run takes the lock too: it files nothing, but it runs the suite
        # into the same per-run bundles a real sweep would be reading.
        try:
            with self.store.locked(LOCK, timeout=0):
                return self._sweep(branch, dry_run=dry_run)
        except LockTimeout:
            raise StateError(
                "another sweep is running against this repository; two at once "
                "would file the same findings twice. Nothing was run."
            ) from None

    def _preconditions(self) -> str:
        """Refuse before running unless the commit range will be true (ruling 11)."""
        if not git.is_repo(self.root):
            raise UsageError(
                f"{self.root} is not inside a git repository; a sweep records a "
                "commit range and commits its record, so it runs only in one"
            )
        if git.in_linked_worktree(self.root) is not False:
            raise UsageError(
                "a sweep runs only in the main checkout, never in a session "
                "worktree: there it would be a whole-suite run on a change by "
                f"another name. Run it from {git.main_checkout(self.root) or 'the main checkout'}."
            )
        branch = git.current_branch(self.root)
        if branch is None:
            raise UsageError(
                "HEAD is detached; a sweep records its findings against a branch, "
                "so check one out first"
            )
        changed = git.tracked_changes(self.root)
        if changed is None:
            raise UsageError("git could not say whether the tree is clean; nothing was run")
        if changed:
            raise UsageError(
                "the tree has tracked changes, and a sweep's commit range is only "
                "true of a committed tree. Commit or stash them first:\n"
                + "".join(f"  {path}\n" for path in changed)
                + "Untracked files do not count."
            )
        if self.manifest.get("items.backend", "markdown") == "none":
            raise UsageError(
                "items.backend is 'none', and a sweep files its findings as work "
                "items. Configure a backend first; nothing was run."
            )
        _, problem = sweep_below_floor(self.manifest, {})
        if problem:
            raise UsageError(f"{problem}. Nothing was run.")
        return branch

    def _sweep(self, branch: str, dry_run: bool) -> SweepReport:
        head = core.short_hash(git.resolve_commit(self.root, "HEAD") or "")
        records, unreadable = self.records()
        previous = core.latest(records, branch)
        notes = [f"unreadable sweep record skipped: {p}" for p in unreadable]

        primary, *further = self.manifest.declared_ecosystems
        key = "coverage" if "coverage.meets_floor" in self.manifest.scheduled_gates() else "test"
        swept = [self._run_suite(primary, key)]
        swept += [self._run_further(ecosystem, key, notes) for ecosystem in further]
        floor = float(self.manifest.get("methodology.gates.coverage_min", 0) or 0)
        matrix = self._run_matrix(notes)
        builds, why = self._run_targets(notes)

        # The matrices are compared with the primary's findings, since they run
        # once a sweep whatever the ecosystems, and every further suite with the
        # last sweep that ran it.
        first = swept[0]
        found = [core.diff(
            previous,
            passed=first.suite.passed,
            failing=first.suite.failing,
            below_now=first.below,
            below_before=self._below_before(
                None if previous is None else previous.suite(primary), first.suite
            ),
            removal_reds=core.removal_reds(matrix),
            leg_reds=core.leg_reds(builds),
            unjudged=core.leg_unjudged(builds),
            primary=primary,
        )]
        for each in swept[1:]:
            last_run = core.last_run_of(records, branch, each.ecosystem)
            before = None if last_run is None else last_run.suite(each.ecosystem)
            found.append(core.suite_diff(
                before,
                each.suite,
                below_now=each.below,
                below_before=self._below_before(before, each.suite),
                red_key=each.red_key,
            ))
        settled = [self._settle(each, diff, notes) for each, diff in zip(swept, found)]
        self._note_untold(swept, found, notes)

        open_items = [] if previous is None else self._open_items()
        to_file: list[list[str]] = []
        still: list[dict] = []
        for diff, done in zip(found, settled):
            keys, claimed = core.dedup(done.to_file, open_items)
            _, known = core.dedup(diff.still_broken, open_items)
            known_keys = {k["key"] for k in known}
            to_file.append(keys)
            still += claimed + known + [
                {"key": k, "item": None, "status": None, "regression": False}
                for k in diff.still_broken
                if k not in known_keys
            ]

        # Every hash below is written short, the previous one included: a
        # record committed before BUG_090 holds a full one, and copying it
        # forward would put forty hex digits back in the record and the items.
        last = core.short_hash(previous.head) if previous else None
        rng = f"{last or ''}..{head}"
        filed: list[dict] = []
        item_paths: list[str] = []
        for each, keys, done in zip(swept, to_file, settled):
            context = _Context(
                self.today.isoformat(),
                self.manifest.command_key(each.suite.command, each.ecosystem),
                each.suite, rng, floor, each.below, each.red_key, why, builds or [],
            )
            new, paths = self._file(keys, context, done, dry_run)
            filed += new
            item_paths += [path for path in paths if path not in item_paths]

        parts = {
            each.ecosystem: replace(
                each.suite,
                failing=_without(each.suite.failing, done.flaky),
                flaky=list(done.flaky),
            )
            for each, done in zip(swept, settled)
        }
        own = parts.pop(primary)
        record = core.SweepRecord(
            seq=(previous.seq + 1) if previous else 1,
            ran_on=self.today.isoformat(),
            branch=branch,
            head=head,
            previous=last,
            command=key,
            executed=own.executed,
            failed=own.failed,
            passed=bool(own.passed),
            failing=own.failing,
            flaky=own.flaky,
            files=own.files,
            floor=floor,
            hazards=own.hazards,
            filed=[{"key": f["key"], "item": f["item"]} for f in filed],
            still_broken=[{"key": s["key"], "item": s["item"], "status": s["status"]} for s in still],
            recovered=_all_of(found, "recovered"),
            removal=matrix,
            builds=builds,
            primary=primary,
            suites=parts or None,
        )
        record_path = f"{self.directory}/{record.name}"
        report = SweepReport(
            record=record,
            record_path=record_path,
            baseline=previous is None,
            dry_run=dry_run,
            current=_all_of(found, "current"),
            filed=filed,
            still_broken=still,
            recovered=_all_of(found, "recovered"),
            unbaselined=_all_of(found, "unbaselined"),
            flaky=_all_of(settled, "flaky"),
            over_cap=any(done.over_cap for done in settled),
            unreadable=list(unreadable),
            outside_project=sum(each.outside for each in swept),
            notes=notes,
        )
        if not dry_run:
            self._record_and_commit(report, item_paths)
        return report

    # -- the run -------------------------------------------------------

    def _bundle(self, kind: str) -> Path:
        """A per-run result bundle under the state root; the lock keeps it unshared."""
        return fresh_bundle(Path(self.store.root) / "sweeps" / f"{kind}.xcresult")

    @contextmanager
    def _in_turn(self, adapter) -> Iterator[Callable]:
        """The runner for one run of ``adapter``'s ecosystem, once the turn is
        this sweep's; no turn where such a run leaves the machine free."""
        turn = self.turn if adapter.uses_every_core else NoTurn()
        run = Run("the sweep", of=str(self.manifest.get("project.name") or ""),
                  project=str(self.root))
        with turn.taken(run) as held:
            yield held.running(self.runner)

    def _suite_bundle(self, kind: str, ecosystem: str) -> Path:
        """A suite's result folder: a further ecosystem's is its own."""
        further = ecosystem != self.manifest.primary_ecosystem
        return self._bundle(f"{kind}-{ecosystem}" if further else kind)

    def _run_suite(self, ecosystem: str, key: str) -> _Swept:
        """One run of an ecosystem's configured command, through the shared seam
        (D4 step 2), or a refusal where it ended with nothing to record."""
        adapter = self._adapter_of(ecosystem)
        bundle = self._suite_bundle(key, ecosystem)
        command = self.manifest.command_for(key, ecosystem, result_bundle=str(bundle))
        measured: dict[str, float] = {}
        if key == "coverage":
            with self._in_turn(adapter) as runner:
                run = measure_coverage(
                    self.manifest, adapter, command, bundle, self.root, runner=runner,
                    ecosystem=ecosystem,
                )
            outcome, stdout, stderr, measured = run.outcome, run.stdout, run.stderr, run.measured
        else:
            with self._in_turn(adapter) as runner:
                proc = runner(command, self.root)
            stdout, stderr = proc.stdout, proc.stderr
            outcome = adapter.command_reading(command).applied(adapter.annotate(
                adapter.read_run(stdout, stderr, proc.returncode, bundle=bundle),
                self.root,
            ))
            if outcome.total == 0:
                raise SuiteNotMeasured(
                    "the sweep's test run executed no tests, so it describes nothing.\n"
                    f"  exit: {proc.returncode}\n"
                    "  Usually a build or launch failure. Nothing was recorded and "
                    "nothing was filed.",
                    exit_code=proc.returncode,
                    outcome=outcome,
                )
        files, outside = self._relative(measured)
        suite = core.SuiteRun(
            command=key,
            executed=outcome.total,
            failed=outcome.failed,
            passed=outcome.passed,
            failing=adapter.failing_test_ids(stdout, stderr, bundle, root=self.root),
            files=files,
            hazards=[h.id for h in outcome.hazards],
        )
        return _Swept(
            ecosystem, suite, self._red_key(ecosystem), self._below(files), outside,
            exit_code=outcome.exit_code,
        )

    def _run_further(self, ecosystem: str, key: str, notes: list[str]) -> _Swept:
        """A further ecosystem's suite, whatever becomes of it (DEC_ADR_045_I3).

        One that could not be started is ``unrun`` with the reason; one that
        ended with nothing to record is red. Neither stops the sweep. What is
        kept says no more than that: a refusal's own words carry a resolved
        command, and so a path no committed record may hold.
        """
        adapter = self._adapter_of(ecosystem)
        if key == "coverage" and not adapter.coverage_applicable:
            key = "test"

        def became(suite: core.SuiteRun) -> _Swept:
            return _Swept(ecosystem, suite, self._red_key(ecosystem))

        def unrun(why: str) -> _Swept:
            notes.append(f"{ecosystem}'s suite was not run: {why}")
            return became(core.SuiteRun(command=key, outcome=core.UNRUN, why=why))

        named = self.manifest.command_key(key, ecosystem)
        if not self.manifest.command_template(key, ecosystem):
            return unrun(f"{named} is not set")
        try:
            swept = self._run_suite(ecosystem, key)
        except SuiteNotMeasured as exc:
            if exc.exit_code == _NOT_FOUND:
                return unrun(_NOT_INSTALLED)
            read = exc.outcome
            measured_nothing = read.total or read.passed
            return became(core.SuiteRun(
                command=key,
                why=f"it ended with exit {exc.exit_code} and "
                + ("its coverage could not be read" if measured_nothing else "ran no test"),
                executed=read.total,
                failed=read.failed,
                passed=False,
                hazards=[h.id for h in read.hazards],
            ))
        except (ManifestError, UsageError):
            return unrun(f"{named} could not be resolved here")
        except OSError:
            return unrun(f"{named} could not be started")
        return unrun(_NOT_INSTALLED) if swept.exit_code == _NOT_FOUND else swept

    def _red_key(self, ecosystem: str) -> str:
        """The key of a red whose tests have no names, the ecosystem's own."""
        if ecosystem == self.manifest.primary_ecosystem:
            return core.SUITE_RED
        return core.suite_red_key(ecosystem)

    def _below_before(
        self, before: core.SuiteRun | None, now: core.SuiteRun
    ) -> dict[str, float] | None:
        """The held files under the floor when this suite last ran, by today's
        policy; ``None`` where there is no figure to compare. A coverage run
        that measured nothing says nothing about a file either, so what was
        below is not read as recovered."""
        if before is None or not before.measured or (now.measured and not now.files):
            return None
        return self._below(before.files)

    def _settle(self, swept: _Swept, found: core.Diff, notes: list[str]) -> core.Settled:
        """A suite's new reds, each run again alone by its own adapter."""
        red_again = None
        if core.needs_reruns(found):
            red_again = {}
            for test_id in found.new_test_ids:
                answer = self._red_alone(swept.ecosystem, test_id)
                if answer is None:
                    notes.append(f"{test_id} could not be re-run alone; kept as red")
                else:
                    red_again[test_id] = answer
        return core.settle(found, red_again, swept.red_key)

    @staticmethod
    def _note_untold(swept: list[_Swept], found: list[core.Diff], notes: list[str]) -> None:
        """Say which findings are told and not filed, for want of a sweep to
        compare them with. A whole first sweep says so itself."""
        kinds = {key.partition(":")[0] for diff in found for key in diff.unbaselined}
        notes += dict.fromkeys(note for kind, note in _UNBASELINED.items() if kind in kinds)
        if found[0].baseline:
            return
        notes += [
            f"{each.ecosystem}'s suite was swept for the first time, so its "
            f"{len(diff.current)} finding(s) are told and not filed: {', '.join(diff.current)}"
            for each, diff in zip(swept[1:], found[1:])
            if diff.baseline and diff.current
        ]

    def _red_alone(self, ecosystem: str, test_id: str) -> bool | None:
        """Whether a new red is red again when run alone; ``None`` if it cannot be run.

        The selector is the adapter's to build from the ``test_one`` template
        (``selector_for``, ADR-041 D9): ``None`` there, or a template that
        cannot be filled, is a red that cannot be run alone. A re-run that
        executed nothing is not proof of green: the selector may simply have
        matched nothing, so it is read as red. Nor is one carrying a hazard,
        on its output or its command (ADR-041 D6).
        """
        selector = self._adapter_of(ecosystem).selector_for(
            test_id, self.manifest.command_template("test_one", ecosystem)
        )
        if selector is None:
            return None
        read = self._run_alone("rerun", ecosystem, selector)
        return None if read is None else not read.trustworthy

    def _run_alone(self, kind: str, ecosystem: str, selector: str):
        """One run of the ecosystem's ``test_one`` over ``selector``, read by its
        adapter from the output and the resolved command (ADR-041 D6); ``None``
        where the command cannot be formed."""
        adapter = self._adapter_of(ecosystem)
        bundle = self._suite_bundle(kind, ecosystem)
        try:
            command = self.manifest.command_for(
                "test_one", ecosystem, result_bundle=str(bundle),
                selector=joined_selectors(adapter, [selector]),
            )
        except (ManifestError, UsageError):
            return None
        with self._in_turn(adapter) as runner:
            proc = runner(command, self.root)
        return adapter.command_reading(command).applied(
            adapter.read_run(proc.stdout, proc.stderr, proc.returncode, bundle=bundle)
        )

    def _run_matrix(self, notes: list[str]) -> list[dict] | None:
        """The removal matrix, each filled run alone (DEC_ADR_033_I4).

        ``None`` where the plugins map names no plug-in, the ruleset does not
        load or ``commands.test_one`` cannot be formed, each said in a note.
        A run no selector fills is recorded ``unfilled`` and not run; one that
        executed nothing proves nothing and is recorded ``fail``.
        """
        runs, note = removal_matrix(self.manifest)
        if note:
            notes.append(note)
        if runs is None:
            return None
        entries: list[dict] = []
        for run in runs:
            outcome = "unfilled"
            if run.selector is not None:
                passed = self._removal_alone(run.selector)
                if passed is None:
                    notes.append(
                        "commands.test_one cannot be formed for a removal selector, so "
                        "the removal matrix was not run"
                    )
                    return None
                outcome = "pass" if passed else "fail"
            entries.append({
                "key": run.key, "mode": run.mode, "plugin": run.plugin,
                "profile": run.profile, "selector": run.selector, "outcome": outcome,
            })
        return entries

    def _removal_alone(self, selector: str) -> bool | None:
        """Whether one filled removal run passes, spawned as ``invariant
        pipeline test --selector`` spawns it, by the ecosystem that owns the
        selector, with no hazard on its output or its command and tests
        executed; ``None`` if it cannot be run."""
        try:
            ecosystem = ecosystem_of(self.manifest, [selector])
        except UsageError:
            return None
        read = self._run_alone("removal", ecosystem, selector)
        return None if read is None else read.trustworthy

    def _run_targets(self, notes: list[str]) -> tuple[list[dict] | None, dict[str, str]]:
        """The target matrix (ADR-041 D3, D4): each declared target's build, then
        its integration leg, each alone; ``None`` where no target is declared.

        Returns the record's entries and, by leg key, why each leg that did
        not pass read as it did, for the items it files. A red or owed build
        leaves its integration leg ``unfilled``, not run. No leg is re-run.
        What the adapter's reading of a leg's command notes joins ``notes``,
        since a leg's entry has none (ADR-041 D6).
        """
        targets = self.manifest.targets
        if not targets:
            return None, {}
        entries: list[dict] = []
        why: dict[str, str] = {}
        for target in targets:
            built = True
            for leg in target.legs:
                key = core.leg_key(leg, target.id)
                if not built:
                    outcome, failing = "unfilled", None
                    why[key] = "not run: the target's build was red or owed"
                else:
                    outcome, failing, why[key] = self._leg(target, leg, notes)
                if leg == "build":
                    built = outcome == "pass"
                entries.append({
                    "target": target.id, "leg": leg, "ecosystem": target.ecosystem,
                    "outcome": outcome, "failing": failing,
                })
        return entries, why

    def _leg(
        self, target, leg: str, notes: list[str]
    ) -> tuple[str, list[str] | None, str]:
        """One leg run alone through the shared seam, bounded by the target's
        timeout: its outcome, an integration leg's failing tests where it
        failed, and why it read as it did. Its resolved command is read by its
        adapter, which is not asked about a device the leg's template carries
        (ADR-041 D6); what that reading notes joins ``notes``."""
        adapter = self._adapter_of(target.ecosystem)
        bundle = self._bundle(f"{target.id}-{leg}")
        try:
            command = self.manifest.target_command(target.id, leg, result_bundle=str(bundle))
        except ManifestError as exc:
            return "fail", None, f"its command could not be formed: {exc}"
        try:
            with self._in_turn(adapter) as runner:
                proc = runner(command, self.root, timeout=target.timeout)
        except subprocess.TimeoutExpired:
            bound = "its bound" if target.timeout is None else f"{target.timeout:g} s"
            return "fail", None, f"stopped after {bound}, past the target's timeout"
        except OSError as exc:
            return "fail", None, f"it could not be started: {exc}"
        code, stdout, stderr = proc.returncode, proc.stdout or "", proc.stderr or ""
        command_read = adapter.command_reading(command, device_named=target.names_device(leg))
        notes += [f"target {target.id}'s {leg} leg: {note}" for note in command_read.notes]
        trusted, reading, failing = _LEG_READINGS[leg](
            adapter, code, stdout, stderr, bundle, self.root, command_read
        )
        outcome = core.leg_outcome(code, owed_exit=target.owed_exit, trusted=trusted)
        return (
            outcome,
            failing if outcome == "fail" else None,
            _leg_reason(outcome, code, reading, f"{stdout}\n{stderr}"),
        )

    def _adapter_of(self, ecosystem: str):
        """An ecosystem's adapter: the sweep's own for the primary, a further
        one's from the injected ``adapter_for``, asked once per sweep."""
        if ecosystem not in self._adapters:
            self._adapters[ecosystem] = self.adapter_for(ecosystem)
        return self._adapters[ecosystem]

    def _relative(self, measured: dict[str, float]) -> tuple[dict[str, float], int]:
        """Measured rows by project-relative path; rows outside the project dropped.

        The record is committed, so an absolute path in it would be a home path
        published in history (D9).
        """
        files: dict[str, float] = {}
        outside = 0
        for path, pct in measured.items():
            rel = project_relative(path, [self.root])
            if rel is None or rel == ".":
                outside += 1
                continue
            files[rel] = float(pct)
        return files, outside

    def _below(self, files: dict[str, float]) -> dict[str, float]:
        below, _ = sweep_below_floor(self.manifest, files)
        return below or {}

    # -- filing --------------------------------------------------------

    def _open_items(self) -> list[tuple[str, str, str]]:
        return [
            (str(item.fields["sweep_key"]), item.id, item.status)
            for item in WorkItemDomain(self.manifest).list(open_only=True)
            if item.fields.get("sweep_key")
        ]

    def _file(self, keys, context: _Context, settled: core.Settled, dry_run: bool):
        """File each key as a bug, and say which store paths the filing changed."""
        before = {} if dry_run else self._store_state()
        filed: list[dict] = []
        workitems = WorkItemDomain(self.manifest)
        for key in keys:
            title, body = _describe(key, context, settled)
            item = None
            if not dry_run:
                item = workitems.new(
                    "bug",
                    title,
                    fields={"sweep_key": key, "sweep_range": context.range},
                    body=body,
                ).id
            filed.append({"key": key, "item": item, "title": title})
        if dry_run or not keys:
            return filed, []
        after = self._store_state()
        return filed, sorted(path for path, held in after.items() if before.get(path) != held)

    def _store_state(self) -> dict[str, str]:
        """Each file of the items store that git reports, with a digest of what
        it holds. Its status alone would not do: a page of several items that
        nobody has committed yet is untracked before a bug is filed on it and
        untracked after (ADR-047 D7)."""
        store = project_relative(self.manifest.get("items.path") or "docs/backlog", [self.root])
        state = {}
        for line in git.status_paths(self.root, store or ".") or ():
            path = self.root / line[3:]
            held = path.read_bytes() if path.is_file() else b""
            state[line[3:]] = hashlib.sha256(held).hexdigest()
        return state

    # -- the record and its commit (D9) ------------------------------------

    def _record_and_commit(self, report: SweepReport, item_paths: list[str]) -> None:
        target = self.root / report.record_path
        target.parent.mkdir(parents=True, exist_ok=True)
        text = report.record.to_json()
        target.write_text(text, encoding="utf-8")

        message = (
            f"Sweep: {report.record.ran_on} {core.short_hash(report.record.head)} "
            f"({len(report.filed)} filed)"
        )
        if self.manifest.get("privacy.enabled", True):
            scanner = PrivacyScanner.from_manifest(self.manifest)
            findings = scanner.scan_text(text, path=Path(report.record_path))
            # A message lives at no path, so no path-scoped allow entry may
            # reach it; it is NAMED as one only in what is printed.
            findings += [
                replace(f, path=Path("commit message")) for f in scanner.scan_text(message)
            ]
            for rel in item_paths:
                # Named project-relative, like the record: a finding is printed,
                # and the absolute spelling would print a home path.
                findings += [
                    replace(f, path=Path(rel)) for f in scanner.scan_file(self.root / rel)
                ]
            report.privacy = [f.describe() for f in findings]
        if report.privacy:
            report.commit_error = (
                "the privacy scan found personal data, so nothing was committed; "
                "the record and the filed items are left in the working tree"
            )
            return

        ok, output = git.commit_only(self.root, [report.record_path, *item_paths], message)
        report.committed = ok
        if ok:
            report.commit = git.resolve_commit(self.root, "HEAD")
        else:
            report.commit_error = output or "git commit failed"


#: The shell's exit status for a program it could not find, which npm passes
#: on for a package that is not installed.
_NOT_FOUND = 127
_NOT_INSTALLED = "its tools are not installed on this machine"


@dataclass(frozen=True)
class _Swept:
    """One ecosystem's suite as this sweep ran it, before its reds are settled.

    A value object (``patterns.rst#domain.value-object``): what the record will
    hold of it, and what the comparison needs beside that.
    """

    ecosystem: str
    suite: core.SuiteRun
    #: The key of a red whose tests have no names (``core.suite_red_key``).
    red_key: str
    #: Its held files under the floor.
    below: dict = field(default_factory=dict)
    #: How many of its coverage rows lay outside the project.
    outside: int = 0
    exit_code: int | None = None


def _without(failing: list[str] | None, flaky: list[str]) -> list[str] | None:
    """The failing tests less those found flaky; ``None`` stays unknown."""
    return None if failing is None else [test for test in failing if test not in flaky]


def _all_of(parts: list, name: str) -> list[str]:
    """One list of every ecosystem's, in declared order."""
    return [key for part in parts for key in getattr(part, name)]


def _registry_lookup(manifest) -> Callable[[str], Any]:
    """The adapter registry's lookup, told the docs project's source
    directory: what a caller injecting no ``adapter_for`` gets."""
    return lambda ecosystem: get_adapter(ecosystem, docs_srcdir=needs.srcdir_of(manifest))


@dataclass(frozen=True)
class _Context:
    """What every filed item's body names about the run that found it."""

    ran_on: str
    #: The manifest key of the command that ran, its ecosystem's own.
    command: str
    suite: core.SuiteRun
    range: str
    floor: float
    below: dict
    #: The key its red stands under where the failing tests have no names.
    red_key: str = core.SUITE_RED
    #: Why each target leg that did not pass read as it did, by leg key.
    legs: dict = field(default_factory=dict)
    #: The target matrix's entries, which name a red integration leg's tests.
    builds: list = field(default_factory=list)


#: Why a kind of finding is reported and not filed, when the last sweep has
#: nothing to compare it with: by the key's prefix, in the order noted. Text,
#: not behaviour, so no pattern: a lookup table.
_UNBASELINED = {
    "removal": "the last sweep recorded no removal matrix, so this matrix's red runs "
    "are reported and not filed",
    "build": "the last sweep recorded no target matrix, so this matrix's red legs "
    "are reported and not filed",
    "floor": "the last sweep measured no coverage, so files under the floor "
    "now are reported and not filed as drops",
}
_UNBASELINED["integration"] = _UNBASELINED["build"]


def _read_build(
    adapter, code: int, stdout: str, stderr: str, bundle: Path, root: Path,
    command: Any,
):
    """A build leg's reading (ADR-041 D3): trusted without a hazard of its
    ecosystem, on its output or its ``command`` (D6), as the per-change build
    is read (D1); it names no tests."""
    hazards = run_hazards(adapter, stdout, stderr, command)
    return not hazards, _hazard_text(hazards), None


def _read_integration(
    adapter, code: int, stdout: str, stderr: str, bundle: Path, root: Path,
    command: Any,
):
    """An integration leg's reading (ADR-041 D3): its ecosystem's adapter reads
    the run and its ``command`` (D6), trusted only when it passed with no
    hazard and executed tests (``TestResult.trustworthy``), and names the
    failing tests of a red one, placed against the project ``root`` (D9)."""
    result = command.applied(adapter.read_run(stdout, stderr, code, bundle=bundle))
    reading = _hazard_text([h.id for h in result.hazards])
    if not reading and result.total == 0:
        reading = "it executed no tests"
    failing = (
        adapter.failing_test_ids(stdout, stderr, bundle, root=root) if code != 0 else None
    )
    return result.trustworthy, reading, failing


#: How each leg is read once it ran to an exit: ``(trusted, reading, failing)``.
#: One strategy per leg (``patterns.rst#gof.strategy``), chosen by the leg's
#: name, so a leg is read without a branch on which leg it is.
_LEG_READINGS = {"build": _read_build, "integration": _read_integration}


def _hazard_text(hazards: list[str]) -> str:
    return f"it carried the hazard(s) {', '.join(hazards)}" if hazards else ""


def _leg_reason(outcome: str, code: int, reading: str, printed: str) -> str:
    """Why a leg that ran to an exit read as it did."""
    if outcome == "pass":
        return "passed"
    if outcome == "owed":
        return f"exit {code}, the target's owed_exit: its runner could not start the leg"
    if code == 0:
        return reading or "exit 0, but not a pass the leg's reading trusts"
    last = last_line(printed)
    return f"exit {code}" + (f": {last}" if last else "")


def _describe(key: str, ctx: _Context, settled: core.Settled) -> tuple[str, str]:
    """A filed item's title and body: what was found, on which run, in which range.

    Each kind of key has its own describer, chosen by the key's prefix
    (:data:`_DESCRIBERS`), so a new kind of finding is a new entry there.
    """
    suite = ctx.suite
    run = (
        f"The {ctx.ran_on} sweep ran `{ctx.command}`: "
        f"{suite.executed if suite.executed is not None else '?'} executed, "
        f"{suite.failed if suite.failed is not None else '?'} failing."
    )
    tail = (
        f"\n\nCommit range since the last sweep: `{ctx.range}`. Filed by "
        "`invariant sweep run`; this key is not filed again while this item is open."
    )
    if suite.hazards:
        tail += "\n\nHazards on the run: " + ", ".join(suite.hazards) + "."
    kind, _, named = key.partition(":")
    describer = _DESCRIBERS.get(kind, _describe_suite)
    return describer(named, _Telling(ctx, settled, run, tail))


@dataclass(frozen=True)
class _Telling:
    """What every describer is told: the sweep's context, the settled reds, and
    the run and tail lines every body opens and closes with.

    The describer strategies' shared, immutable context, a value object
    (``patterns.rst#domain.value-object``)."""

    ctx: _Context
    settled: core.Settled
    run: str
    tail: str


def _describe_removal(which: str, t: _Telling) -> tuple[str, str]:
    return (
        f"Sweep: the removal run {which} fails",
        f"{t.run} The removal test's run `{which}` failed (or executed nothing) "
        "when run alone: the project does not build or pass its tests in that "
        "shape of the plugins map (ADR-033 D16)." + t.tail,
    )


def _describe_flaky(test_id: str, t: _Telling) -> tuple[str, str]:
    return (
        f"Sweep: {test_id} is flaky",
        f"{t.run} `{test_id}` failed in the whole-suite run and passed when "
        "re-run alone: red under load, green alone." + t.tail,
    )


def _describe_test(test_id: str, t: _Telling) -> tuple[str, str]:
    return (
        f"Sweep: {test_id} fails",
        f"{t.run} `{test_id}` failed in the whole-suite run and again when "
        "re-run alone." + t.tail,
    )


def _describe_floor(path: str, t: _Telling) -> tuple[str, str]:
    ctx, suite = t.ctx, t.ctx.suite
    pct = ctx.below.get(path, 0.0)
    failing = (
        f" The run that measured it had {suite.failed} failing test(s), and "
        "a test that aborts early lowers coverage it did not cause."
        if suite.failed
        else ""
    )
    return (
        f"Sweep: {path} is below the coverage floor ({pct:g}% < {ctx.floor:g}%)",
        f"{t.run} `{path}` measured {pct:g}% against the {ctx.floor:g}% floor, "
        "and was not below it at the last sweep." + failing + t.tail,
    )


def _describe_suite(named: str, t: _Telling) -> tuple[str, str]:
    # A further ecosystem's key ends in its name: ``suite:red:<ecosystem>``.
    whose = named.partition(":")[2]
    if t.settled.over_cap:
        new = t.settled.reds
        return (
            f"Sweep: {new} {f'{whose} ' if whose else ''}tests went red in one run",
            f"{t.run} {new} tests failed that were not red at the last sweep, more "
            f"than the {core.RERUN_CAP} the sweep re-runs one by one, so this one "
            "item stands for all of them: the run looks systemic (a broken build, "
            "a fixture, an environment leak) rather than many independent defects."
            + t.tail,
        )
    why = f" As recorded, {t.ctx.suite.why}." if t.ctx.suite.why else ""
    return (
        f"Sweep: the {f'{whose} ' if whose else ''}suite is red and its failing tests "
        + "cannot be named",
        f"{t.run}{why} The adapter could not name the failing tests, so the run is filed "
        f"once, as `{t.ctx.red_key}`." + t.tail,
    )


def _describe_leg_of(leg: str):
    """The describer of one leg's keys (ADR-041 D3)."""

    def describe(target: str, t: _Telling) -> tuple[str, str]:
        """A red target leg's title and body: why it read red, and its failing tests."""
        tests = next(
            (
                e.get("failing") for e in t.ctx.builds
                if e.get("leg") == leg and e.get("target") == target
            ),
            None,
        )
        failing = (
            " Failing tests: " + ", ".join(f"`{name}`" for name in tests) + "."
            if tests else ""
        )
        return (
            f"Sweep: target {target}'s {leg} leg fails",
            f"{t.run} The target matrix's {leg} leg of `{target}` was red when run alone "
            f"({t.ctx.legs.get(core.leg_key(leg, target)) or 'no reason recorded'}). The "
            "target is declared under `targets` in the manifest (ADR-041 D3)."
            + failing + t.tail,
        )

    return describe


#: A finding key's describer, by the key's prefix; anything else is ``suite:red``.
#: Each is a strategy (``patterns.rst#gof.strategy``) over one kind of finding,
#: so a new kind of finding is a new entry here, not a new branch.
_DESCRIBERS = {
    "removal": _describe_removal,
    "flaky": _describe_flaky,
    "test": _describe_test,
    "floor": _describe_floor,
    **{leg: _describe_leg_of(leg) for leg in core.LEGS},
}
