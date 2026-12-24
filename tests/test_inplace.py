"""ADR-045 increment 17: one key of a YAML text is changed and nothing else.

``core/inplace`` edits the file a person wrote: every comment, blank line and
line end stays, and an edit that would not read back as exactly what was meant
is refused. BUG_148's two symptoms are here, on the new editor: a file with
CRLF ends was written back with LF, and a value that ended in a line beginning
with ``#`` left that line behind.
"""

from __future__ import annotations

import difflib
from pathlib import Path

import pytest
import yaml

from invariant.core.inplace import NotInPlace, Put, TakeOut, edited

OWN = Path(__file__).resolve().parents[1] / ".claude" / "invariant.yaml"


def put(text, dotted, value):
    return edited(text, [Put(tuple(dotted.split("/")), value)])


def out(text, dotted):
    return edited(text, [TakeOut(tuple(dotted.split("/")))])


def changed(before, after):
    """The lines taken out and the lines put in, each with its line end."""
    lines = list(difflib.ndiff(before.splitlines(True), after.splitlines(True)))
    return ([line[2:] for line in lines if line.startswith("- ")],
            [line[2:] for line in lines if line.startswith("+ ")])


TEXT = """\
# The project's settings.
version: 1

enforcement:
  # Agreed with everybody.
  profile: standard  # not loose

  rules:
    # Slow on the old machine.
    coverage.meets_floor: warn
    "test.all_pass": block   # always

# host:
#   window_model: opus
session:
  push: false
"""


class TestPuttingAValue:
    def test_only_the_value_changes(self):
        assert put(TEXT, "enforcement/profile", "strict") == TEXT.replace(
            "profile: standard  #", "profile: strict  #")
        assert put(TEXT, "session/push", True) == TEXT.replace("push: false", "push: true")

    def test_a_key_in_quotation_marks_keeps_them(self):
        assert put(TEXT, "enforcement/rules/test.all_pass", "warn") == TEXT.replace(
            '"test.all_pass": block', '"test.all_pass": warn')

    def test_the_same_value_changes_nothing(self):
        text = "a:   'x'   # as it is\n"
        assert put(text, "a", "x") == text

    def test_one_that_only_looks_the_same_is_changed(self):
        assert put("a: 1\n", "a", True) == "a: true\n"
        assert put("a: 1\n", "a", 1.0) == "a: 1.0\n"

    def test_a_key_in_a_comment_is_no_key(self):
        after = put(TEXT, "host/window_model", "opus")
        assert after == TEXT + "host:\n  window_model: opus\n"

    @pytest.mark.parametrize("dotted, added", [
        ("items", "items: 1\n"),
        ("items/path", "items:\n  path: 1\n"),
        ("items/a/b/c", "items:\n  a:\n    b:\n      c: 1\n"),
    ])
    def test_a_key_that_is_not_there_goes_to_the_end(self, dotted, added):
        assert put(TEXT, dotted, 1) == TEXT + added

    @pytest.mark.parametrize("dotted, after_line, added", [
        ("enforcement/rules/lint.clean", '    "test.all_pass": block   # always\n',
         "    lint.clean: 1\n"),
        ("enforcement/more", '    "test.all_pass": block   # always\n', "  more: 1\n"),
        ("enforcement/more/deep", '    "test.all_pass": block   # always\n',
         "  more:\n    deep: 1\n"),
    ])
    def test_or_to_the_end_of_its_block(self, dotted, after_line, added):
        assert put(TEXT, dotted, 1) == TEXT.replace(after_line, after_line + added)

    def test_the_indent_is_the_blocks_own(self):
        text = "a:\n      b: 1\n"
        assert put(text, "a/c", 2) == text + "      c: 2\n"

    @pytest.mark.parametrize("empty", ["", " {}", " null", " ~", "   # none yet", " {}  # none yet"])
    def test_an_empty_block_is_filled(self, empty):
        after = put(f"a:{empty}\nz: 1\n", "a/b", 2)
        assert yaml.safe_load(after) == {"a": {"b": 2}, "z": 1}
        assert ("# none yet" in after) == ("#" in empty)
        assert after.endswith("  b: 2\nz: 1\n")

    @pytest.mark.parametrize("text", ["", "\n", "# only words\n", "# only words", "---\n"])
    def test_an_empty_file(self, text):
        after = put(text, "a/b", 1)
        assert after.startswith(text) and yaml.safe_load(after) == {"a": {"b": 1}}

    @pytest.mark.parametrize("value, written", [
        (None, "null"), (True, "true"), (3, "3"), (2.5, "2.5"), ("off", "'off'"), ("1", "'1'"),
        ("a: b", "'a: b'"), ("x # y", "'x # y'"), ("", "''"), ("Grüße", "Grüße"),
        ("two\nlines", '"two\\nlines"'), ([], "[]"), ({}, "{}"),
    ])
    def test_every_kind_of_value_on_its_line(self, value, written):
        assert put("a: 0  # why\n", "a", value) == f"a: {written}  # why\n"
        assert put("a:  # why\n", "a", value) in (f"a: {written}  # why\n", "a:  # why\n")

    def test_a_long_value_is_not_broken(self):
        words = "word " * 60 + "end"
        assert put("a: 0\n", "a", words) == f"a: {words}\n"

    def test_a_value_of_several_lines_goes_whole(self):
        for old in ("a: |\n  one\n  # two\nz: 1\n", "a: >-  # why\n  one\n\n  # two\n\nz: 1\n",
                    "a: one\n  two\nz: 1\n", "a: 'one\n\n  # two'\nz: 1\n"):
            after = put(old, "a", "x")
            assert yaml.safe_load(after) == {"a": "x", "z": 1}
            assert "two" not in after and after.startswith("a: x")

    def test_the_space_after_it_stays(self):
        assert put("a: |\n  one\n\n\n# next\nz: 1\n", "a", 2) == "a: 2\n\n\n# next\nz: 1\n"


