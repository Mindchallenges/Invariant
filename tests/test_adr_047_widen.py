"""ADR-047 D6: a rule that watches a page also watches where its text went.

`core/guidelines.widen_rule` adds paths at the end of a rule's `applies_to`
and `links`, as text: in the list's own style and spelling, with every other
byte kept. Adding widens, which needs no ruling (DEC_ADR_032_D7), and an edit
that would read as anything else is refused.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from invariant.core import guidelines
from invariant.core.guidelines import (
    EditUnwritable,
    RulesetError,
    unruled_changes,
    widen_rule,
)
from invariant.core.rules import all_rules

REGISTERED = frozenset(spec.id for spec in all_rules())
OLD = "docs/architecture/overview.rst"
NEW = "docs/architecture/system/index.rst"
OTHER = "docs/architecture/subsystems/index.rst"

HEAD = """\
# This comment is kept by every edit.
version: 2
sections:
  - id: docs
    title: Documents
rules:
"""

BODY = """\
    section: docs
    title: A title
    statement: >
      A statement folded
      over two lines.
    severity: blocker
    owner: user
    phases: [review]
"""

CHECK = """\
    check: {kind: judgement, evidence: citation, scope: diff}
"""

BLOCK = f"""\
  - id: docs.block
{BODY}    applies_to:
      - {OLD}   # the old page
      - docs/architecture/cli.rst
      # nothing below this line is watched yet
{CHECK}    links:
      - {OLD}
      - DEC_ADR_007_D6
