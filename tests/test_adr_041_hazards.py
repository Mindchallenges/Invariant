"""ADR-041 increment 6: the hazards (D6, D7; DEC_ADR_041_I6).

Two of the four hazards are facts about the command a run ran, and two are
facts about the lines a change adds.

- **D6.** ``Hazard.command`` reads the resolved command beside ``detect``,
  and ``Adapter.command_hazards`` reads what a regex cannot. Every recorded
  run asks ``Adapter.command_reading`` of its resolved command, so a hazard
  there marks the run as an output hazard does, and its notes ("cannot tell
  whether a device is named") are written on the run. A target's ``device``
  is one placeholder that a leg template must carry, or the manifest is
  refused at load.
- **D7.** The ``pattern`` kind's ``markers`` engine counts each changed
  file's markers per kind and name against the merge base (ruling 10), sets
  aside excluded, non-source and generated files (ruling 11), and is cleared
  only by removing the marker or by a user-ruled exception (ruling 12).

The deliverable is :class:`TestDeliverable`: each counting case of ruling 10,
each set-aside of ruling 11, an excepted fingerprint clearing one finding and
not another, an agent's ``na`` refused, an unreadable side unanswerable, a
script command noted "cannot tell", and an undeclared device placeholder
refused. The adapters' own readings are in ``tests/test_adapters.py`` and
``tests/test_adapters_dart.py``.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
import yaml
from test_domains import git_project

from invariant.adapters import get_adapter
from invariant.adapters.base import Adapter, CommandReading, Hazard, Marker, TestResult
from invariant.core import findings as core_findings
from invariant.core import verdicts
from invariant.core.errors import ManifestError
from invariant.core.findings import History, evaluate, fingerprint
from invariant.core.guidelines import (
    MARKER_KINDS,
    MARKERS,
    RulesetError,
    baseline_rule_problems,
    baselined,
    parse,
    parse_baseline,
)
from invariant.core.lints import lint_answer, lint_record
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.routes import Returns
from invariant.core.rules import _offered_engines, all_rules
from invariant.domains import docs as docs_domain
from invariant.domains.pipeline import PipelineDomain
from invariant.domains.session import SessionDomain

DART = get_adapter("dart")
FLUTTER = get_adapter("flutter")
REGISTERED = frozenset(spec.id for spec in all_rules())
CANNOT_TELL = "cannot tell whether a device is named"

RULESET = """\
version: 3
sections:
  - id: dart
    title: Dart and Flutter
rules:
  - id: dart.suppression_added
    section: dart
    title: A change adds no analyzer suppression
    statement: A change adds no ignore comment and silences no lint.
    severity: blocker
    owner: user
    phases: [review, landing]
    applies_to: ["*.dart", "analysis_options.yaml", "**/analysis_options.yaml"]
    check: {kind: pattern, engine: markers, markers: [suppression]}
EXCEPTIONS
  - id: dart.coverage_ignore_added
    section: dart
    title: A change adds no coverage ignore
    statement: A change adds no coverage ignore comment.
    severity: blocker
    owner: user
    phases: [review, landing]
    applies_to: ["*.dart"]
    check: {kind: pattern, engine: markers, markers: [coverage_ignore]}
"""


def ruleset(exceptions: str = ""):
    return parse(
        RULESET.replace("EXCEPTIONS\n", exceptions),
        registered=REGISTERED, engines=_offered_engines([DART]),
    )


def dart_markers(rel, text):
    return DART.markers(Path(rel), text)


class Change:
    """A change: each file's text now and at the merge base (``None``: absent)."""

    def __init__(self, now: dict[str, str], base: dict[str, str | None] | None = None):
        self.now = now
        self.base = base or {}

    def history(self, *, existed=None, before=None) -> History:
        return History(
            existed=existed or (lambda rel: self.base.get(rel) is not None),
            before=before or (lambda rel: (self.base.get(rel) or "").encode("utf-8")),
            lines=dict,
            executable=lambda rel, text: None,
        )

    def evaluate(self, rules=None, *, set_aside=None, history=None, markers=dart_markers,
                 gone=()):
        rules = ruleset().rules if rules is None else rules
        return evaluate(
            rules, sorted(self.now),
            read=lambda rel: self.now[rel].encode("utf-8") if rel in self.now else None,
            mask=lambda rel, text, keep: None,
            references=lambda rel: [],
            gone=gone,
            history=history or self.history(),
            markers=markers,
            set_aside=set_aside,
        )


def counted(evaluation, rule="dart.suppression_added"):
    return [(f.path, f.line) for f in evaluation.findings if f.rule == rule and f.counts]


A = "lib/a.dart"
B = "lib/b.dart"