class TestTakingOut:
    def test_it_takes_the_comment_directly_above_along(self):
        assert changed(TEXT, out(TEXT, "enforcement/rules/coverage.meets_floor")) == (
            ["    # Slow on the old machine.\n", "    coverage.meets_floor: warn\n"], [])

    def test_and_no_other(self):
        text = "# The file.\n\n# About a.\na: 1\n\n# About b.\n\nb: 2\n"
        assert out(text, "a") == "# The file.\n\n\n# About b.\n\nb: 2\n"
        assert out(text, "b") == "# The file.\n\n# About a.\na: 1\n\n# About b.\n\n"

    def test_the_first_lines_of_a_file_are_about_the_file(self):
        assert out("# The file.\na: 1\nb: 2\n", "a") == "# The file.\nb: 2\n"

    def test_a_block_goes_whole(self):
        assert out(TEXT, "enforcement/rules") == TEXT[:TEXT.index("  rules:")] + (
            TEXT[TEXT.index("\n# host:"):])

    @pytest.mark.parametrize("dotted", ["nothing", "enforcement/nothing", "session/push/deep",
                                        "nothing/at/all"])
    def test_what_is_not_there_changes_nothing(self, dotted):
        assert out(TEXT, dotted) == TEXT

    def test_the_block_around_the_last_one_stays_empty(self):
        """An empty block can mean something: no exceptions, from now on."""
        assert out("a:  # why\n  b: 1\nz: 1\n", "a/b") == "a: {}  # why\nz: 1\n"
        assert out("a: 1\n", "a") == ""

    def test_a_value_ending_in_a_line_like_a_comment_goes_whole(self):
        """BUG_148, the second symptom."""
        text = "a:\n  b: |\n    why\n    # not a comment\n  c: 1\n"
        assert out(text, "a/b") == "a:\n  c: 1\n"


BLOCK = """\
a:
  # The first.
  - one   # 1
  # The second.
  - "two"

  # Apart.

  - three
z: 1
"""
FLOW = "a: [one, 'two',  three]  # why\nz: 1\n"
LINES = """\
a: [
  one,    # 1
  # The second.
  "two",
  three   # 3
]
z: 1
"""


