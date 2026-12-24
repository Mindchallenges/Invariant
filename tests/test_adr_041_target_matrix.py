"""ADR-041 increment 3: the targets block and the sweep's matrix (D3, D4, D2's cadence;
DEC_ADR_041_I3).

``targets`` is a top-level block of the manifest, refused at load where a typo would
load as a silent nothing. The sweep runs each declared target's build and then its
integration leg, alone, after the suite and the removal matrix, and records each leg in
the record's ``builds``: ``pass``, ``fail``, ``owed`` (the target's ``owed_exit``) or
``unfilled`` (an integration leg after a red or owed build). A red leg is filed as
``build:<target>`` or ``integration:<target>``, diffed and deduplicated like any key; an
owed leg files nothing, is named on every sweep and ages in ``sweep.fresh``.
``build.passes`` may be scheduled when a target's build holds it.

The deliverable is :class:`TestDeliverable`.
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest
from test_adr_032_user_rules import gate
from test_domains import git_project
from test_sweep_domain import COVER, Suite, commit_change, git, items, manifest, proj

from invariant.adapters.base import Adapter, Hazard
from invariant.adapters.python_ import PythonAdapter
from invariant.cli.main import _sweep_lines
from invariant.core import manifest as core_manifest
from invariant.core import sweep as core_sweep
from invariant.core.errors import ManifestError
from invariant.core.machines import FRESHNESS_GATE, load_pipeline_machine
from invariant.core.manifest import MANIFEST_RELPATH, SCHEDULABLE_GATES, Manifest
from invariant.core.rules import RuleContext
from invariant.core.store import JsonStore
from invariant.domains.sweep import SweepDomain

__all__ = ["proj"]  # the sweep domain's fixture, used below

TODAY = date(2026, 10, 26)


def loaded(tmp_path: Path, targets, *, ecosystems=("python",), **body) -> Manifest:
    root = tmp_path / "proj"
    root.mkdir(exist_ok=True)
    raw = {"version": 1, "project": {"name": "demo", "ecosystems": list(ecosystems)},
           "targets": targets, **body}
    return Manifest.from_raw(raw, root=root, path=root / MANIFEST_RELPATH, env={})


# -- the block (D3) ---------------------------------------------------------------------------


class TestTheBlock:
    def test_absent_declares_no_target(self, tmp_path):
        root = tmp_path / "p"
        root.mkdir()
        m = Manifest.from_raw({"version": 1}, root=root, path=root / MANIFEST_RELPATH, env={})
        assert m.targets == ()

    def test_an_empty_block_declares_no_target(self, tmp_path):
        assert loaded(tmp_path, {}).targets == ()

    def test_each_target_is_a_value_in_its_written_order(self, tmp_path):
        m = loaded(tmp_path, {
            "macos": {"build": "make mac", "integration": "make it-mac {dev}", "device": "{dev}"},
            "windows": {"integration": "tool/vm.sh it", "owed_exit": 75, "timeout": 5400,
                        "ecosystem": "python"},
        }, discover={"dev": "echo d1"})
        target = core_manifest.Target
        assert m.targets == (
            target("macos", "python", build="make mac", integration="make it-mac {dev}",
                   device="{dev}"),
            target("windows", "python", integration="tool/vm.sh it", owed_exit=75,
                   timeout=5400),
        )
        assert m.targets[0].legs == ("build", "integration")
        assert m.targets[1].legs == ("integration",)

    def test_the_ecosystem_defaults_to_the_primary(self, tmp_path):
        m = loaded(tmp_path, {"web": {"build": "npm run build"}}, ecosystems=("node", "python"))
        assert m.targets[0].ecosystem == "node"

    def test_a_further_declared_ecosystem_is_named(self, tmp_path):
        m = loaded(tmp_path, {"web": {"build": "b", "ecosystem": "node"}},
                   ecosystems=("python", "node"))
        assert m.targets[0].ecosystem == "node"

    def test_a_leg_is_filled_as_a_command_is(self, tmp_path):
        m = loaded(tmp_path, {"mac": {"build": "build {flavour} -o {result_bundle}",
                                      "integration": "it {dev}"}},
                   vars={"flavour": "debug"}, discover={"dev": "echo dev-7"})
        assert m.target_command("mac", "build", result_bundle="/b") == "build debug -o /b"
        assert m.target_command("mac", "integration") == "it dev-7"

    @pytest.mark.parametrize(("target", "leg"), [("nope", "build"), ("mac", "integration"),
                                                 ("mac", "deploy")])
    def test_a_leg_not_declared_cannot_be_filled(self, tmp_path, target, leg):
        m = loaded(tmp_path, {"mac": {"build": "b"}})
        with pytest.raises(ManifestError, match="target"):
            m.target_command(target, leg)


class TestRefusedAtLoad:
    @pytest.mark.parametrize(("targets", "named"), [
        ("mac", "targets must be a mapping"),
        ({"mac": "make"}, "targets.mac must be a mapping"),
        ({"mac": {"build": "b", "integraton": "i"}}, "targets.mac.integraton"),
        ({"Mac": {"build": "b"}}, "targets.Mac"),
        ({"1mac": {"build": "b"}}, "targets.1mac"),
        ({"mac os": {"build": "b"}}, "targets.mac os"),
        ({"mac": {"build": None, "integration": None}}, "neither"),
        ({"mac": {}}, "neither"),
        ({"mac": {"build": 42}}, "targets.mac.build"),
        ({"mac": {"build": "  "}}, "targets.mac.build"),
        ({"mac": {"build": "b", "ecosystem": "dart"}}, "dart"),
        ({"mac": {"build": "b", "ecosystem": 3}}, "targets.mac.ecosystem"),
        ({"mac": {"build": "b", "owed_exit": 0}}, "owed_exit"),
        ({"mac": {"build": "b", "owed_exit": 256}}, "owed_exit"),
        ({"mac": {"build": "b", "owed_exit": 126}}, "126"),
        ({"mac": {"build": "b", "owed_exit": 127}}, "127"),
        ({"mac": {"build": "b", "owed_exit": True}}, "owed_exit"),
        ({"mac": {"build": "b", "owed_exit": "75"}}, "owed_exit"),
        ({"mac": {"build": "b", "timeout": 0}}, "timeout"),
        ({"mac": {"build": "b", "timeout": -5}}, "timeout"),
        ({"mac": {"build": "b", "timeout": True}}, "timeout"),
        ({"mac": {"build": "b", "timeout": "60"}}, "timeout"),
        ({"mac": {"build": "b {nowhere}"}}, "nowhere"),
        ({"mac": {"build": "b", "device": 7}}, "targets.mac.device"),
    ])
    def test_a_typo_never_loads_as_a_silent_nothing(self, tmp_path, targets, named):
        with pytest.raises(ManifestError, match=_escaped(named)):
            loaded(tmp_path, targets)

    @pytest.mark.parametrize("value", [1, 75, 255])
    def test_an_owed_exit_from_1_to_255_loads(self, tmp_path, value):
        assert loaded(tmp_path, {"m": {"build": "b", "owed_exit": value}}).targets[0].owed_exit \
            == value

    @pytest.mark.parametrize("value", [None, 1, 0.5, 5400])
    def test_a_positive_timeout_or_none_loads(self, tmp_path, value):
        assert loaded(tmp_path, {"m": {"build": "b", "timeout": value}}).targets[0].timeout \
            == value

    def test_ids_may_carry_digits_dashes_and_underscores(self, tmp_path):
        m = loaded(tmp_path, {"ios-sim_2": {"build": "b"}})
        assert m.targets[0].id == "ios-sim_2"


def _escaped(text: str) -> str:
    return re.escape(text)


# -- the schedule (D2's cadence) ------------------------------------------------------------


def scheduled(tmp_path, targets, *, gates=("coverage.meets_floor", "build.passes"), **body):
    schedule = {"cadence_days": 7, "gates": list(gates)}
    return loaded(tmp_path, targets, methodology={"gates": {"schedule": schedule}}, **body)


class TestTheSchedule:
    def test_build_passes_is_schedulable(self):
        assert "build.passes" in SCHEDULABLE_GATES

    def test_it_loads_where_a_target_builds(self, tmp_path):
        assert scheduled(tmp_path, {"mac": {"build": "b"}}).scheduled_gates() == {
            "coverage.meets_floor", "build.passes"}

    def test_it_is_refused_with_no_target(self, tmp_path):
        with pytest.raises(ManifestError, match="no declared target carries a build"):
            scheduled(tmp_path, None)

    def test_it_is_refused_where_no_target_builds(self, tmp_path):
        with pytest.raises(ManifestError, match="no declared target carries a build"):
            scheduled(tmp_path, {"mac": {"integration": "i"}})

    def test_an_armed_ecosystem_needs_a_target_of_its_own(self, tmp_path):
        with pytest.raises(ManifestError, match="node"):
            scheduled(tmp_path, {"mac": {"build": "b"}}, ecosystems=("python", "node"),
                      commands={"build": "make", "node": {"build": "npm run build"}})

    def test_each_armed_ecosystem_held_loads(self, tmp_path):
        m = scheduled(tmp_path, {"mac": {"build": "b"}, "web": {"build": "w",
                                                               "ecosystem": "node"}},
                      ecosystems=("python", "node"),
                      commands={"build": "make", "node": {"build": "npm run build"}})
        assert "build.passes" in m.scheduled_gates()

    def test_sweep_fresh_rides_beside_it(self, tmp_path):
        m = scheduled(tmp_path, {"mac": {"build": "b"}})
        machine = load_pipeline_machine(m, "tdd")
        (landing,) = machine.states_with_role("landing")
        entry = machine.state(landing).entry_gates
        assert "build.passes" in entry and FRESHNESS_GATE in entry


# -- the record's arithmetic (D3, D4) -------------------------------------------------------


class TestLegOutcome:
    @pytest.mark.parametrize(("exit_code", "owed_exit", "trusted", "outcome"), [
        (0, None, True, "pass"),
        (0, 75, True, "pass"),
        (0, None, False, "fail"),
        (2, None, False, "fail"),
        (75, None, False, "fail"),
        (75, 75, False, "owed"),
        (127, 75, False, "fail"),
        (None, 75, False, "fail"),
    ])
    def test_only_the_declared_exit_is_owed(self, exit_code, owed_exit, trusted, outcome):
        assert core_sweep.leg_outcome(exit_code, owed_exit=owed_exit, trusted=trusted) == outcome


def entry(target, leg, outcome, failing=None, ecosystem="python"):
    return {"target": target, "leg": leg, "ecosystem": ecosystem, "outcome": outcome,
            "failing": failing}


def a_record(**over) -> core_sweep.SweepRecord:
    values = {"seq": 1, "ran_on": "2026-10-01", "branch": "master", "head": "a" * 12,
              "previous": None, "command": "test", "executed": 3, "failed": 0,
              "passed": True, "failing": []}
    values.update(over)
    return core_sweep.SweepRecord(**values)


class TestTheRecord:
    def test_an_old_record_reads_builds_as_null(self):
        raw = a_record().to_dict()
        del raw["builds"]
        assert core_sweep.SweepRecord.from_dict(raw).builds is None

    def test_builds_round_trips(self):
        legs = [entry("mac", "build", "pass"),
                entry("mac", "integration", "fail", ["t.py::test_x"])]
        record = a_record(builds=legs)
        assert core_sweep.SweepRecord.from_dict(json.loads(record.to_json())).builds == legs

    @pytest.mark.parametrize("bad", [
        "everything", [{"target": "mac"}], [entry("mac", "deploy", "pass")],
        [entry("mac", "build", "maybe")], [entry("mac", "build", "fail", "t")],
        [entry(3, "build", "pass")],
    ])
    def test_a_malformed_matrix_is_refused(self, bad):
        raw = {**a_record().to_dict(), "builds": bad}
        with pytest.raises(core_sweep.SweepRecordError, match="builds"):
            core_sweep.SweepRecord.from_dict(raw)

    def test_reds_and_unjudged_legs_are_named_by_key(self):
        legs = [entry("mac", "build", "fail"), entry("mac", "integration", "unfilled"),
                entry("win", "build", "owed"), entry("ios", "integration", "fail"),
                entry("web", "build", "pass")]
        assert core_sweep.leg_reds(legs) == {"build:mac", "integration:ios"}
        assert core_sweep.leg_unjudged(legs) == {"integration:mac", "build:win"}
        assert core_sweep.leg_reds(None) == set()


class TestTheDiff:
    def found(self, previous, reds=(), unjudged=()):
        return core_sweep.diff(previous, passed=True, failing=[], below_now={},
                               below_before=None, leg_reds=set(reds), unjudged=set(unjudged))

    def test_against_no_matrix_reds_are_reported_never_new(self):
        found = self.found(a_record(), {"build:mac"})
        assert found.new == [] and found.unbaselined == ["build:mac"]

    def test_against_a_matrix_a_red_is_new(self):
        found = self.found(a_record(builds=[entry("mac", "build", "pass")]), {"build:mac"})
        assert found.new == ["build:mac"]

    def test_a_red_again_is_still_broken(self):
        found = self.found(a_record(builds=[entry("mac", "build", "fail")]), {"build:mac"})
        assert found.still_broken == ["build:mac"] and found.new == []

    def test_a_leg_owed_now_is_not_recovered(self):
        previous = a_record(builds=[entry("mac", "build", "fail"),
                                    entry("win", "build", "fail")])
        found = self.found(previous, (), {"build:mac"})
        assert found.recovered == ["build:win"]


def swept(seq, ran_on, legs, branch="master"):
    return a_record(seq=seq, ran_on=ran_on, branch=branch, builds=legs)


class TestOwedLegs:
    def test_an_owed_run_names_since_when_and_the_last_pass(self):
        records = [
            swept(1, "2026-10-01", [entry("win", "build", "pass")]),
            swept(2, "2026-10-08", [entry("win", "build", "owed")]),
            swept(3, "2026-10-15", [entry("win", "build", "owed")]),
        ]
        (owed,) = core_sweep.owed_legs(records, "master", date(2026, 10, 26))
        assert owed == core_sweep.OwedLeg("win", "build", "2026-10-08", 18, "2026-10-01")

    def test_a_pass_ends_the_run(self):
        records = [swept(1, "2026-10-01", [entry("win", "build", "owed")]),
                   swept(2, "2026-10-08", [entry("win", "build", "pass")])]
        assert core_sweep.owed_legs(records, "master", date(2026, 10, 26)) == []

    def test_never_passed_is_said(self):
        records = [swept(1, "2026-10-01", [entry("win", "integration", "owed")])]
        (owed,) = core_sweep.owed_legs(records, "master", date(2026, 10, 26))
        assert owed.last_pass is None and owed.since == "2026-10-01"

    @pytest.mark.parametrize("between", [None, [], [entry("win", "build", "fail")],
                                         [entry("win", "build", "unfilled")]])
    def test_anything_but_owed_ends_the_walk_back(self, between):
        records = [swept(1, "2026-10-01", [entry("win", "build", "owed")]),
                   swept(2, "2026-10-08", between),
                   swept(3, "2026-10-15", [entry("win", "build", "owed")])]
        (owed,) = core_sweep.owed_legs(records, "master", date(2026, 10, 26))
        assert owed.since == "2026-10-15"

    def test_another_branch_is_not_read(self):
        records = [swept(1, "2026-10-01", [entry("win", "build", "owed")], branch="other")]
        assert core_sweep.owed_legs(records, "master", date(2026, 10, 26)) == []

    def test_no_record_owes_nothing(self):
        assert core_sweep.owed_legs([], "master", date(2026, 10, 26)) == []

    def test_an_unreadable_date_has_no_age(self):
        records = [swept(1, "someday", [entry("win", "build", "owed")])]
        (owed,) = core_sweep.owed_legs(records, "master", date(2026, 10, 26))
        assert owed.days is None


# -- the sweep's matrix (D3, D4) ------------------------------------------------------------


class Matrix(Suite):
    """The suite, plus each target leg's answer by command.

    An answer is ``(exit code, stdout)``, or an exception the runner raises:
    :class:`subprocess.TimeoutExpired` for a run past its bound, :class:`OSError`
    for one that could not start.
    """

    def __init__(self, legs, **suite):
        super().__init__(**suite)
        self.legs = dict(legs)
        self.timeouts: dict[str, float | None] = {}

    def __call__(self, command, root, timeout=None):
        if command in self.legs:
            self.calls.append(command)
            self.timeouts[command] = timeout
            answer = self.legs[command]
            if isinstance(answer, BaseException):
                raise answer
            code, out = answer
            return subprocess.CompletedProcess(command, code, out, "")
        return super().__call__(command, root)


class Flagging(Adapter):
    """An adapter whose one hazard is the word ``flagged`` in a run's output."""

    id = "node"

    def hazards(self):
        return [Hazard("stub.flagged", "flagged", "a stub hazard", detect="flagged")]