class TestDeliverable:
    # -- ruling 10: what counts as added --------------------------------------------

    def test_an_added_ignore_is_one_finding_on_its_line(self):
        found = Change({A: "f();\n// ignore: unused_element\ng();\n"}, {A: "f();\ng();\n"})
        assert counted(found.evaluate()) == [(A, 2)]

    def test_a_move_within_a_file_adds_nothing(self):
        base = "// ignore: a\nf();\ng();\n"
        now = "f();\ng();\n// ignore: a\n"
        assert counted(Change({A: now}, {A: base}).evaluate()) == []

    def test_ignore_a_changed_to_ignore_b_adds_b(self):
        found = Change({A: "// ignore: b\nf();\n"}, {A: "// ignore: a\nf();\n"}).evaluate()
        (finding,) = [f for f in found.findings if f.counts]
        assert finding.line == 1
        assert finding.fingerprint == fingerprint(
            "dart.suppression_added", "suppression", "b", "// ignore: b"
        )

    def test_a_reworded_line_keeping_its_marker_adds_nothing(self):
        base = "f(); // ignore: a\ng();\n"
        now = "h(); // ignore: a\ng();\n"
        assert counted(Change({A: now}, {A: base}).evaluate()) == []

    def test_a_line_moved_to_another_file_is_added_there(self):
        change = Change(
            {A: "f();\n", B: "// ignore: a\ng();\n"},
            {A: "// ignore: a\nf();\n", B: "g();\n"},
        )
        assert counted(change.evaluate()) == [(B, 1)]

    def test_a_deleted_file_owes_nothing(self):
        change = Change({}, {A: "// ignore: a\n"})
        assert counted(change.evaluate(gone=[A])) == []

    def test_a_new_file_is_compared_with_nothing(self):
        change = Change({A: "// ignore: a, b\n// coverage:ignore-line\n"})
        evaluation = change.evaluate()
        assert counted(evaluation) == [(A, 1), (A, 1)]
        assert counted(evaluation, "dart.coverage_ignore_added") == [(A, 2)]

    def test_each_occurrence_more_is_one_finding(self):
        base = "// ignore: a\nf();\n"
        now = "// ignore: a\nf();\n// ignore: a\ng(); // ignore: a\n"
        assert counted(Change({A: now}, {A: base}).evaluate()) == [(A, 3), (A, 4)]

    def test_marker_text_in_a_string_never_counts(self):
        now = "final s = '// ignore: a';\n"
        assert counted(Change({A: now}, {A: "final s = '';\n"}).evaluate()) == []

    def test_an_options_file_silencing_a_lint_counts(self):
        options = "analysis_options.yaml"
        base = "linter:\n  rules:\n    avoid_print: true\n"
        now = (
            "analyzer:\n  exclude:\n    - lib/gen/**\n  errors:\n    dead_code: ignore\n"
            "linter:\n  rules:\n    avoid_print: false\n"
        )
        found = Change({options: now}, {options: base}).evaluate()
        assert counted(found) == [(options, 3), (options, 5), (options, 8)]

    # -- ruling 11: what is set aside ------------------------------------------------

    def test_a_generated_file_is_set_aside_and_named(self):
        now = "\n// GENERATED CODE - DO NOT MODIFY BY HAND\n// ignore_for_file: type=lint\n"

        def aside(rel, text):
            return "generated" if DART.is_generated(Path(rel), text) else None

        evaluation = Change({A: now}).evaluate(set_aside=aside)
        assert counted(evaluation) == []
        assert evaluation.set_aside == ((A, "generated"),)

    @pytest.mark.parametrize("key", ["coverage_exclude", "non_source"])
    def test_an_excluded_or_non_source_file_is_set_aside(self, tmp_path, key):
        from invariant.core.rules import RuleContext, _marker_set_aside

        manifest = Manifest.from_raw(
            {"version": 1, "project": {"name": "d", "ecosystems": ["dart"]},
             "methodology": {"gates": {key: ["lib/gen/**"]}}},
            root=tmp_path, path=tmp_path / MANIFEST_RELPATH, env={},
        )
        ctx = RuleContext(manifest=manifest, cwd=tmp_path, session=None, pipeline=None)
        aside = _marker_set_aside(ctx, [DART])
        assert aside("lib/gen/a.dart", "// ignore: a\n") == f"{key} 'lib/gen/**'"
        assert aside(A, "// ignore: a\n") is None
        generated = "// GENERATED CODE - DO NOT MODIFY BY HAND\n"
        assert "generated" in aside(A, generated)

    # -- ruling 12: what clears it ---------------------------------------------------

    def test_an_excepted_fingerprint_clears_one_finding_and_not_another(self):
        change = Change({A: "// ignore: a\nf();\n// ignore: b\n"}, {A: "f();\n"})
        first = fingerprint("dart.suppression_added", "suppression", "a", "// ignore: a")
        excepted = ruleset(
            "    exceptions:\n"
            f"      - {{path: {A}, fingerprint: {first}, reason: ruled,\n"
            "         ruled: {by: user, date: 2026-12-15, reason: ruled}}\n"
        )
        rules = [r for r in excepted.rules if r.id == "dart.suppression_added"]
        evaluation = change.evaluate(rules)
        by_line = {f.line: f.status for f in evaluation.findings}
        assert by_line == {1: "excepted", 3: "new"}

    def test_an_agents_na_is_refused(self):
        rule = ruleset().by_id("dart.suppression_added")
        problems = verdicts.applies_problems(
            verdicts.Submitted(rule=rule.id, status="na", na_condition="none"), rule, None,
        )
        assert [p.predicate for p in problems] == ["P1"]
        assert "the engine answers it" in problems[0].message
        assert rule.owner == "user"

    # -- an unreadable side ------------------------------------------------------------

    @pytest.mark.parametrize("side", ["now", "base", "existed", "history"])
    def test_an_unreadable_side_is_unanswerable_never_a_pass(self, side):
        change = Change({A: "// ignore: a\n"}, {A: "f();\n"})
        history = None
        markers = dart_markers
        if side == "now":
            def markers(rel, text):
                return None if text.startswith("// ignore") else dart_markers(rel, text)
        elif side == "base":
            history = change.history(before=lambda rel: None)
        elif side == "existed":
            history = change.history(existed=lambda rel: None)
        else:
            history = None
        if side == "history":
            evaluation = evaluate(
                ruleset().rules, [A], read=lambda rel: b"// ignore: a\n",
                mask=lambda *a: None, references=lambda rel: [], markers=dart_markers,
            )
        else:
            evaluation = change.evaluate(history=history, markers=markers)
        mine = [f for f in evaluation.findings if f.rule == "dart.suppression_added"]
        assert [f.status for f in mine] == ["unanswerable"]
        assert mine[0].blocks

    # -- D6: the command -----------------------------------------------------------------

    def test_a_script_command_is_noted_cannot_tell(self, tmp_path):
        pipelines, session, root = flutter_project(tmp_path, "sh run-tests.sh")
        record = pipelines.run_tests(session.id, cwd=root)
        assert record["passed"] and record["hazards"] == []
        assert CANNOT_TELL in record["note"]

    def test_an_undeclared_device_placeholder_is_refused(self, tmp_path):
        with pytest.raises(ManifestError, match="device"):
            targets_manifest(tmp_path, {"macos": {
                "build": "flutter build macos",
                "integration": "flutter test integration_test",
                "device": "{macos_device}",
            }})


