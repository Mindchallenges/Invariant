"""``core/yamlread``: what a YAML text says, the same as ``yaml.safe_load`` says it (DEC_ADR_050_D8).

The slow parser is the measure of everything here: the value, or the error with its words and its
place. The texts are of the kinds the two parsers were held beside each other over when the guard was
made, a smaller set of each.
"""

from __future__ import annotations

import itertools
import math
import random
from pathlib import Path

import pytest
import yaml

from invariant.core import yamlread
from invariant.core.manifest import DATA_DIR

needs_fast = pytest.mark.skipif(not yamlread.FAST, reason="PyYAML has no libyaml here")

#: What texts are made of: every indicator, what makes a line, and a few whole forms.
PIECES = ["a", "1", " ", "\n", "-", ":", "?", "#", "[", "]", "{", "}", ",", '"', "'", "|", ">", "&",
          "*", "!", "%", "\\", "---", "...", "<<", "~", "é", "@", "\n  "]
MORE = [*PIECES, "\t", "\r", "\u0085", "\u2028", "\ufeff", "- ", ": ", "a: ", "\na: ", "? ", "*a", "&a ",
        "!!str ", "! ", "<<: ", "|-\n", ">+\n", "|2\n", ">-\n  a\n  b\n", "''", "[a, b]", "{a: b}",
        "b?", "?b", "null", "1:30", "2020-01-01", "0x1f", ".inf", "\\x41", "# c", "\n    "]
#: Tags and merges, whose errors are thrown away with what they stand on.
TAGS = ["<<: ", "<<", ": ", "{", "}", "[", "]", ", ", "a: 1", "{a: 1}", "\n", "\n  ", "- ", "&x ", "*x", "=: ",
        "!", "!=", "!=!", "!=!x", "!=a!b", "!!", "!!str", "!!map", "!!null", "!<", ">", "!%41", "!x!y", "!=%zz",
        "!,", "?", " ", " ", " ", "a", "'!'", "'", "\""]
#: What the first guard let the fast parser read (the inspection of the increment).
MISSED = ["<<: !=! {a: 1}\n", "<<: !=!x\n  a: 1\n", "<<: [!=a!b {a: 1}]", "rules:\n  <<: !=!\n    a: 1\n",
          "{<<: !=!x {a: 1}}", "- <<: !=! {a: 1}\n  b: 2\n"]


def said(read, text):
    """What ``read`` makes of ``text``: a value, or the kind of error with its words."""
    try:
        return "value", read(text)
    except Exception as exc:  # noqa: BLE001 - whatever it is, it has to be the same
        return type(exc), str(exc)


def same(a, b, met=None) -> bool:
    """Equal in kind, order and value, and shared in the same places."""
    met = {} if met is None else met
    if type(a) is not type(b):
        return False
    if isinstance(a, (dict, list, tuple, set)):
        if id(a) in met or id(b) in met:
            return met.get(id(a)) == id(b) and met.get(id(b)) == id(a)
        met[id(a)], met[id(b)] = id(b), id(a)
        if len(a) != len(b):
            return False
        if isinstance(a, dict):
            return all(same(x, y, met) and same(a[x], b[y], met) for x, y in zip(a, b, strict=True))
        return a == b if isinstance(a, set) else all(
            same(x, y, met) for x, y in zip(a, b, strict=True))
    if isinstance(a, float):
        return a == b or (math.isnan(a) and math.isnan(b))
    return a == b


def apart(texts) -> list:
    """Those of ``texts`` that are read otherwise."""
    found = []
    for text in texts:
        slow, ours = said(yaml.safe_load, text), said(yamlread.safe_load, text)
        if slow[0] != ours[0] or not same(slow[1], ours[1]):
            found.append((text, slow, ours))
    return found


