"""ADR-041 increment 4: the Dart region reader through the engine (D8;
DEC_ADR_041_I4).

One reader of Dart's comments and strings answers the ``mask`` engine,
``executable_text`` and the declaration reader. The adapter-level cases (the
reader's regions, its bound, the mask and the reduction, the workspace
areas) are in ``tests/test_adapters_dart.py``. This file holds what the
increment delivers to the engine's own consumers:

- a guideline ``pattern`` rule ``in: comments`` matches a text in a comment
  and not the same text in a string, and ``in: strings`` the reverse;
- a comment-only ``.dart`` edit is set aside by ``coverage.meets_floor``, and a
  code or literal edit is held to the floor;
- a cochange ``executable`` trigger reads the same answer.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_rules import ctx_factory, only, repo, run, write_manifest  # noqa: F401

from invariant.adapters import get_adapter
from invariant.core.findings import History, evaluate
from invariant.core.git import AddedLines
from invariant.core.guidelines import parse
from invariant.core.rules import (
    _executable_text,
    _lexical_mask,
    _offered_engines,
    all_rules,
)
from invariant.core.rules import evaluate as evaluate_rules

DART = get_adapter("dart")
REGISTERED = frozenset(spec.id for spec in all_rules())

RULESET = """\
version: 1
sections:
  - id: style
    title: Style
  - id: tests
    title: Tests
rules:
  - id: style.literal-in-comments
    section: style
    title: The literal in a comment
    statement: The literal is not named in a comment.
    severity: blocker
    phases: [review]
    applies_to: ["lib/**"]
    check: {kind: pattern, engine: regex, in: comments, match: 'Colour\\(0x'}
  - id: style.literal-in-strings
    section: style
    title: The literal in a string
    statement: The literal is not written in a string.
    severity: blocker
    phases: [review]
    applies_to: ["lib/**"]
    check: {kind: pattern, engine: regex, in: strings, match: 'Colour\\(0x'}
  - id: style.literal-in-code
    section: style
    title: The literal in code
    statement: The literal is not written in code.
    severity: blocker
    phases: [review]
    applies_to: ["lib/**"]
    check: {kind: pattern, engine: regex, in: code, match: 'Colour\\(0x'}
  - id: tests.view-has-test
    section: tests
    title: A view change touches its test
    statement: A change to lib/X.dart touches test/X_test.dart.
    severity: blocker
    phases: [landing]
    applies_to: ["lib/*.dart"]
    check:
      kind: cochange
      form: pair
      when: {change: executable}
      then: {each: "test/{stem}_test.dart"}