# -- fixtures ------------------------------------------------------------------------------------

PASSING = 'echo "00:01 +3: All tests passed!"\n'


def flutter_project(tmp_path: Path, test: str):
    root = tmp_path / "proj"
    manifest = git_project(root, {
        "version": 1,
        "project": {"name": "demo", "ecosystems": ["flutter"]},
        "commands": {"test": test},
    })
    (root / "run-tests.sh").write_text(PASSING, encoding="utf-8")
    session = SessionDomain(manifest).start("x")
    pipelines = PipelineDomain(manifest)
    pipelines.start(session.id, task="t")
    return pipelines, session, root


def targets_manifest(tmp_path: Path, targets: dict, **body) -> Manifest:
    root = tmp_path / "proj"
    root.mkdir(exist_ok=True)
    raw = {"version": 1, "project": {"name": "demo", "ecosystems": ["flutter"]},
           "discover": {"macos_device": "echo m1"}, "targets": targets, **body}
    return Manifest.from_raw(raw, root=root, path=root / MANIFEST_RELPATH, env={})


# -- D6: every recorded run reads its command ---------------------------------------------------


class TestEveryRecordedRun:
    def test_a_test_run_carrying_update_goldens_records_the_hazard(
        self, tmp_path, monkeypatch
    ):
        from invariant.domains import pipeline as domain

        pipelines, session, root = flutter_project(tmp_path, "flutter test --update-goldens")
        monkeypatch.setattr(domain, "run_command", lambda command, root, **kw: (
            subprocess.CompletedProcess(command, 0, "00:01 +3: All tests passed!\n", "")
        ))
        record = pipelines.run_tests(session.id, cwd=root)
        assert record["passed"] and record["hazards"] == ["flutter_test.update_goldens"]
        assert record["note"] == ""

    def test_a_build_records_the_command_hazard_and_its_note(self, tmp_path):
        root = tmp_path / "proj"
        manifest = git_project(root, {
            "version": 1, "project": {"name": "demo", "ecosystems": ["flutter"]},
            "commands": {"build": "true"},
        })
        session = SessionDomain(manifest).start("x")
        pipelines = PipelineDomain(manifest)
        pipelines.start(session.id, task="t")
        (record,) = pipelines.run_builds(session.id, cwd=root)
        assert record["passed"] and record["hazards"] == []
        assert record["note"] == CANNOT_TELL

    def test_a_lint_run_records_hazards(self, tmp_path):
        root = tmp_path / "proj"
        manifest = git_project(root, {
            "version": 1, "project": {"name": "demo", "ecosystems": ["flutter"]},
            "commands": {"lint": "true"},
        })
        session = SessionDomain(manifest).start("x")
        pipelines = PipelineDomain(manifest)
        pipelines.start(session.id, task="t")
        (record,) = pipelines.run_lints(session.id, cwd=root)
        assert record["hazards"] == [] and record["note"] == CANNOT_TELL