class TestTheSame:
    def test_every_text_of_three_pieces(self):
        assert apart(map("".join, itertools.product(PIECES, repeat=3))) == []

    def test_random_texts_of_many_pieces(self):
        chance = random.Random(50)
        assert apart("".join(chance.choices(MORE, k=chance.randint(4, 40)))
                     for _ in range(8000)) == []

    def test_tags_below_a_merge(self):
        for text in MISSED:
            assert said(yaml.safe_load, text)[0] is not dict and said(yaml.safe_load, text)[0] != "value"
        chance = random.Random(51)
        assert apart([*MISSED, *("".join(chance.choices(TAGS, k=chance.randint(2, 9)))
                                 for _ in range(8000))]) == []

    def test_an_exclamation_mark_that_begins_nothing_is_the_fast_ones(self, monkeypatch):
        assert apart(["a: b!=c", "a: it works!", "a: 'x!'", "a: b != c", "a: !=c"]) == []

    def test_every_character(self):
        borders = [*range(0x300), 0x1680, *range(0x2000, 0x2070), 0x3000, 0xD7FF, 0xD800, 0xE000,
                   *range(0xFEFE, 0xFF01), 0xFFFD, 0xFFFE, 0x10000, 0x1F600, 0x10FFFF]
        forms = ('"a%sb"', "a%sb: 1", "%sa: 1", "- |\n a%s\n b", "[%s]", '"\\%s"', "a: %s\nb: 1")
        assert apart(form % chr(one) for one in borders for form in forms) == []

    def test_keys_as_long_as_a_key_may_be(self):
        forms = ("{0}: 1", "'{0}': 1", "- {0}: 1", "[{0}: 1]", "[{0}]: 1", "x: 1\n{0} b: 2",
                 "{{a: {0}}}: 1", "{0}\n: 1", '"{0}" : 1')
        assert apart(form.format(piece * size) for size in range(1018, 1029)
                     for piece in ("a", "é") for form in forms) == []

    def test_nesting(self):
        deep = [1, 2, 48, 49, 50, 51, 52, 90, 3000]
        assert apart(
            [o * n + "1" + c * n for n in deep for o, c in (("[", "]"), ("{a: ", "}"), ("- ", ""))]
            + ["".join(" " * i + "a:\n" for i in range(n)) for n in deep[:-1]]) == []

    def test_what_comes_after_the_parsing(self):
        assert apart([
            "2001-99-99", "9" * 5000, "{[a]: 1}", "{{a: 1}: 1}", "{a: 1, a: 2}", "&a [*a]", "&a {b: *a}",
            "[&a 1, &a 2]", "*a", "a: &x {b: 1}\nc: {<<: *x, d: 2}", "{<<: [{a: 1}, {a: 2}]}", "{<<: 1}",
            "!!python/object:os.system x", "!!int 'x'", "!!binary aGk=", "!!set {a, b}", "!!omap [a: 1]",
            "2001-12-14t21:59:43.10-05:00", "190:20:30.15", "", "\n", "# only this", "a\n--- b"]) == []

    def test_the_files_that_are_shipped_and_every_line_of_them_changed(self):
        texts = [path.read_text("utf-8") for path in sorted(Path(DATA_DIR).rglob("*.yaml"))]
        assert texts
        chance, lines = random.Random(7), [line for text in texts for line in text.split("\n")]
        changed = []
        for _ in range(1500):
            at = chance.randrange(len(lines))
            text = "\n".join(lines[at:at + chance.randint(1, 12)])
            for _ in range(chance.randint(1, 4)):
                cut = chance.randint(0, len(text))
                text = text[:cut] + chance.choice(MORE) + text[cut + chance.choice((0, 1)):]
            changed.append(text)
        assert apart([*texts, *changed]) == []

    @pytest.mark.parametrize("given", [None, 7, b"a: 1", b"\xff\xfe"])
    def test_what_is_no_text(self, given):
        assert said(yamlread.safe_load, given) == said(yaml.safe_load, given)

    def test_a_file_is_read_as_the_slow_parser_reads_one(self, tmp_path):
        (tmp_path / "a.yaml").write_text("a: [1, 2]\n")
        with (tmp_path / "a.yaml").open() as handle:
            assert yamlread.safe_load(handle) == {"a": [1, 2]}

    def test_an_error_has_its_place(self):
        with pytest.raises(yaml.YAMLError) as found:
            yamlread.safe_load("a: 1\nb: [1, 2\nc: 3\n")
        assert found.value.problem_mark.line == 2
        assert str(found.value) == said(yaml.safe_load, "a: 1\nb: [1, 2\nc: 3\n")[1]


@needs_fast
class TestTheFastOne:
    """That it is used at all, and that each form the guard names is one it reads otherwise."""

    def test_an_ordinary_settings_file_never_meets_the_slow_one(self, monkeypatch):
        monkeypatch.setattr(yaml, "safe_load", lambda text: pytest.fail(f"slow: {text[:40]!r}"))
        assert yamlread.safe_load("fresh: {a: [1, 'two']}\nb: |\n  long\n  text\n") == {
            "fresh": {"a": [1, "two"]}, "b": "long\ntext\n"}

    @pytest.mark.parametrize("text", ["a: b\t\n", "[?]]", "[c? x]", "[! ]", "a: >#\n b\n", "\ufeff\ufeffa", MISSED[0]])
    def test_what_it_alone_would_read_otherwise(self, text):
        slow, fast = said(yaml.safe_load, text), said(
            lambda one: yaml.load(one, Loader=yaml.CSafeLoader), text)
        assert slow[0] != fast[0] or not same(slow[1], fast[1])
        assert apart([text]) == []

    def test_without_libyaml_the_slow_one_reads_everything(self, monkeypatch):
        monkeypatch.setattr(yamlread, "FAST", False)
        monkeypatch.setattr(yamlread, "_KEPT", yamlread._keeper())
        slow, read = yaml.safe_load, []
        monkeypatch.setattr(yaml, "safe_load", lambda text: read.append(text) or slow(text))
        assert yamlread.safe_load("a: 1") == {"a": 1}
        assert read == ["a: 1"]


class TestReadBefore:
    def test_a_text_is_parsed_once(self, monkeypatch):
        monkeypatch.setattr(yamlread, "_KEPT", yamlread._keeper())
        monkeypatch.setattr(yamlread, "FAST", False)
        slow, read = yaml.safe_load, []
        monkeypatch.setattr(yaml, "safe_load", lambda text: read.append(text) or slow(text))
        first = yamlread.safe_load("a: {b: [1]}")
        first["a"]["b"].append("mine")
        assert yamlread.safe_load("a: {b: [1]}") == {"a": {"b": [1]}}
        assert len(read) == 1

    def test_an_error_is_said_each_time(self):
        for _ in range(2):
            with pytest.raises(yaml.YAMLError, match="mapping values are not allowed"):
                yamlread.safe_load("a: b: c")