"""

VIEW = "lib/view.dart"

#: The same text in a comment (line 1) and in a string (line 2), and none in code.
SOURCE = (
    "// Colour(0xFF00) is the brand\n"
    "final label = 'Colour(0xFF00)';\n"
    "final ok = theme.brand;\n"
)


@pytest.fixture
def ruleset():
    """Parsed as ``guidelines.ruleset_valid`` parses it for a dart-only
    project: the masked rules are refused unless dart offers ``mask``."""
    return parse(RULESET, registered=REGISTERED, engines=_offered_engines([DART]))


def dart_mask(rel, text, keep):
    return _lexical_mask([DART], Path(rel), text, keep)


def dart_executable(rel, text):
    return _executable_text([DART], Path(rel), text)


def lines_of(evaluation, rule_id):
    return [f.line for f in evaluation.findings if f.rule == rule_id and f.counts]


class TestAPatternRuleReadsTheRegionItNames:
    def run(self, ruleset, source=SOURCE):
        rules = [r for r in ruleset.rules if r.check.kind == "pattern"]
        return evaluate(
            rules,
            [VIEW],
            read=lambda rel: source.encode("utf-8"),
            mask=dart_mask,
            references=lambda rel: [],
        )

    def test_a_dart_project_may_write_masked_pattern_rules(self, ruleset):
        assert "mask" in _offered_engines([DART])
        assert ruleset.by_id("style.literal-in-comments").check.scope == "comments"

    def test_in_comments_matches_the_comment_and_not_the_string(self, ruleset):
        evaluation = self.run(ruleset)
        assert lines_of(evaluation, "style.literal-in-comments") == [1]

    def test_in_strings_matches_the_string_and_not_the_comment(self, ruleset):
        evaluation = self.run(ruleset)
        assert lines_of(evaluation, "style.literal-in-strings") == [2]

    def test_in_code_matches_neither(self, ruleset):
        assert lines_of(self.run(ruleset), "style.literal-in-code") == []

    def test_an_interpolated_expression_is_code(self, ruleset):
        evaluation = self.run(ruleset, "final s = 'a ${Colour(0x1)} b';\n")
        assert lines_of(evaluation, "style.literal-in-code") == [1]
        assert lines_of(evaluation, "style.literal-in-strings") == []

    def test_a_file_the_reader_cannot_finish_is_unanswerable(self, ruleset):
        evaluation = self.run(ruleset, "final s = 'never closed\n")
        statuses = {f.rule: f.status for f in evaluation.findings}
        assert statuses["style.literal-in-comments"] == "unanswerable"


class TestACochangeExecutableTriggerReadsTheSameAnswer:
    BEFORE = b"int f(int a) => a + g('x');\n"

    def run(self, ruleset, after):
        rule = ruleset.by_id("tests.view-has-test")
        history = History(
            existed=lambda rel: rel == VIEW,
            before=lambda rel: self.BEFORE if rel == VIEW else None,
            lines=lambda: {VIEW: AddedLines(lines=frozenset({1}))},
            executable=dart_executable,
        )
        return evaluate(
            [rule],
            [VIEW],
            read=lambda rel: after,
            mask=dart_mask,
            references=lambda rel: [],
            history=history,
        )

    def test_a_comment_only_edit_owes_no_test(self, ruleset):
        after = b"/// Why.\nint f(int a) =>\n    a + g('x'); // ok\n"
        assert self.run(ruleset, after).findings == ()

    @pytest.mark.parametrize(
        "after", [b"int f(int a) => a - g('x');\n", b"int f(int a) => a + g('y');\n"]
    )
    def test_a_code_or_literal_edit_owes_its_test(self, ruleset, after):
        (finding,) = [f for f in self.run(ruleset, after).findings if f.counts]
        assert finding.status == "new"
        assert "test/view_test.dart" in finding.note


@pytest.fixture
def project(ctx_factory):  # noqa: F811 - the fixture imported from test_rules
    """A main checkout and a linked session worktree (``test_rules``)."""
    return ctx_factory


class TestACommentOnlyDartEditIsNotHeldToTheFloor:
    """The comment-only exclusion reaches Dart, as it reached Python."""

    SRC = "lib/src/view.dart"
    BEFORE = "String go() {\n  // queued into pending\n  return run('a ${b} c');\n}\n"

    def verdict(self, project, after):
        main, wt = project.main, project.wt
        landed = main / self.SRC
        landed.parent.mkdir(parents=True, exist_ok=True)
        landed.write_text(self.BEFORE, encoding="utf-8")
        run(["git", "add", "-A"], main)
        run(["git", "commit", "-qm", "base"], main)
        run(["git", "merge", "-q", "--ff-only", "master"], wt)
        path = wt / self.SRC
        path.write_text(after, encoding="utf-8")
        write_manifest(
            main,
            {
                "version": 1,
                "project": {"name": "demo", "ecosystems": ["dart"]},
                "methodology": {
                    "gates": {"coverage_min": 90, "coverage_scope": "touched"}
                },
            },
        )
        ctx = project(
            cwd=wt,
            session={
                "id": "s1",
                "files": [self.SRC],
                "worktree": str(wt),
                "base": "master",
            },
            pipeline={"evidence": {"coverage": {str(path): 30.0}}},
        )
        return only(evaluate_rules(["coverage.meets_floor"], ctx)).verdict

    def test_a_comment_only_edit_below_the_floor_does_not_block(self, project):
        after = (
            "/// Goes.\nString go() {\n  /* queued for review */\n\n"
            "  return run('a ${b} c'); // ok\n}\n"
        )
        verdict = self.verdict(project, after)
        assert verdict.ok, verdict.message
        assert "altered no code" in (verdict.detail or "")

    @pytest.mark.parametrize(
        "after",
        [
            "String go() {\n  // queued into pending\n  return run('a ${d} c');\n}\n",
            "String go() {\n  // queued into pending\n  return run('a ${b}  c');\n}\n",
        ],
    )
    def test_a_code_or_literal_change_still_blocks(self, project, after):
        verdict = self.verdict(project, after)
        assert not verdict.ok
        assert "below the 90% floor" in verdict.message