class TestTheLintRecord:
    SIGNATURE = ("c0ffee", "d1gest")

    def signed(self):
        commit, digest = self.SIGNATURE
        return {"root": "/x", "commit": commit, "before": digest,
                "commit_after": commit, "after": digest}

    def test_the_record_carries_hazards(self):
        record = lint_record("dart", "flutter analyze", exit_code=0, findings=[], note="",
                             tree=self.signed(), hazards=["x.y"])
        assert record["hazards"] == ["x.y"]

    def test_a_run_carrying_a_hazard_fails(self):
        run = lint_record("dart", "flutter analyze", exit_code=0, findings=[], note="",
                          tree=self.signed(), hazards=["x.y"])
        answer = lint_answer([run], "dart", self.SIGNATURE, ())
        assert answer.outcome == "fail" and "x.y" in answer.note

    def test_an_older_record_without_hazards_reads_as_none(self):
        run = lint_record("dart", "flutter analyze", exit_code=0, findings=[], note="",
                          tree=self.signed())
        run.pop("hazards", None)
        assert lint_answer([run], "dart", self.SIGNATURE, ()).outcome == "pass"


# -- D6: a declared device ----------------------------------------------------------------------


class TestADeclaredDevice:
    def test_a_device_one_leg_carries_loads(self, tmp_path):
        manifest = targets_manifest(tmp_path, {"macos": {
            "build": "flutter build macos",
            "integration": "flutter test integration_test -d {macos_device}",
            "device": "{macos_device}",
        }})
        (target,) = manifest.targets
        assert target.names_device("integration") and not target.names_device("build")

    def test_a_leg_with_a_lone_brace_is_refused_not_crashed(self, tmp_path):
        with pytest.raises(ManifestError, match=r"targets\.m\.build cannot be filled"):
            targets_manifest(tmp_path, {"m": {"build": "echo {"}})

    def test_a_target_without_a_device_names_none(self, tmp_path):
        (target,) = targets_manifest(tmp_path, {"m": {"build": "make"}}).targets
        assert not target.names_device("build")

    @pytest.mark.parametrize("device", ["macos_device", "{macos_device} x", "{a}{b}",
                                        "{result_bundle}", "{nowhere}", "{open", 7])
    def test_a_device_that_is_not_one_filled_placeholder_is_refused(self, tmp_path, device):
        with pytest.raises(ManifestError, match=r"targets\.m\.device"):
            targets_manifest(tmp_path, {"m": {"integration": "run {macos_device}",
                                              "device": device}})


# -- D6: the sweep's legs ---------------------------------------------------------------------


class Reads(Adapter):
    """An adapter whose reading of a command is recorded, and a hazard on
    ``rewrite``; every run it reads passed one test."""

    id = "reads"

    def __init__(self):
        super().__init__()
        self.asked: list[tuple[str, bool]] = []

    def read_run(self, stdout, stderr, code, bundle=None):
        return TestResult(passed=code == 0, exit_code=code, total=1)

    def command_hazards(self, command, *, device_named=False):
        self.asked.append((command, device_named))
        if "rewrite" in command:
            return CommandReading(hazards=(Hazard("reads.rewrite", "s", "d"),))
        return CommandReading(notes=("a note",))


class TestTheSweepsLegs:
    def domain(self, tmp_path, targets):
        from invariant.core.store import JsonStore
        from invariant.domains.sweep import SweepDomain

        root = tmp_path / "proj"
        manifest = git_project(root, {
            "version": 1, "project": {"name": "demo", "ecosystems": ["python"]},
            "discover": {"dev": "echo d1"}, "targets": targets,
        })

        def runner(command, root, timeout=None):
            return subprocess.CompletedProcess(command, 0, "", "")

        adapter = Reads()
        domain = SweepDomain(manifest, JsonStore(manifest.state_root), runner=runner,
                             adapter=adapter)
        return domain, adapter

    def test_a_leg_carrying_its_device_is_not_asked_whether_one_is_named(self, tmp_path):
        domain, adapter = self.domain(tmp_path, {"mac": {
            "build": "make mac", "integration": "run it {dev}", "device": "{dev}"}})
        notes: list[str] = []
        entries, _why = domain._run_targets(notes)
        assert [e["outcome"] for e in entries] == ["pass", "pass"]
        assert adapter.asked == [("make mac", False), ("run it d1", True)]
        assert "target mac's build leg: a note" in notes

    def test_a_command_hazard_fails_a_leg(self, tmp_path):
        domain, _adapter = self.domain(tmp_path, {"mac": {"build": "rewrite"}})
        entries, why = domain._run_targets([])
        assert entries[0]["outcome"] == "fail"
        assert "reads.rewrite" in why["build:mac"]