"""

FLOW = f"""\
  - id: docs.flow
{BODY}    applies_to: ["{OLD}", "docs/architecture/cli.rst"]  # both by hand
{CHECK}    links: ['{OLD}']
"""

RULESET = HEAD + BLOCK + FLOW


def read(text: str, rule_id: str) -> dict:
    return next(r for r in yaml.safe_load(text)["rules"] if r["id"] == rule_id)


def added_lines(before: str, after: str) -> list[str]:
    """The lines `after` has beyond `before`, every line of `before` kept in
    its order; an AssertionError where one is not."""
    kept = before.splitlines(keepends=True)
    added = []
    for line in after.splitlines(keepends=True):
        if kept and line == kept[0]:
            kept.pop(0)
        else:
            added.append(line)
    assert not kept, f"lost or changed: {kept[0]!r}"
    return added


class TestABlockList:
    def test_a_path_goes_at_the_end_and_every_other_byte_stays(self):
        text = widen_rule(RULESET, "docs.block", applies_to=[NEW])
        assert added_lines(RULESET, text) == [f"      - {NEW}\n"]
        assert read(text, "docs.block")["applies_to"] == [OLD, "docs/architecture/cli.rst", NEW]

    def test_both_lists_at_once_in_the_order_given(self):
        text = widen_rule(RULESET, "docs.block", applies_to=[NEW, OTHER], links=[OTHER])
        rule = read(text, "docs.block")
        assert rule["applies_to"][-2:] == [NEW, OTHER]
        assert rule["links"] == [OLD, "DEC_ADR_007_D6", OTHER]
        assert added_lines(RULESET, text) == [
            f"      - {NEW}\n", f"      - {OTHER}\n", f"      - {OTHER}\n",
        ]

    def test_a_list_level_with_its_key(self):
        text = RULESET.replace("      - docs", "    - docs").replace("      - DEC", "    - DEC")
        widened = widen_rule(text, "docs.block", applies_to=[NEW], links=[NEW])
        assert added_lines(text, widened) == [f"    - {NEW}\n"] * 2

    def test_a_path_yaml_would_not_read_bare_is_quoted(self):
        text = widen_rule(RULESET, "docs.block", applies_to=["**/*.rst", "docs/{a,b}.rst"])
        assert added_lines(RULESET, text) == ['      - "**/*.rst"\n', '      - "docs/{a,b}.rst"\n']
        assert read(text, "docs.block")["applies_to"][-2:] == ["**/*.rst", "docs/{a,b}.rst"]


class TestAFlowList:
    def test_a_path_is_added_inside_the_brackets_and_the_comment_stays(self):
        text = widen_rule(RULESET, "docs.flow", applies_to=[NEW])
        assert text == RULESET.replace(
            '"docs/architecture/cli.rst"]  # both by hand',
            f'"docs/architecture/cli.rst", "{NEW}"]  # both by hand',
        )

    def test_it_takes_the_quotes_the_list_uses(self):
        text = widen_rule(RULESET, "docs.flow", links=[NEW])
        assert text == RULESET.replace(f"['{OLD}']", f"['{OLD}', '{NEW}']")

    def test_a_list_over_several_lines_with_a_comma_after_its_last_entry(self):
        text = RULESET.replace(
            f'["{OLD}", "docs/architecture/cli.rst"]',
            f'[\n      "{OLD}",\n      "docs/architecture/cli.rst",  # last\n    ]',
        )
        widened = widen_rule(text, "docs.flow", applies_to=[NEW])
        assert read(widened, "docs.flow")["applies_to"][-1] == NEW
        assert "# last" in widened and "# both by hand" in widened

    def test_an_empty_list(self):
        text = RULESET.replace(f"links: ['{OLD}']", "links: []")
        widened = widen_rule(text, "docs.flow", links=[NEW, OTHER])
        assert widened == text.replace("links: []", f'links: ["{NEW}", "{OTHER}"]')


class TestAListTheRuleLacks:
    def without_links(self, text: str, rule_id: str) -> str:
        head, found, rest = text.partition(f"  - id: {rule_id}\n")
        rule, _links, tail = rest.partition("    links:")
        after = tail[tail.index("  - id:"):] if "  - id:" in tail else ""
        return head + found + rule + after

    def test_it_is_written_at_the_rules_end_in_the_style_of_applies_to(self):
        text = self.without_links(RULESET, "docs.block")
        widened = widen_rule(text, "docs.block", links=[NEW])
        assert added_lines(text, widened) == ["    links:\n", f"      - {NEW}\n"]
        assert read(widened, "docs.block")["links"] == [NEW]
        text = self.without_links(RULESET, "docs.flow")
        widened = widen_rule(text, "docs.flow", links=[NEW, OTHER])
        assert added_lines(text, widened) == [f'    links: ["{NEW}", "{OTHER}"]\n']

    def test_a_rule_written_on_one_line(self):
        line = f"  - {{id: docs.line, title: T, applies_to: [{OLD}]}}  # short\n"
        text = RULESET + line
        widened = widen_rule(text, "docs.line", applies_to=[NEW], links=[OTHER])
        assert widened == RULESET + (
            f"  - {{id: docs.line, title: T, applies_to: [{OLD}, {NEW}], links: [{OTHER}]}}"
            f"  # short\n"
        )


class TestWhatIsKept:
    def test_a_path_already_there_is_not_added_again(self):
        text = widen_rule(RULESET, "docs.block", applies_to=[OLD, NEW, NEW], links=[OLD])
        assert added_lines(RULESET, text) == [f"      - {NEW}\n"]

    def test_nothing_to_add_is_the_text_as_it_was(self):
        assert widen_rule(RULESET, "docs.block") is RULESET
        assert widen_rule(RULESET, "docs.flow", applies_to=[OLD], links=[OLD]) is RULESET

    def test_a_text_with_no_newline_at_its_end_gets_none(self):
        text = (HEAD + FLOW + BLOCK).rstrip("\n")
        widened = widen_rule(text, "docs.block", links=[NEW])
        assert widened == f"{text}\n      - {NEW}"

    def test_the_line_breaks_are_the_texts_own(self):
        text = RULESET.replace("\n", "\r\n")
        widened = widen_rule(text, "docs.block", applies_to=[NEW], links=[NEW])
        assert widened == widen_rule(
            RULESET, "docs.block", applies_to=[NEW], links=[NEW]
        ).replace("\n", "\r\n")


class TestRefusals:
    def test_an_unknown_rule_is_refused_by_name(self):
        with pytest.raises(RulesetError, match="docs.nowhere"):
            widen_rule(RULESET, "docs.nowhere", links=[NEW])

    def test_a_key_that_is_no_list(self):
        text = RULESET.replace(f"links: ['{OLD}']", f"links: {OLD}")
        with pytest.raises(RulesetError, match="links"):
            widen_rule(text, "docs.flow", links=[NEW])

    def test_a_list_two_rules_share_is_never_widened_for_both(self):
        text = RULESET.replace(f"links: ['{OLD}']", f"links: &shared ['{OLD}']") + (
            "  - {id: docs.shares, title: T, applies_to: [x], links: *shared}\n"
        )
        for rule_id in ("docs.flow", "docs.shares"):
            with pytest.raises(EditUnwritable) as refused:
                widen_rule(text, rule_id, links=[NEW])
            assert NEW in refused.value.entry  # what to add by hand


def test_a_users_rule_widened_needs_no_ruling():
    """DEC_ADR_032_D7: only taking something out of a rule the user owns, or
    rewording it, is the user's to rule on."""

    def parse(text):
        return guidelines.parse(text, registered=REGISTERED)

    before = parse(RULESET)
    assert before.by_id("docs.block").owner == "user"
    widened = widen_rule(RULESET, "docs.block", applies_to=[NEW], links=[OTHER])
    assert unruled_changes(before, parse(widened)) == ()
    narrowed = widened.replace("      - docs/architecture/cli.rst\n", "")
    assert unruled_changes(before, parse(narrowed))  # the check does look


def test_this_projects_rules_are_widened_line_by_line():
    path = Path(__file__).resolve().parents[1] / "docs" / "guidelines" / "ruleset.yaml"
    text = path.read_text(encoding="utf-8")
    page = "docs/architecture/system/a-page-of-this-test.rst"
    linked = [r["id"] for r in yaml.safe_load(text)["rules"] if "links" in r]
    assert linked
    for rule_id in linked[:3]:
        widened = widen_rule(text, rule_id, applies_to=[page], links=[page])
        assert added_lines(text, widened) == [f"      - {page}\n"] * 2