# What a leg prints, assembled so a failing test's source shown in the red phase's
# own output is never read as a run's summary or a hazard.
_RAN = " in 0.1s"
GREEN = (0, "3 passed" + _RAN)
BUILT = (0, "built")
HAZARDED = (0, "ERROR " + "collecting tests/t.py")
EMPTY = (0, "no tests " + "ran" + _RAN)
RED_IT = (1, "FAILED it/test_app.py::test_launch - boom\n" + "1 failed, 2 passed" + _RAN)


#: A further ecosystem with a target and no suite of its own to sweep.
NO_SUITE = {"coverage": None, "test": None}


def sweep(root, runner, targets=None, *, today=TODAY, dry_run=False, **extra):
    m = manifest(root, **({"targets": targets} if targets is not None else {}), **extra)
    return SweepDomain(m, JsonStore(m.state_root), runner=runner, today=today).run(
        dry_run=dry_run)


MAC = {"mac": {"build": "build-mac", "integration": "it-mac"}}


def outcomes(report) -> dict[str, str]:
    return {f"{e['leg']}:{e['target']}": e["outcome"] for e in report.record.builds}


class TestTheMatrix:
    def test_no_targets_records_no_matrix(self, proj):
        report = sweep(proj, Matrix({}))
        assert report.record.builds is None

    def test_each_leg_runs_alone_after_the_suite(self, proj):
        runner = Matrix({"build-mac": BUILT, "it-mac": GREEN})
        report = sweep(proj, runner, MAC)
        assert runner.calls == [COVER, "build-mac", "it-mac"]
        assert report.record.builds == [
            {"target": "mac", "leg": "build", "ecosystem": "python", "outcome": "pass",
             "failing": None},
            {"target": "mac", "leg": "integration", "ecosystem": "python",
             "outcome": "pass", "failing": None},
        ]

    def test_a_red_build_skips_its_integration_unfilled(self, proj):
        runner = Matrix({"build-mac": (2, "error: no such module"), "it-mac": GREEN})
        report = sweep(proj, runner, MAC)
        assert outcomes(report) == {"build:mac": "fail", "integration:mac": "unfilled"}
        assert "it-mac" not in runner.calls

    def test_an_owed_build_skips_its_integration_and_files_nothing(self, proj):
        targets = {"win": {"build": "build-win", "integration": "it-win", "owed_exit": 75}}
        runner = Matrix({"build-win": (75, "the VM image expired")})
        sweep(proj, runner, targets)
        report = sweep(proj, runner, targets)
        assert outcomes(report) == {"build:win": "owed", "integration:win": "unfilled"}
        assert report.filed == [] and report.still_broken == []
        assert "owed  build:win" in "\n".join(_sweep_lines(report))

    def test_an_exit_matching_no_owed_exit_is_red(self, proj):
        report = sweep(proj, Matrix({"build-mac": (75, ""), "it-mac": GREEN}), MAC)
        assert outcomes(report)["build:mac"] == "fail"

    def test_a_timeout_is_red_and_the_bound_is_passed(self, proj):
        targets = {"mac": {"build": "build-mac", "timeout": 90, "owed_exit": 75}}
        runner = Matrix({"build-mac": subprocess.TimeoutExpired("build-mac", 90)})
        report = sweep(proj, runner, targets)
        assert outcomes(report) == {"build:mac": "fail"}
        assert runner.timeouts["build-mac"] == 90

    def test_a_command_that_cannot_start_is_red(self, proj):
        report = sweep(proj, Matrix({"build-mac": OSError("no shell"), "it-mac": GREEN}), MAC)
        assert outcomes(report) == {"build:mac": "fail", "integration:mac": "unfilled"}

    def test_a_command_that_cannot_be_formed_is_red(self, proj):
        targets = {"mac": {"build": "build-mac {dev}"}}
        report = sweep(proj, Matrix({}), targets, discover={"dev": "exit 3"})
        assert outcomes(report) == {"build:mac": "fail"}

    def test_a_hazard_on_a_build_is_red(self, proj):
        runner = Matrix({"build-mac": HAZARDED, "it-mac": GREEN})
        assert outcomes(sweep(proj, runner, MAC))["build:mac"] == "fail"

    def test_a_null_build_runs_the_integration_directly(self, proj):
        runner = Matrix({"it-mac": GREEN})
        report = sweep(proj, runner, {"mac": {"integration": "it-mac"}})
        assert outcomes(report) == {"integration:mac": "pass"}

    def test_a_green_integration_that_executed_nothing_is_red(self, proj):
        runner = Matrix({"build-mac": BUILT, "it-mac": EMPTY})
        assert outcomes(sweep(proj, runner, MAC))["integration:mac"] == "fail"

    def test_an_integration_counted_at_zero_says_so(self, proj, monkeypatch):
        from invariant.adapters.base import TestResult

        read = PythonAdapter.read_run

        def counted_at_zero(self, out, err, code, bundle=None):
            if out == "counted nothing":
                return TestResult(passed=code == 0, exit_code=code, total=0)
            return read(self, out, err, code, bundle=bundle)

        monkeypatch.setattr(PythonAdapter, "read_run", counted_at_zero)
        targets = {"mac": {"integration": "it-mac"}}
        sweep(proj, Matrix({"it-mac": GREEN}), targets)
        zero = Matrix({"it-mac": (0, "counted nothing")})
        sweep(proj, zero, targets)
        report = sweep(proj, zero, targets)
        assert outcomes(report) == {"integration:mac": "fail"}
        assert report.still_broken[0]["key"] == "integration:mac"
        (item,) = items(proj).values()
        assert "executed no tests" in item.body

    def test_a_red_integration_records_its_failing_tests(self, proj):
        report = sweep(proj, Matrix({"build-mac": BUILT, "it-mac": RED_IT}), MAC)
        legs = {e["leg"]: e for e in report.record.builds}
        assert legs["integration"]["outcome"] == "fail"
        assert legs["integration"]["failing"] == ["it/test_app.py::test_launch"]
        assert legs["build"]["failing"] is None

    def test_an_owed_integration_is_owed(self, proj):
        targets = {"mac": {"build": "build-mac", "integration": "it-mac", "owed_exit": 75}}
        report = sweep(proj, Matrix({"build-mac": BUILT, "it-mac": (75, "")}), targets)
        assert outcomes(report) == {"build:mac": "pass", "integration:mac": "owed"}

    def test_a_further_ecosystems_target_names_it(self, proj):
        targets = {"web": {"build": "build-web", "ecosystem": "node"}}
        report = sweep(proj, Matrix({"build-web": BUILT}), targets,
                       project__ecosystems=["python", "node"], commands__node=NO_SUITE)
        assert report.record.builds[0]["ecosystem"] == "node"
        assert outcomes(report) == {"build:web": "pass"}

    def test_a_further_ecosystems_adapter_is_the_injected_one(self, proj):
        asked = []

        def adapter_for(ecosystem):
            asked.append(ecosystem)
            return Flagging()

        targets = {"web": {"build": "build-web", "ecosystem": "node"},
                   "docs": {"build": "build-docs", "ecosystem": "node"}}
        m = manifest(proj, targets=targets, project__ecosystems=["python", "node"],
                     commands__node=NO_SUITE)
        runner = Matrix({"build-web": (0, "flagged"), "build-docs": BUILT})
        report = SweepDomain(m, JsonStore(m.state_root), runner=runner, today=TODAY,
                             adapter=PythonAdapter(), adapter_for=adapter_for).run()
        assert outcomes(report) == {"build:web": "fail", "build:docs": "pass"}
        assert asked == ["node"]

    def test_with_no_adapter_the_primary_comes_from_the_injected_callable(self, proj):
        asked = []

        def adapter_for(ecosystem):
            asked.append(ecosystem)
            return PythonAdapter()

        m = manifest(proj)
        domain = SweepDomain(m, JsonStore(m.state_root), adapter_for=adapter_for)
        assert asked == ["python"] and domain.adapter_for is adapter_for

    def test_the_composition_root_injects_the_lookup(self, proj, monkeypatch):
        from invariant import adapters
        from invariant.cli.main import Context

        asked = []
        monkeypatch.setattr(adapters, "get_adapter",
                            lambda eco, **kw: asked.append((eco, sorted(kw))) or Flagging())
        (proj / ".claude").mkdir(exist_ok=True)
        (proj / MANIFEST_RELPATH).write_text(
            "version: 1\nproject: {name: demo, ecosystems: [python, node]}\n", encoding="utf-8")
        sweeps = Context(cwd=proj).sweeps
        assert isinstance(sweeps.adapter_for("node"), Flagging)
        assert ("node", ["docs_srcdir"]) in asked

    def test_no_leg_is_rerun(self, proj):
        runner = Matrix({"build-mac": (2, "red"), "it-mac": GREEN})
        sweep(proj, runner, MAC)
        sweep(proj, runner, MAC)
        assert runner.calls.count("build-mac") == 2

    def test_the_record_holds_no_resolved_command(self, proj):
        report = sweep(proj, Matrix({"build-mac": BUILT, "it-mac": GREEN}), MAC)
        assert "build-mac" not in report.record.to_json()