class TestLists:
    def test_one_more_goes_to_the_end(self):
        new = ["one", "two", "three", "four, five"]
        assert put(BLOCK, "a", new) == BLOCK.replace("  - three\n", "  - three\n  - four, five\n")
        assert put(FLOW, "a", new) == FLOW.replace("three]", "three, 'four, five']")
        assert put(LINES, "a", new) == LINES.replace(
            "three   # 3\n", "three,   # 3\n  'four, five'\n")

    def test_one_that_goes_takes_its_comment_along(self):
        new = ["one", "three"]
        assert put(BLOCK, "a", new) == BLOCK.replace('  # The second.\n  - "two"\n', "")
        assert put(FLOW, "a", new) == FLOW.replace("'two',  ", "")
        assert put(LINES, "a", new) == LINES.replace('  # The second.\n  "two",\n', "")

    @pytest.mark.parametrize("text", [BLOCK, FLOW, LINES])
    @pytest.mark.parametrize("new", [
        ["one"], ["three"], ["two"], [], ["four"], ["two", "four"], ["one", "two", "three", "one"],
        ["three", "two", "one"], ["zero", "one", "two", "three"], [1, True, None],
    ])
    def test_every_other_change_reads_back(self, text, new):
        after = put(text, "a", new)
        assert yaml.safe_load(after) == {"a": new, "z": 1}
        assert after.endswith("z: 1\n")

    def test_what_stays_keeps_its_words_in_another_order(self):
        after = put(BLOCK, "a", ["three", "one", "four"])
        assert after.index("- three") < after.index("# The first.") < after.index("- one   # 1")
        assert after.index("- one   # 1") < after.index("- four") and "second" not in after

    def test_another_order_where_the_file_has_no_newline_at_the_end(self):
        assert put("a:\n  - x  # 1\n  - y", "a", ["y", "x"]) == "a:\n  - y\n  - x  # 1"

    def test_another_order_in_brackets(self):
        assert put("a: ['x # y', z]  # why\n", "a", ["z", "x # y"]) == (
            "a: [z, 'x # y']  # why\n")
        with pytest.raises(NotInPlace, match="in a way"):  # whose comment is it?
            put("a: [x, y,  # which\n  z]\n", "a", ["z", "y", "x"])

    def test_an_empty_one_keeps_its_line_and_its_place(self):
        assert put("a:  # why\n  - x\nz: 1\n", "a", []) == "a: []  # why\nz: 1\n"
        assert put("a: []  # why\n", "a", ["x"]) == "a: [x]  # why\n"
        assert put("a: [x]  # why\n", "a", []) == "a: []  # why\n"

    def test_a_new_one_is_a_block(self):
        assert put("a: 1  # why\n", "a", ["x", "y"]) == "a:  # why\n  - x\n  - y\n"
        assert put("z: 1\n", "a/b", ["x"]) == "z: 1\na:\n  b:\n    - x\n"

    def test_the_dash_keeps_its_place(self):
        text = "a:\n- x\nz: 1\n"
        assert put(text, "a", ["x", "y"]) == "a:\n- x\n- y\nz: 1\n"
        assert put(text, "a", ["y"]) == "a:\n- y\nz: 1\n"

    def test_entries_that_are_mappings(self):
        text = "a:\n  - from: x   # why\n    to: y\n  - {from: u, to: v}\nz: 1\n"
        more = [{"from": "x", "to": "y"}, {"from": "u", "to": "v"}, {"from": "p", "to": "q"}]
        assert put(text, "a", more) == text.replace(
            "z: 1\n", "  - from: p\n    to: q\nz: 1\n")
        assert put(text, "a", more[1:2]) == "a:\n  - {from: u, to: v}\nz: 1\n"

    def test_a_list_turns_into_a_word_and_back(self):
        assert put(BLOCK, "a", "x") == "a: x\nz: 1\n"
        assert put("a: x\nz: 1\n", "a", {"b": [1]}) == "a:\n  b:\n    - 1\nz: 1\n"


class TestMappings:
    def test_only_the_parts_that_differ_change(self):
        text = "a:\n  # One.\n  x: 1   # 1\n  # Two.\n  y: 2\n  w: {k: 1}\nz: 1\n"
        after = put(text, "a", {"x": 1, "w": {"k": 1}, "v": 5})
        assert after == "a:\n  # One.\n  x: 1   # 1\n  w: {k: 1}\n  v: 5\nz: 1\n"

    def test_a_ruling_put_in_the_place_of_another_leaves_nothing_of_it(self):
        """BUG_148, the second symptom, as a ruling is replaced."""
        text = ("rulings:\n  test.all_pass:\n    by: Ann\n    reason: |\n      Slow.\n"
                "      # Ask again.\n    date: '2026-01-02'\n")
        new = {"by": "Ben", "reason": "Fast.", "date": "2026-01-03"}
        after = put(text, "rulings/test.all_pass", new)
        assert yaml.safe_load(after) == {"rulings": {"test.all_pass": new}}
        assert "#" not in after


