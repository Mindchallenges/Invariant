"""ADR-045 increment 8: ``invariant ask`` with the engine behind it.

The plug-in ``cli/commands/ask`` over the real use case and the real store,
handed its ports as the composition root hands them (DEC_ADR_045_I8). No page
is there: a window alone asks, answers and reads. What the plug-in does by
itself is tested in its own folder (``tests/test_ask_plugin.py``).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace

import pytest
import yaml
from test_questiondraft import BILLING, parts, png
from test_questions_steps import Window

from invariant.cli.commands import ask
from invariant.core import questions as q
from invariant.core.dialogs import Dialogs
from invariant.core.errors import InvariantError
from invariant.core.questiondraft import entries
from invariant.core.questions import QuestionSettings
from invariant.core.questionstore import QuestionStore
from invariant.domains.questions import PairedDevice, Questions, TypedInWindow

#: A host with no question tool of its own.
NO_DIALOG = Dialogs("", (), (), False)


def emit(args, payload, text="") -> int:
    print(json.dumps(payload, default=str) if getattr(args, "json", False) else text)
    return 0


class Desk:
    """What ``cli/question_desk`` puts together."""

    def __init__(self, tmp_path) -> None:
        self.folder = tmp_path / "work"
        (self.folder / "shots").mkdir(parents=True)
        (self.folder / "shots" / "small.png").write_bytes(png())
        (self.folder / "notes.md").write_text("What was tried\n", encoding="utf-8")
        self.store = QuestionStore(tmp_path / "home" / "questions")
        self.window, self.now, self.slept = Window(), 1000.0, 0
        self.settings, self.page, self.where = QuestionSettings(), True, "both"
        self.on_sleep = lambda: None
        self.steps = Questions(
            self.store, scan=lambda _text: [], settings=lambda _project: self.settings,
            audit=lambda _line: None, clock=lambda: self.now, sleep=self._sleep,
            witnesses={"window": TypedInWindow(self.window),
                       "oracle": PairedDevice(lambda _device: True)})

    def _sleep(self, seconds):
        self.now += seconds
        self.slept += 1
        self.on_sleep()

    def ports(self) -> ask.Ports:
        return ask.Ports(
            steps=self.steps, asker=lambda: BILLING, get=self.store.get,
            dialogs=lambda _questions: NO_DIALOG, again=lambda one: ((one,), ()),
            every=lambda: self.store.shelf().questions, entries=entries,
            form=lambda one: q.short(one, where=self.where) if self.page else q.whole(
                one, lambda sha: str(self.store.file_path(one.id, sha))),
            whole=lambda one: q.whole(one, lambda sha: str(self.store.file_path(one.id, sha))),
            page=lambda name, section: f"{name} {section}".encode(),
            path_of=lambda one, sha: str(self.store.file_path(one, sha)), where=q.ANSWERED_WHERE,
            emit=emit)

    def run(self, *argv) -> int:
        parser = argparse.ArgumentParser()
        parser.add_argument("--json", action="store_true")
        ask.add_arguments(parser)
        return ask.ask_command(parser.parse_args([str(one) for one in argv]), self.ports())

    def write(self, *raws, name="ask.yaml"):
        path = self.folder / name
        path.write_text(yaml.safe_dump({"questions": list(raws) or [parts()]}), encoding="utf-8")
        return path

    def filed(self) -> q.Question:
        self.now += 0.001                              # each a moment after the last
        assert self.run("file", self.write()) == 0
        return self.store.shelf().questions[-1]


@pytest.fixture
def desk(tmp_path):
    return Desk(tmp_path)


def test_filing_prints_the_id_and_the_short_form(desk, capsys):
    made = desk.filed()
    out = capsys.readouterr().out
    assert made.id in out and "1. Smaller (recommended)" in out and "whole in Oracle" in out
    assert f"invariant ask wait {made.id}" in out
    assert desk.store.file(made.id, made.attached[0].file) == ("png", png())
    assert desk.store.file(made.id, made.attached[2].file) == (
        "text", b"architecture/panel Tokens")


def test_with_no_page_the_window_shows_it_whole(desk, capsys):
    desk.page = False
    made = desk.filed()
    out = capsys.readouterr().out
    for words in (made.about, made.why_now, made.choices[1].leads_to, made.recommends.why,
                  f"{made.attached[0].file}.png"):
        assert words in out


def test_several_are_shown_one_after_the_other(desk, capsys):
    assert desk.run("--json", "file", desk.write(parts(), parts(question="In which colour?"))) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [one["place"] for one in payload["questions"]] == ["1 of 2", "2 of 2"]
    assert all(one["id"] and one["shown"] for one in payload["questions"])


def test_a_refusal_names_what_is_missing_and_files_nothing(desk, capsys):
    raw = parts(why_now=None, attached=[
        {"name": "small", "file": "../gone.png", "caption": "Smaller"}])
    with pytest.raises(InvariantError) as refused:
        desk.run("file", desk.write(raw))
    assert refused.value.exit_code == 1
    assert "why_now is empty" in str(refused.value) and "cannot be read" in str(refused.value)
    assert desk.store.shelf().questions == ()


def test_shown_with_a_mark_it_says_so(desk, capsys):
    desk.settings = QuestionSettings(incomplete="mark")
    assert desk.run("file", desk.write(parts(about=None))) == 0
    assert "shown as not complete: about is empty" in capsys.readouterr().out


@pytest.mark.parametrize("content", ["questions: [", "- a\n", "", "\x00"])
def test_a_file_that_is_no_list_of_questions_is_said_to_be_so(desk, capsys, content):
    path = desk.folder / "bad.yaml"
    path.write_text(content, encoding="utf-8")
    try:
        status = desk.run("file", path)
    except InvariantError as exc:
        status = exc.exit_code
    assert status == 2 and desk.store.shelf().questions == ()
    assert desk.run("file", desk.folder / "gone.yaml") == 2
    assert "cannot be read" in capsys.readouterr().out


def test_waiting_in_vain_says_so_and_exits_one(desk, capsys):
    made = desk.filed()
    capsys.readouterr()
    assert desk.run("wait", made.id, "--minutes", "0.1") == 1
    assert "not answered yet" in capsys.readouterr().out and desk.slept == 6
    assert desk.run("wait", made.id) == 1
    assert desk.slept == 606


def test_waiting_prints_the_answer_and_printing_reads_it(desk, capsys):
    made = desk.filed()
    photo = desk.steps.attach(made.id, png(3, 3), channel="oracle", evidence="A phone")
    drawn = desk.steps.attach(made.id, png(4, 4), channel="oracle", evidence="A phone",
                              over=made.attached[0].file)
    desk.on_sleep = lambda: desk.slept == 2 and desk.steps.answer(
        made.id, choices=(2,), words="But in grey.", files=(photo.file, drawn.file),
        channel="oracle", evidence="A phone")
    capsys.readouterr()
    assert desk.run("wait", made.id) == 0
    out = capsys.readouterr().out
    for words in ("Answered in Oracle", "2. As large as the others", "But in grey.",
                  "a photo: ", f"{photo.file}.png", "a drawing on “Finished tasks drawn smaller”",
                  "needs your user's signature"):
        assert words in out
    assert desk.store.get(made.id).state == q.READ
    assert desk.run("--json", "wait", made.id) == 0
    (news,) = json.loads(capsys.readouterr().out)["news"]
    assert news["answer"]["choices"] == [2] and news["asked"] == []


def test_an_answer_that_could_not_be_printed_is_not_read(desk, monkeypatch):
    made = desk.filed()
    desk.steps.answer(made.id, choices=(1,), channel="oracle", evidence="A phone")

    class Gone:
        def write(self, _text):
            return 0

        def flush(self):
            raise BrokenPipeError

    monkeypatch.setattr(sys, "stdout", Gone())
    with pytest.raises(BrokenPipeError):
        desk.run("wait", made.id)
    assert desk.store.get(made.id).state == q.ANSWERED


def test_asked_back_the_agent_replies_and_waits_again(desk, capsys):
    made = desk.filed()
    desk.steps.ask_back(made.id, "Why smaller?", channel="oracle", evidence="A phone")
    capsys.readouterr()
    assert desk.run("wait", made.id) == 0
    out = capsys.readouterr().out
    assert "Why smaller?" in out and f"invariant ask reply {made.id} --file" in out
    path = desk.folder / "reply.yaml"
    path.write_text(yaml.safe_dump({"words": "More of them fit.", "attached": [
        {"name": "n", "file": "notes.md", "caption": "What was tried first"}]}), encoding="utf-8")
    assert desk.run("reply", made.id, "--file", path) == 0
    kept = desk.store.get(made.id)
    assert kept.talk[-1].words == "More of them fit." and len(kept.attached) == 4
    path.write_text("Just words", encoding="utf-8")
    assert desk.run("reply", made.id, "--file", path) == 2


def test_what_was_typed_in_the_window_is_handed_in_and_read_at_once(desk, capsys):
    made = desk.filed()
    desk.window.typed["window-1", "the small ones"] = 1001.0
    assert desk.run("answered", made.id, "--choice", 1, "--words", "the small ones") == 0
    assert "Answered at the Mac" in capsys.readouterr().out
    kept = desk.store.get(made.id)
    assert kept.state == q.READ and kept.answer.words == "the small ones"


def test_words_nobody_typed_are_refused(desk):
    made = desk.filed()
    with pytest.raises(InvariantError, match="not typed in this conversation"):
        desk.run("answered", made.id, "--choice", 1, "--words", "yes")
    assert desk.store.get(made.id).answers == ()


def test_answered_elsewhere_first_the_window_is_told_what_stands(desk, capsys):
    made = desk.filed()
    desk.steps.answer(made.id, choices=(1,), channel="oracle", evidence="A phone")
    desk.window.typed["window-1", "the large ones"] = 1001.0
    capsys.readouterr()
    assert desk.run("answered", made.id, "--choice", 2, "--words", "the large ones") == 1
    out = capsys.readouterr().out
    assert "was answered already" in out and "Answered in Oracle" in out and "1. Smaller" in out
    assert desk.store.get(made.id).state == q.READ


def test_taking_back_needs_a_reason(desk, capsys):
    made = desk.filed()
    with pytest.raises(SystemExit):
        desk.run("withdraw", made.id)
    assert desk.run("withdraw", made.id, "--reason", "It is settled.") == 0
    assert desk.store.get(made.id).state == q.TAKEN_BACK
    assert desk.run("wait", made.id) == 0
    assert "taken back: It is settled." in capsys.readouterr().out


def test_the_list_holds_what_somebody_still_has_to_do_with(desk, capsys):
    capsys.readouterr()
    assert desk.run("list") == 0
    assert "No question is open." in capsys.readouterr().out
    made, other = desk.filed(), desk.filed()
    desk.steps.withdraw(other.id, "It is settled.", session="s-1")
    capsys.readouterr()
    assert desk.run("list") == 0
    out = capsys.readouterr().out
    assert made.id in out and other.id not in out and "Billing" in out and "open" in out


def test_showing_reads_no_answer(desk, capsys):
    made = desk.filed()
    desk.steps.ask_back(made.id, "Why smaller?", channel="oracle", evidence="A phone")
    desk.steps.answer(made.id, choices=(1,), words="In grey.", channel="oracle",
                      evidence="A phone")
    capsys.readouterr()
    assert desk.run("show", made.id) == 0
    out = capsys.readouterr().out
    assert made.about in out and "Why smaller?" in out and "In grey." not in out
    assert "is answered" in out and desk.store.get(made.id).state == q.ANSWERED
    assert desk.run("--json", "show", made.id) == 0
    assert "In grey." not in capsys.readouterr().out
    desk.run("wait", made.id)
    capsys.readouterr()
    assert desk.run("show", made.id) == 0
    assert "In grey." in capsys.readouterr().out


def test_an_open_question_is_answered_in_words(desk, capsys):
    raw = parts(choices=None, attached=None, open={"helps": "A name.", "example": "Line map"},
                recommends={"answer": "Line map", "why": "It says what it shows."})
    desk.run("file", desk.write(raw))
    made = desk.store.shelf().questions[0]
    desk.steps.answer(made.id, words="Timeline", channel="oracle", evidence="A phone")
    capsys.readouterr()
    assert desk.run("wait", made.id) == 0
    assert "In their words: Timeline" in capsys.readouterr().out
    assert replace(made, answers=()) == made