class TestFiling:
    def test_the_first_sweep_files_nothing(self, proj):
        report = sweep(proj, Matrix({"build-mac": (2, "red")}), MAC)
        assert report.baseline and report.filed == []

    def test_a_red_leg_is_filed_per_target_and_leg(self, proj):
        sweep(proj, Matrix({"build-mac": BUILT, "it-mac": GREEN}), MAC)
        targets = {**MAC, "ios": {"build": "build-ios"}}
        report = sweep(proj, Matrix({"build-mac": BUILT, "it-mac": RED_IT,
                                     "build-ios": (65, "signing refused")}), targets)
        filed = {f["key"]: f["item"] for f in report.filed}
        assert set(filed) == {"integration:mac", "build:ios"}
        bodies = {i.fields["sweep_key"]: i for i in items(proj).values()}
        assert "it/test_app.py::test_launch" in bodies["integration:mac"].body
        assert "exit 65" in bodies["build:ios"].body
        assert "target mac" in bodies["integration:mac"].title

    def test_a_red_already_filed_is_still_broken_not_filed_again(self, proj):
        sweep(proj, Matrix({"build-mac": BUILT, "it-mac": GREEN}), MAC)
        red = Matrix({"build-mac": (2, "red")})
        first = sweep(proj, red, MAC)
        commit_change(proj)
        again = sweep(proj, red, MAC)
        assert [f["key"] for f in first.filed] == ["build:mac"]
        assert again.filed == []
        assert [s["key"] for s in again.still_broken] == ["build:mac"]
        assert again.still_broken[0]["item"] == first.filed[0]["item"]

    def test_a_last_sweep_with_no_matrix_reports_and_files_nothing(self, proj):
        sweep(proj, Matrix({}))
        report = sweep(proj, Matrix({"build-mac": (2, "red")}), MAC)
        assert report.filed == []
        assert report.unbaselined == ["build:mac"]
        assert any("no target matrix" in note for note in report.notes)
        assert "red, no previous matrix  build:mac" in "\n".join(_sweep_lines(report))

    def test_red_builds_and_integrations_unbaselined_are_noted_once(self, proj):
        sweep(proj, Matrix({}))
        targets = {"mac": {"build": "build-mac"}, "ios": {"integration": "it-ios"}}
        report = sweep(proj, Matrix({"build-mac": (2, "red"), "it-ios": RED_IT}), targets)
        assert report.unbaselined == ["build:mac", "integration:ios"]
        assert sum("no target matrix" in note for note in report.notes) == 1

    def test_a_timeout_is_named_in_the_item(self, proj):
        targets = {"mac": {"build": "build-mac", "timeout": 90}}
        sweep(proj, Matrix({"build-mac": BUILT}), targets)
        sweep(proj, Matrix({"build-mac": subprocess.TimeoutExpired("x", 90)}), targets)
        (item,) = items(proj).values()
        assert "90" in item.body

    def test_the_output_counts_the_legs(self, proj):
        report = sweep(proj, Matrix({"build-mac": BUILT, "it-mac": GREEN}), MAC)
        counted = ", ".join(["target matrix: 2 leg(s)", "2 " + "passed", "0 red", "0 owed",
                             "0 unfilled"])
        assert counted in "\n".join(_sweep_lines(report))