# -- D7: the engine in the schema -----------------------------------------------------------------


class TestTheSchema:
    def test_the_vocabulary(self):
        assert MARKERS == "markers"
        assert MARKER_KINDS == ("suppression", "coverage_ignore", "update_goldens")

    def test_a_markers_rule_loads_where_an_adapter_offers_markers(self):
        rule = ruleset().by_id("dart.suppression_added")
        assert rule.check.engine == MARKERS and rule.check.markers == ("suppression",)
        assert "markers" in _offered_engines([DART]) and "markers" in _offered_engines([FLUTTER])

    def test_one_no_adapter_offers_is_refused(self):
        with pytest.raises(RulesetError, match="markers"):
            parse(RULESET.replace("EXCEPTIONS\n", ""), registered=REGISTERED,
                  engines=_offered_engines([get_adapter("python")]))

    @pytest.mark.parametrize("check, wanted", [
        ("{kind: pattern, engine: markers}", "missing markers"),
        ("{kind: pattern, engine: markers, markers: []}", "markers"),
        ("{kind: pattern, engine: markers, markers: [supression]}", "supression"),
        ("{kind: pattern, engine: markers, markers: [suppression], in: code}", "in"),
        ("{kind: pattern, engine: markers, markers: [suppression], match: x}", "match"),
        ("{kind: pattern, engine: regex, in: code, match: x, markers: [suppression]}",
         "markers"),
    ])
    def test_a_malformed_check_is_refused(self, check, wanted):
        text = RULESET.replace("EXCEPTIONS\n", "").replace(
            "{kind: pattern, engine: markers, markers: [coverage_ignore]}", check
        )
        with pytest.raises(RulesetError, match=wanted):
            parse(text, registered=REGISTERED, engines=_offered_engines([DART]))

    def test_it_is_never_baselined(self):
        rule = ruleset().by_id("dart.suppression_added")
        assert not baselined(rule)
        entries = parse_baseline("dart.suppression_added  lib/a.dart  0123456789ab  1\n")
        (problem,) = baseline_rule_problems(entries, ruleset())
        assert "describes the change" in problem

    def test_its_summary_names_the_markers(self):
        from invariant.core.guidelines import _check_summary

        summary = _check_summary(ruleset().by_id("dart.suppression_added").check, str)
        assert "markers" in summary and "suppression" in summary

    def test_the_edit_advisory_does_not_advise_it(self):
        from invariant.core.rules import _advised_at_edit

        assert _advised_at_edit(ruleset().by_id("dart.suppression_added")) is False


class TestTheEngineAlone:
    def test_the_first_adapter_with_an_answer_reads_the_markers(self):
        from invariant.core.rules import _markers

        python = get_adapter("python")
        assert _markers([python], Path(A), "// ignore: a\n") is None
        assert _markers([python, DART], Path(A), "// ignore: a\n") == [
            Marker("suppression", "a", 1)]

    def test_without_a_markers_callable_each_file_is_unanswerable(self):
        evaluation = evaluate(
            ruleset().rules, [A], read=lambda rel: b"// ignore: a\n",
            mask=lambda *a: None, references=lambda rel: [],
            history=Change({A: ""}).history(),
        )
        assert {f.status for f in evaluation.findings} == {"unanswerable"}

    def test_a_file_that_is_not_text_is_named_and_not_read(self):
        evaluation = evaluate(
            ruleset().rules, [A], read=lambda rel: b"\xff\xfe",
            mask=lambda *a: None, references=lambda rel: [], markers=dart_markers,
            history=Change({A: ""}).history(),
        )
        assert evaluation.findings == () and evaluation.not_text == (A,)

    def test_an_unreadable_file_is_unanswerable(self):
        evaluation = evaluate(
            ruleset().rules, [A], read=lambda rel: None,
            mask=lambda *a: None, references=lambda rel: [], markers=dart_markers,
            history=Change({A: ""}).history(),
        )
        assert {f.status for f in evaluation.findings} == {"unanswerable"}

    def test_a_base_that_is_not_text_is_unanswerable(self):
        change = Change({A: "// ignore: a\n"}, {A: "x"})
        history = change.history(before=lambda rel: b"\xff\xfe")
        (finding,) = [f for f in change.evaluate(history=history).findings
                      if f.rule == "dart.suppression_added"]
        assert finding.status == "unanswerable" and "base" in finding.note

    def test_a_base_whose_markers_cannot_be_read_is_unanswerable(self):
        change = Change({A: "// ignore: a\n"}, {A: "base"})

        def markers(rel, text):
            return None if text == "base" else dart_markers(rel, text)

        (finding,) = [f for f in change.evaluate(markers=markers).findings
                      if f.rule == "dart.suppression_added"]
        assert finding.status == "unanswerable"

    def test_a_path_exception_names_the_file_excepted(self):
        excepted = ruleset(
            "    exceptions:\n"
            f"      - {{path: {A}, reason: ruled,\n"
            "         ruled: {by: user, date: 2026-12-15, reason: ruled}}\n"
        )
        evaluation = Change({A: "// ignore: a\n"}).evaluate(
            [r for r in excepted.rules if r.id == "dart.suppression_added"]
        )
        assert [f.status for f in evaluation.findings] == ["excepted"]

    def test_the_set_aside_are_named_once(self):
        evaluation = Change({A: "// ignore: a\n// coverage:ignore-file\n"}).evaluate(
            set_aside=lambda rel, text: "coverage_exclude 'lib/**'"
        )
        assert evaluation.set_aside == ((A, "coverage_exclude 'lib/**'"),)
        assert core_findings.EVALUATED_KINDS  # the kind is the pattern kind