class TestLineEnds:
    @pytest.mark.parametrize("text", [TEXT, BLOCK, LINES])
    def test_crlf_stays(self, text):
        """BUG_148, the first symptom."""
        windows = text.replace("\n", "\r\n")
        for change in (Put(("a",), ["one", "four"]), Put(("n", "m"), [1]), TakeOut(("a",)),
                       Put(("session",), {"push": True}), Put(("enforcement", "profile"), "x")):
            plain, after = edited(text, [change]), edited(windows, [change])
            assert after == plain.replace("\n", "\r\n")

    def test_no_newline_at_the_end_stays(self):
        assert put("a: 1", "a", 2) == "a: 2"
        assert put("a: 1", "b", 2) == "a: 1\nb: 2"
        assert put("a: 1\r\nb: 1", "c", 2) == "a: 1\r\nb: 1\r\nc: 2"
        assert put("a:\n  - x", "a", ["x", "y"]) == "a:\n  - x\n  - y"
        assert put("a:\n  - x\n  - y", "a", ["x"]) == "a:\n  - x"
        assert out("a: 1\nb: 2", "b") == "a: 1"
        assert put("a: |\n  x", "a", 2) == "a: 2"

    def test_mixed_ends_stay_as_they_are(self):
        assert put("a: 1\r\nb: 2\nc: 3\r\n", "b", 5) == "a: 1\r\nb: 5\nc: 3\r\n"

    def test_letters_beyond_the_plain_ones(self):
        text = "\ufeffname: Büro 🏠  # 🏠\nb: 1\n"
        assert put(text, "b", 2) == text.replace("b: 1", "b: 2")


class TestAnchors:
    TEXT = "base: &b\n  x: 1\nuses: *b\nmore:\n  <<: *b\n  y: 2\nword: &w hello\nsame: *w\n"

    def test_beside_them(self):
        assert put(self.TEXT, "more/y", 3) == self.TEXT.replace("y: 2", "y: 3")

    def test_a_value_that_is_another_one_is_put_apart(self):
        assert put(self.TEXT, "same", "bye") == self.TEXT.replace("same: *w", "same: bye")
        assert put(self.TEXT, "uses", {"x": 2}) == self.TEXT.replace("uses: *b", "uses:\n  x: 2")

    def test_a_key_that_comes_from_another_is_set_beside_it(self):
        assert put(self.TEXT, "more/x", 9) == self.TEXT.replace("  y: 2\n", "  y: 2\n  x: 9\n")

    @pytest.mark.parametrize("dotted", ["base/x", "word", "uses/x", "base"])
    def test_what_others_use_is_not_changed_behind_their_back(self, dotted):
        with pytest.raises(NotInPlace, match="used in more than one place"):
            put(self.TEXT, dotted, 5)

    def test_nor_taken_from_them(self):
        with pytest.raises(NotInPlace, match="used in more than one place"):
            out(self.TEXT, "base")
        with pytest.raises(NotInPlace, match="used in more than one place"):
            out(self.TEXT, "more/x")
        with pytest.raises(NotInPlace, match="used in more than one place"):
            out(self.TEXT, "uses/x")


