"""One kind of apostrophe and of quotation marks in what the new app shows: the
typographic ones, ’ and “ ”, in the engine's sentences and in the app's own.

Asked of the source, as ``app_words`` asks for the old words: whatever has the
form of a sentence. What a program reads (a policy, a query) stands in a module
that is left out here, or is named below.
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path

import pytest
import yaml
from app_words import in_the_source_of

from invariant.oracle import actionroutes, deedwords

ROOT = Path(__file__).resolve().parents[1]
#: Every module that words something for the app.
MODULES = (
    "oracle.actionroutes", "oracle.appapi", "oracle.conversations", "oracle.deeds",
    "oracle.deedwords", "oracle.linecards", "oracle.linehalts", "oracle.lineroutes",
    "oracle.lines", "oracle.linescreens", "oracle.linewords", "oracle.lostwords",
    "oracle.questions", "oracle.questionstep", "oracle.reads", "oracle.routes",
    "oracle.sessionreads", "oracle.settings", "oracle.slots", "oracle.speech", "oracle.stopkinds",
    "oracle.stopsheet", "oracle.talkwords", "oracle.titles", "oracle.budget",
    "oracle.inspections", "oracle.leftovers",
    "oracle.hostcards", "oracle.stepwords", "oracle.taskcards", "oracle.tasks",
    "oracle.taskscreen", "oracle.taskwords",
    "oracle.documents.addresses", "oracle.documents.builds", "oracle.documents.compare",
    "oracle.documents.kept", "oracle.documents.looked", "oracle.documents.making",
    "oracle.documents.needs", "oracle.documents.notebook", "oracle.documents.notes",
    "oracle.documents.pages", "oracle.documents.reading",
    "oracle.documents.routes", "oracle.documents.running", "oracle.documents.said",
    "oracle.documents.sources", "oracle.documents.tasks", "oracle.documents.tree",
    "oracle.documents.why",
    "oracle.documents.words", "core.needviews", "core.plainwords", "core.settings",
    "core.settings_values", "core.settings_words", "domains.settings", "domains.settingplaces",
    "domains.settingread", "domains.settingsigned",
)
#: An apostrophe at a letter, or a straight quotation mark.
STRAIGHT = re.compile(r"\w'|'\w|\"")


@pytest.mark.parametrize("name", MODULES)
def test_a_sentence_of_the_engine(name):
    module = importlib.import_module(f"invariant.{name}")
    # How a line of today's page ends, which is looked for and never shown.
    assert [text for text in in_the_source_of(module)
            if STRAIGHT.search(text) and not text.startswith(" › ")] == []


def _said(value: object) -> list[str]:
    """Every text under a key a person reads, however deep."""
    if isinstance(value, list):
        return [text for one in value for text in _said(one)]
    if not isinstance(value, dict):
        return []
    return [text for key, one in value.items() for text in (
        [one] if key in ("name", "says", "title", "unit") and isinstance(one, str)
        else _said(one))]


def test_a_settings_name_and_sentence():
    catalogue = ROOT / "src/invariant/data/settings/catalogue.yaml"
    said = _said(yaml.safe_load(catalogue.read_text(encoding="utf-8")))
    assert len(said) > 100
    assert [text for text in said if STRAIGHT.search(text)] == []


#: A text in the app's source: in marks of any kind, or between two elements.
TEXTS = re.compile(r'"(?:[^"\\\n]|\\.)*"|`(?:[^`\\]|\\.)*`|>[^<>{}=;]+<')
COMMENTS = re.compile(r"/\*.*?\*/|(?<![:\"'`])//[^\n]*", re.DOTALL)


def test_a_sentence_of_the_app():
    found = {}
    for path in sorted((ROOT / "oracle-app/src").rglob("*.ts*")):
        inside = path.relative_to(ROOT / "oracle-app/src")
        if ".test." in path.name or {"tests", "generated"} & set(inside.parts):
            continue
        source = COMMENTS.sub("", path.read_text(encoding="utf-8"))
        said = [t for t in TEXTS.findall(source)
                if re.search(r"[a-z]'[a-z]|\w\\\"|\\\"\w|\w' ", t[1:-1])]
        if said:
            found[str(inside)] = said
    assert found == {}


def test_what_todays_page_words_for_the_app():
    """That page keeps its own marks, and the app shows a few of its sentences."""
    asked = {"title": "Close it?", "sentence": "The task's window \"one\" closes.",
             "button": "Don't wait", "command": "say 'x'", "place": ""}
    shown = actionroutes.confirm("k", {"nonce": "n", "words": asked, "expires_in": 1}, 0.0)
    assert shown.sentence == "The task’s window “one” closes." and shown.run == "Don’t wait"
    assert shown.technical[0].value == "say 'x'"
    assert actionroutes.refusal({"error": "It isn't there any more."}) == (
        "It isn’t there any more.")
    assert deedwords.typeset("“a” and 'b'") == "“a” and “b”"