# -- D7: the gate -------------------------------------------------------------------------------


class TestTheGate:
    def test_mechanical_clean_names_the_set_aside(self, tmp_path):
        from test_adr_032_user_rules import gate, git

        from invariant.core.rules import RuleContext

        root = tmp_path / "proj"
        (root / "docs" / "guidelines").mkdir(parents=True)
        (root / "docs" / "guidelines" / "ruleset.yaml").write_text(
            RULESET.replace("EXCEPTIONS\n", ""), encoding="utf-8")
        (root / "lib").mkdir()
        (root / "lib" / "a.dart").write_text("f();\n", encoding="utf-8")
        git_project(root, {
            "version": 1, "project": {"name": "demo", "ecosystems": ["dart"]},
            "guidelines": {"ruleset": "docs/guidelines/ruleset.yaml"},
            "methodology": {"gates": {"coverage_exclude": ["lib/gen/**"]}},
        })
        git(root, "checkout", "-q", "-b", "work")
        (root / "lib" / "a.dart").write_text("f(); // ignore: a\n", encoding="utf-8")
        (root / "lib" / "gen").mkdir()
        (root / "lib" / "gen" / "b.dart").write_text("// ignore: b\n", encoding="utf-8")
        (root / "lib" / "c.g.dart").write_text(
            "// GENERATED CODE - DO NOT MODIFY BY HAND\n// ignore: c\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "add markers")
        pipe = {"methodology": "tdd", "state": "reviewing", "evidence": {}}
        ctx = RuleContext(manifest=Manifest.locate(root), cwd=root,
                          session={"id": "s", "base": "master", "files": []}, pipeline=pipe)
        result = gate(ctx, "guidelines.mechanical_clean")
        assert not result.verdict.ok
        assert "dart.suppression_added lib/a.dart:1" in result.verdict.message
        assert "lib/gen/b.dart" not in result.verdict.message
        assert "set aside from the marker rules" in result.verdict.detail
        assert "lib/gen/b.dart (coverage_exclude 'lib/gen/**')" in result.verdict.detail
        assert "lib/c.g.dart (generated" in result.verdict.detail


# -- D7: the ecosystem set ------------------------------------------------------------------------


def manifest_for(tmp_path, ecosystems) -> Manifest:
    return Manifest.from_raw(
        {"version": 1, "project": {"name": "d", "ecosystems": list(ecosystems)}},
        root=tmp_path, path=tmp_path / MANIFEST_RELPATH, env={},
    )


class TestTheEcosystemSet:
    DART_RULES = ("dart.suppression_added", "dart.coverage_ignore_added",
                  "flutter_test.update_goldens")

    @pytest.mark.parametrize("ecosystem", ["dart", "flutter"])
    def test_a_dart_project_gets_the_three_rules(self, tmp_path, ecosystem):
        text = docs_domain.default_ruleset(manifest_for(tmp_path, [ecosystem]), "docs/backlog")
        data = yaml.safe_load(text)
        ids = [r["id"] for r in data["rules"]]
        assert all(rule in ids for rule in self.DART_RULES)
        assert "dart" in [s["id"] for s in data["sections"]]
        for rule in data["rules"]:
            if rule["id"] in self.DART_RULES:
                assert rule["severity"] == "blocker" and rule["owner"] == "user"
                assert rule["phases"] == ["review", "landing"]
                assert rule["origin"]["set"] == "dart" and rule["origin"]["version"] == 3
        assert docs_domain.ecosystem_set_rules([ecosystem]) == self.DART_RULES

    def test_another_project_gets_none_and_its_text_is_unchanged(self, tmp_path):
        text = docs_domain.default_ruleset(manifest_for(tmp_path, ["python"]), "docs/backlog")
        assert "dart." not in text and "{{" not in text
        assert docs_domain.ecosystem_set_rules(["python"]) == ()

    def test_the_set_validates_where_dart_offers_markers(self, tmp_path):
        text = docs_domain.default_ruleset(manifest_for(tmp_path, ["flutter"]), "docs/backlog")
        parsed = parse(text, registered=REGISTERED, engines=_offered_engines([FLUTTER]),
                       read=lambda rel: docs_domain.default_catalogue().encode("utf-8"),
                       location="docs/guidelines/ruleset.yaml")
        rule = parsed.by_id("flutter_test.update_goldens")
        assert rule.check.markers == ("update_goldens",)
        assert parsed.by_id("dart.suppression_added").applies_to == (
            "*.dart", "analysis_options.yaml", "**/analysis_options.yaml")
        assert parsed.by_id("dart.coverage_ignore_added").applies_to == ("*.dart",)


class TestDoctor:
    def test_the_guidelines_ruleset_row_warns(self, tmp_path, monkeypatch, capsys):
        import json

        from invariant.cli.main import main

        root = tmp_path / "proj"
        git_project(root, {"version": 1, "project": {"name": "demo", "ecosystems": ["flutter"]}})
        monkeypatch.chdir(root)
        capsys.readouterr()
        main(["doctor", "--json"])
        rows = {c["check"]: c for c in json.loads(capsys.readouterr().out)["checks"]}
        row = rows["guidelines ruleset"]
        assert row["ok"] is True and row["warn"] is True
        assert "flutter_test.update_goldens" in row["detail"]

    def test_a_dart_project_with_no_ruleset_is_named_unjudged(self, tmp_path):
        from invariant.cli.main import _unjudged_sets_note

        note = _unjudged_sets_note(manifest_for(tmp_path, ["flutter"]))
        assert note is not None and "not judged" in note
        assert "dart.suppression_added" in note and "invariant guidelines adopt" in note

    def test_another_project_has_no_note(self, tmp_path):
        from invariant.cli.main import _unjudged_sets_note

        assert _unjudged_sets_note(manifest_for(tmp_path, ["python"])) is None

    def test_a_project_with_a_ruleset_has_no_note(self, tmp_path):
        from invariant.cli.main import _unjudged_sets_note

        manifest = Manifest.from_raw(
            {"version": 1, "project": {"name": "d", "ecosystems": ["dart"]},
             "guidelines": {"ruleset": "r.yaml"}},
            root=tmp_path, path=tmp_path / MANIFEST_RELPATH, env={},
        )
        assert _unjudged_sets_note(manifest) is None


def test_the_value_objects():
    assert Marker("suppression", "a", 1) == Marker(kind="suppression", name="a", line=1)
    assert CommandReading() == CommandReading(hazards=(), notes=())


# -- the engine seam (the user's ruling of 2026-12-15, DEC_ADR_041_I6) -----------------------


TOY_RULESET = """\
version: 3
sections:
  - id: toy
    title: Toy
rules:
  - id: toy.rule
    section: toy
    title: A toy engine's rule
    statement: A file holds no toy word.
    severity: blocker
    phases: [review]
    applies_to: ["*.txt"]
    check: {kind: pattern, engine: toy, word: bad}
"""


@pytest.fixture
def toy(monkeypatch):
    """A toy ``pattern`` engine, added to the two tables and nowhere else."""
    from invariant.core import guidelines as core_guidelines

    def read(reader, where, raw, applies_to):
        return core_guidelines.Check(kind="pattern", engine="toy", match=str(raw["word"]))

    def counted_words(rule, rel, inputs):
        text = inputs.texts.get(rel)
        hits = text.split("\n").count(rule.check.match) if isinstance(text, str) else 0
        return [core_findings._finding(rule, rel, "new", note="a toy word")] * hits

    engine = core_guidelines.Engine(
        name="toy", kind="pattern", required=("word",), read=read,
        summary=lambda check, code: f"pattern (toy): {code(check.match or '')}",
        returns=Returns.FILE,
        needs="toy", unoffered="engine 'toy' needs an adapter that reads toys",
        unbaselined="toy pattern rule, which no baseline holds",
        advised_at_edit=False,
    )
    monkeypatch.setitem(core_guidelines.ENGINES, "toy", engine)
    monkeypatch.setitem(
        core_findings._FILE_EVALUATORS, "toy", core_findings._PerFile(counted_words)
    )
    return engine


def toy_ruleset(engines=frozenset({"toy"}), text=TOY_RULESET):
    return parse(text, registered=REGISTERED, engines=engines)


class TestTheEngineSeam:
    """A new engine is one ``Engine`` entry and one evaluator entry: every
    engine-blind site picks it up through the tables, and none of them names
    an engine (solid.open-closed, the user's ruling of 2026-12-15)."""

    def test_the_engines_in_the_order_a_refusal_names_them(self):
        from invariant.core.guidelines import engine_of, engines_of

        assert engines_of("pattern") == ("regex", "markers")
        assert engines_of("boundary") == ("imports", "fitness")
        assert engine_of("pattern", "nope").name == "regex"
        assert engine_of("pattern", "imports").name == "regex"
        assert engine_of("boundary", None).name == "imports"
        assert engine_of("boundary", "fitness").unbaselined is not None
        assert engine_of("pattern", "regex").unbaselined is None

    def test_a_new_engine_loads_through_the_table(self, toy):
        rule = toy_ruleset().by_id("toy.rule")
        assert rule.check.engine == "toy" and rule.check.match == "bad"

    def test_its_keys_are_its_own(self, toy):
        with pytest.raises(RulesetError, match="missing word"):
            toy_ruleset(text=TOY_RULESET.replace(", word: bad", ""))
        with pytest.raises(RulesetError, match="match"):
            toy_ruleset(text=TOY_RULESET.replace("word: bad", "word: bad, match: x"))

    def test_its_adapter_question_is_asked(self, toy):
        with pytest.raises(RulesetError, match="reads toys"):
            toy_ruleset(engines=frozenset())
        assert toy_ruleset(engines=None).by_id("toy.rule") is not None

    def test_an_unknown_engine_names_the_tables_engines_and_is_never_unoffered(self, toy):
        with pytest.raises(RulesetError) as caught:
            toy_ruleset(engines=frozenset(),
                        text=TOY_RULESET.replace("engine: toy, word: bad",
                                                 "engine: nope, in: any, match: x"))
        problems = str(caught.value.problems)
        assert "the pattern engines are regex, markers, toy" in problems
        assert "reads toys" not in problems

    def test_its_summary_baseline_and_advisory_come_from_the_descriptor(self, toy):
        from invariant.core.guidelines import _check_summary
        from invariant.core.rules import _advised_at_edit

        rule = toy_ruleset().by_id("toy.rule")
        assert _check_summary(rule.check, str) == "pattern (toy): bad"
        assert not baselined(rule)
        entries = parse_baseline("toy.rule  a.txt  0123456789ab  1\n")
        (problem,) = baseline_rule_problems(entries, toy_ruleset())
        assert "is a toy pattern rule, which no baseline holds" in problem
        assert _advised_at_edit(rule) is False

    def test_evaluate_dispatches_to_its_evaluator(self, toy):
        files = {"a.txt": "bad\nfine\nbad\n", "b.md": "bad\n"}
        evaluation = evaluate(
            toy_ruleset().rules, sorted(files),
            read=lambda rel: files[rel].encode("utf-8"),
            mask=lambda *a: None, references=lambda rel: [],
        )
        assert [(f.path, f.status) for f in evaluation.findings] == [
            ("a.txt", "new"), ("a.txt", "new")]
        assert evaluation.scanned == 1 and evaluation.rules == 1

    def test_a_path_exception_still_comes_first(self, toy):
        excepted = TOY_RULESET.replace(
            "    check:",
            "    exceptions:\n      - {path: a.txt, reason: ruled}\n    check:",
        )
        evaluation = evaluate(
            toy_ruleset(text=excepted).rules, ["a.txt"],
            read=lambda rel: b"bad\n", mask=lambda *a: None, references=lambda rel: [],
        )
        assert [f.status for f in evaluation.findings] == ["excepted"]

    def test_a_record_naming_a_markers_rule_is_refused_with_its_own_reason(self):
        from invariant.core.rules import BaselineRefused, _baselined_rules

        with pytest.raises(BaselineRefused, match="markers pattern rule") as caught:
            _baselined_rules(ruleset(), ("dart.suppression_added",))
        assert "fitness" not in str(caught.value)

    def test_adopt_hands_the_record_only_rules_a_baseline_holds(self, tmp_path, monkeypatch):
        from test_adr_032_user_rules import RULESET as V2_RULESET
        from test_adr_032_user_rules import context
        from test_guidelines_domain import RULESET_REL, write

        from invariant.domains.guidelines import GuidelinesDomain

        root = tmp_path / "proj"
        root.mkdir()
        write(root, RULESET_REL, V2_RULESET)
        git_project(root, {"version": 1,
                           "project": {"name": "d", "ecosystems": ["dart"]},
                           "guidelines": {"ruleset": RULESET_REL}})
        monkeypatch.chdir(root)
        plan = GuidelinesDomain(context(root)).plan_adopt(
            docs_domain.default_ruleset(manifest_for(tmp_path, ["dart"]), "docs/backlog.rst"),
            docs_domain.default_catalogue(),
        )
        assert set(TestTheEcosystemSet.DART_RULES) <= set(plan.rules)
        assert not set(TestTheEcosystemSet.DART_RULES) & set(plan.baseline_rules or ())