class TestRefusing:
    @pytest.mark.parametrize("text, dotted, said", [
        ("a: [1\n", "a", "cannot be read"),
        ("- 1\n", "a", "does not hold settings"),
        ("word\n", "a", "does not hold settings"),
        ("a: 1\n---\nb: 1\n", "a", "cannot be read"),
        ("a: {b: 1}\n", "a/b", "written on one line"),
        ("a: {b: 1}\n", "a/c", "written on one line"),
        ("{a: 1}\n", "a", "written on one line"),
        ("a: word\n", "a/b", "holds a value of its own"),
        ("a: [1]\n", "a/b", "holds a value of its own"),
        ("a: 1\na: 2\n", "a", "written twice"),
        ("a:\n  b: 1\na:\n  c: 2\n", "a/b", "written twice"),
        ("? a\n: 1\n", "a", "in a way"),
        ("a: !thing 1\n", "b", "cannot be read"),
        ("off: 1\n", "off", "not read back"),
        # A line after it would give the text before it one more line end.
        ("a: |\n  x", "b", "not read back"),
    ])
    def test_it_says_why(self, text, dotted, said):
        with pytest.raises(NotInPlace, match=said):
            put(text, dotted, 5)

    def test_taking_a_part_out_of_one_line(self):
        with pytest.raises(NotInPlace, match="written on one line"):
            out("a: {b: 1, c: 2}\n", "a/b")

    def test_a_mapping_on_one_line_can_go_or_change_whole(self):
        assert put("a: {b: 1}  # why\n", "a", {"b": 2}) == "a:  # why\n  b: 2\n"
        assert put("a: {b: 1}  # why\n", "a", {"b": 1}) == "a: {b: 1}  # why\n"
        assert out("a: {b: 1}\nz: 1\n", "a") == "z: 1\n"

    def test_a_value_no_file_can_hold(self):
        with pytest.raises(NotInPlace, match="cannot be written"):
            put("a: 1\n", "a", object())

    def test_a_reason_is_in_plain_words(self):
        for text, dotted in (("a: {b: 1}\n", "a/b"), ("a: 1\na: 2\n", "a")):
            with pytest.raises(NotInPlace) as refused:
                put(text, dotted, 5)
            assert "Mac" in str(refused.value) and str(refused.value).endswith(".")


class TestSeveralAtOnce:
    def test_each_on_what_the_one_before_left(self):
        after = edited(TEXT, [
            Put(("enforcement", "rules", "test.all_pass"), "warn"),
            Put(("enforcement", "rulings", "test.all_pass"), {"by": "Ann"}),
            TakeOut(("session", "push")),
        ])
        assert yaml.safe_load(after)["enforcement"]["rulings"] == {"test.all_pass": {"by": "Ann"}}
        assert "session: {}\n" in after

    def test_nothing_to_do(self):
        assert edited(TEXT, []) == TEXT


class TestThisRepositorysOwnFile:
    """The file with the most comments there is to lose."""

    text = OWN.read_bytes().decode("utf-8")

    @staticmethod
    def leaves(node, way=()):
        for key, value in node.items():
            yield (*way, key), value
            if isinstance(value, dict):
                yield from TestThisRepositorysOwnFile.leaves(value, (*way, key))

    def test_every_key_can_be_changed_and_no_other_line_moves(self):
        for way, value in self.leaves(yaml.safe_load(self.text)):
            if isinstance(value, (dict, list)):
                continue
            gone, new = changed(self.text, edited(self.text, [Put(way, "another word")]))
            # A value folded over several lines goes whole.
            assert len(new) == 1 and (len(gone) == 1 or ">-" in gone[0]), way
            assert new[0].partition("#")[2] == gone[0].partition("#")[2], way

    def test_every_key_can_be_taken_out_and_nothing_is_added(self):
        for way, _ in self.leaves(yaml.safe_load(self.text)):
            gone, new = changed(self.text, edited(self.text, [TakeOut(way)]))
            assert gone and all(line.rstrip().endswith("{}") or "{}  #" in line for line in new), way

    def test_every_list_can_grow_and_shrink(self):
        for way, value in self.leaves(yaml.safe_load(self.text)):
            if not isinstance(value, list):
                continue
            gone, new = changed(self.text, edited(self.text, [Put(way, [*value, "one more"])]))
            assert len(gone) <= 1 and len(new) == 1, way
            _, new = changed(self.text, edited(self.text, [Put(way, value[1:])]))
            assert len(new) <= 1, way

    def test_a_key_it_does_not_have_at_every_depth(self):
        for way, value in self.leaves(yaml.safe_load(self.text)):
            if isinstance(value, dict):
                gone, new = changed(self.text, edited(self.text, [Put((*way, "brand_new"), 1)]))
                assert (gone, len(new)) == ([], 1), way