# -- freshness (D3, D4) --------------------------------------------------------------------


def a_project(tmp_path, *, targets=MAC, cadence=7, extra=None) -> Path:
    root = tmp_path / "fresh"
    body = {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
            "methodology": {"gates": {"schedule": {
                "cadence_days": cadence, "gates": ["coverage.meets_floor"]}}}}
    if targets is not None:
        body["targets"] = targets
    body.update(extra or {})
    git_project(root, body)
    return root


def commit_record(root: Path, seq: int, ran_on: str, legs, branch="master") -> None:
    record = a_record(seq=seq, ran_on=ran_on, branch=branch, head=f"{seq:012x}",
                      builds=legs)
    path = root / "docs" / "sweeps" / record.name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.to_json(), encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", f"sweep {seq}")


def fresh(root: Path, today=date(2026, 10, 26)):
    ctx = RuleContext(manifest=Manifest.locate(root), cwd=root,
                      session={"id": "s", "base": "master", "files": []},
                      extra={"today": today})
    return gate(ctx, "sweep.fresh").verdict


class TestFreshness:
    def test_a_last_sweep_with_no_builds_warns_where_targets_are_declared(self, tmp_path):
        root = a_project(tmp_path)
        commit_record(root, 1, "2026-10-25", None)
        verdict = fresh(root)
        assert not verdict.ok and "no target matrix" in verdict.message

    def test_without_targets_no_builds_is_fresh(self, tmp_path):
        root = a_project(tmp_path, targets=None)
        commit_record(root, 1, "2026-10-25", None)
        assert fresh(root).ok

    def test_a_matrix_owed_within_the_cadence_is_fresh(self, tmp_path):
        root = a_project(tmp_path)
        commit_record(root, 1, "2026-10-20", [entry("mac", "build", "owed")])
        commit_record(root, 2, "2026-10-25", [entry("mac", "build", "owed")])
        assert fresh(root).ok, fresh(root).message

    def test_owed_past_the_cadence_warns_naming_the_leg(self, tmp_path):
        root = a_project(tmp_path)
        commit_record(root, 1, "2026-10-01", [entry("mac", "build", "pass")])
        commit_record(root, 2, "2026-10-08", [entry("mac", "build", "owed")])
        commit_record(root, 3, "2026-10-25", [entry("mac", "build", "owed")])
        verdict = fresh(root)
        assert not verdict.ok
        assert "mac" in verdict.message and "build" in verdict.message
        assert "2026-10-01" in verdict.message

    def test_never_passed_is_named(self, tmp_path):
        root = a_project(tmp_path)
        commit_record(root, 1, "2026-10-08", [entry("mac", "integration", "owed")])
        commit_record(root, 2, "2026-10-25", [entry("mac", "integration", "owed")])
        verdict = fresh(root)
        assert not verdict.ok and "never passed" in verdict.message

    def test_a_pass_ends_the_owed_run(self, tmp_path):
        root = a_project(tmp_path)
        commit_record(root, 1, "2026-10-01", [entry("mac", "build", "owed")])
        commit_record(root, 2, "2026-10-25", [entry("mac", "build", "pass")])
        assert fresh(root).ok

    def test_no_cadence_is_na(self, tmp_path):
        root = tmp_path / "plain"
        git_project(root, {"version": 1, "project": {"name": "d", "ecosystems": ["python"]},
                           "targets": MAC})
        assert fresh(root).skipped


# -- build.passes on the cadence (D2) --------------------------------------------------------


def a_built_project(tmp_path, *, held=()) -> Path:
    schedule = {"cadence_days": 7, "gates": ["coverage.meets_floor", "build.passes"],
                "held_paths": list(held)}
    root = tmp_path / "built"
    (root / "src").mkdir(parents=True)
    (root / "src" / "app.py").write_text("x = 1\n", encoding="utf-8")
    git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
                       "commands": {"build": "make"}, "targets": {"mac": {"build": "make"}},
                       "methodology": {"gates": {"schedule": schedule}}})
    git(root, "checkout", "-q", "-b", "work")
    return root


def touch(root: Path, rel: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("y = 2\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", f"touch {rel}")


def build_gate(root: Path):
    pipe = {"methodology": "tdd", "state": "reviewing", "evidence": {"build_runs": []}}
    ctx = RuleContext(manifest=Manifest.locate(root), cwd=root,
                      session={"id": "s", "base": "master", "files": []}, pipeline=pipe)
    return gate(ctx, "build.passes").verdict


class TestTheScheduledGate:
    def test_a_change_owes_no_build_naming_the_cadence(self, tmp_path):
        root = a_built_project(tmp_path)
        touch(root, "src/app.py")
        verdict = build_gate(root)
        assert verdict.skipped
        assert "on the sweep cadence" in verdict.message
        assert "no sweep recorded" in verdict.message

    def test_the_last_sweep_is_named(self, tmp_path):
        root = a_built_project(tmp_path)
        git(root, "checkout", "-q", "master")
        commit_record(root, 4, "2026-10-20", [entry("mac", "build", "pass")])
        git(root, "checkout", "-q", "work")
        git(root, "merge", "-q", "master")
        touch(root, "src/app.py")
        assert "last swept 2026-10-20 (sweep 4)" in build_gate(root).message

    def test_a_held_path_still_owes_the_build(self, tmp_path):
        root = a_built_project(tmp_path, held=["src/**"])
        touch(root, "src/app.py")
        verdict = build_gate(root)
        assert not verdict.ok and "missing" in verdict.message

    def test_an_unreadable_base_is_said(self, tmp_path):
        root = a_built_project(tmp_path)
        touch(root, "src/app.py")
        pipe = {"methodology": "tdd", "state": "reviewing", "evidence": {"build_runs": []}}
        ctx = RuleContext(manifest=Manifest.locate(root), cwd=root,
                          session={"id": "s", "base": "gone", "files": ["src/app.py"]},
                          pipeline=pipe)
        verdict = gate(ctx, "build.passes").verdict
        assert verdict.skipped and "no sweep can be read" in verdict.message

    def test_a_change_outside_the_code_is_na_as_before(self, tmp_path):
        root = a_built_project(tmp_path)
        touch(root, "docs/architecture/overview.md")
        assert "outside the project's code" in build_gate(root).message


# -- the deliverable ----------------------------------------------------------------------------


class TestDeliverable:
    """ADR-041 increment 3's tests row, each named."""

    def test_each_outcome(self, proj):
        targets = {
            "ok": {"build": "b-ok", "integration": "i-ok"},
            "red": {"build": "b-red", "integration": "i-red"},
            "owed": {"build": "b-owed", "integration": "i-owed", "owed_exit": 75},
            "slow": {"build": "b-slow", "timeout": 1},
            "gone": {"build": "b-gone"},
        }
        runner = Matrix({
            "b-ok": BUILT, "i-ok": GREEN, "b-red": (1, "red"), "b-owed": (75, ""),
            "b-slow": subprocess.TimeoutExpired("b-slow", 1), "b-gone": OSError("no process"),
        })
        assert outcomes(sweep(proj, runner, targets)) == {
            "build:ok": "pass", "integration:ok": "pass",
            "build:red": "fail", "integration:red": "unfilled",
            "build:owed": "owed", "integration:owed": "unfilled",
            "build:slow": "fail", "build:gone": "fail",
        }

    def test_a_last_sweep_with_no_matrix_files_nothing(self, proj):
        sweep(proj, Matrix({}))
        assert sweep(proj, Matrix({"build-mac": (1, "red")}), MAC).filed == []

    def test_owed_past_the_cadence_warns_and_a_pass_ends_it(self, tmp_path):
        root = a_project(tmp_path)
        commit_record(root, 1, "2026-10-01", [entry("mac", "build", "owed")])
        commit_record(root, 2, "2026-10-24", [entry("mac", "build", "owed")])
        assert not fresh(root).ok
        commit_record(root, 3, "2026-10-25", [entry("mac", "build", "pass")])
        assert fresh(root).ok

    def test_an_old_record_reads_builds_as_null(self):
        raw = a_record().to_dict()
        del raw["builds"]
        assert core_sweep.SweepRecord.from_dict(raw).builds is None

    def test_a_schedule_with_no_target_build_is_refused(self, tmp_path):
        with pytest.raises(ManifestError, match="build.passes"):
            scheduled(tmp_path, {"mac": {"integration": "i"}})


def test_this_repository_declares_no_target():
    repo = Path(__file__).resolve().parent.parent
    m = Manifest.locate(repo)
    assert m.targets == ()
    assert "build.passes" not in m.scheduled_gates()

