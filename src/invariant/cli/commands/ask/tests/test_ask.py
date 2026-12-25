"""``invariant ask`` by itself: its verbs, their arguments, what each prints and
exits with, and how a question's files are read (ADR-045 D18, I8).

The plug-in is asked through its ``Ports``, each a small fake that keeps what
it was given; nothing else of invariant is imported here, as nowhere in the
plug-in (ADR-033). With the engine behind it: ``tests/test_ask_command.py``.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace as Value

import pytest

from .. import FolderSources, Ports, add_arguments, ask_command

ID, OTHER = "0123456789ab", "ba9876543210"


class Given(Value):
    """An answer: the one value of these a verb asks for its whole."""

    def to_dict(self) -> dict:
        return dict(vars(self))


def answer(**fields) -> Given:
    return Given(**{"channel": "oracle", "choices": (), "words": "", "files": (), **fields})


def question(**fields) -> Given:
    made = {
        "id": ID, "question": "How should it be drawn?", "place": "", "project_name": "Billing",
        "session": "s-1", "state": "open", "lacks": (), "reason": "", "talk": (), "uploads": (),
        "choices": (Value(title="Smaller", signature=False), Value(title="Larger", signature=True)),
        "attached": (Value(file="small", caption="Drawn smaller"),), "answers": (), **fields}
    return Given(**made, answer=made["answers"][-1] if made["answers"] else None)


def news(one, asked=()) -> Value:
    return Value(question=one, answered=one.answer is not None,
                 asked=tuple(Value(words=words) for words in asked))


class Steps:
    """The use case: answers what a test puts in, and keeps each call."""

    def __init__(self) -> None:
        self.calls, self.brings, self.counted = [], (), True
        self.filed = Value(questions=(question(),), notes=())

    def file(self, raws, asker, sources):
        self.calls.append(("file", raws, asker.session, sources.file("notes.md", 99)))
        return self.filed

    def wait(self, ids, *, seconds):
        self.calls.append(("wait", list(ids), seconds))
        return self.brings

    def read(self, brought):
        self.calls.append(("read", [one.question.id for one in brought]))

    def reply(self, one, more, sources, *, session):
        self.calls.append(("reply", one, more, session))
        return question(id=one)

    def answer(self, one, *, choices, words, channel):
        self.calls.append(("answer", one, choices, words, channel))
        return Value(counted=self.counted)

    def withdraw(self, one, reason, *, session):
        self.calls.append(("withdraw", one, reason, session))
        return question(id=one, state="taken_back")


class Desk:
    def __init__(self, folder: Path) -> None:
        self.folder, self.steps, self.held = folder, Steps(), []
        self.dialogs = Value(tool="AskTheUser", calls=(), asks=(), after_the_form=False)
        self.again = None
        (folder / "notes.md").write_text("What was tried\n", encoding="utf-8")

    def _emit(self, args, payload, text) -> int:
        print(json.dumps(payload) if args.json else text)
        return 0

    def run(self, *argv) -> int:
        parser = argparse.ArgumentParser()
        parser.add_argument("--json", action="store_true")
        add_arguments(parser)
        return ask_command(parser.parse_args([str(one) for one in argv]), Ports(
            steps=self.steps, asker=lambda: Value(session="s-1"),
            get=lambda one: next(q for q in self.held if q.id == one), every=lambda: self.held,
            entries=lambda document: document["questions"],
            form=lambda one: f"<{one.question}>", whole=lambda one: f"<<{one.question}>>",
            page=lambda name, section: b"page", path_of=lambda one, sha: f"/kept/{one}/{sha}",
            dialogs=lambda questions: self.dialogs, again=lambda one: self.again or ((one,), ()),
            where={"oracle": "Answered in Oracle", "window": "Answered at the Mac"},
            emit=self._emit))

    def write(self, text, name="ask.yaml") -> Path:
        path = self.folder / name
        path.write_text(text, encoding="utf-8")
        return path


@pytest.fixture
def desk(tmp_path):
    return Desk(tmp_path)


# -- the host's own dialog (BUG_236) ----------------------------------------------------------


CALL = {"questions": [{"question": "How should it be drawn? “Klein”"}]}


def test_filing_says_first_to_open_the_dialog_with_exactly_what_was_filed(desk, capsys):
    desk.dialogs = Value(tool="AskTheUser", calls=(CALL,), asks=(ID,), after_the_form=False)
    path = desk.write("questions: [{question: x}]")
    assert desk.run("file", path) == 0
    out = capsys.readouterr().out
    assert json.dumps(CALL, ensure_ascii=False) in out.splitlines()
    dialog, form = out.index("AskTheUser"), out.index("<How should it be drawn?>")
    assert dialog < form < out.index(f"invariant ask wait {ID}")
    assert desk.run("--json", "file", path) == 0
    assert json.loads(capsys.readouterr().out)["dialogs"] == [CALL]


def test_with_no_page_the_whole_text_is_shown_before_the_dialog(desk, capsys):
    desk.dialogs = Value(tool="AskTheUser", calls=(CALL,), asks=(ID,), after_the_form=True)
    assert desk.run("file", desk.write("questions: [{question: x}]")) == 0
    out = capsys.readouterr().out
    assert out.index("<How should it be drawn?>") < out.index("AskTheUser")


def test_a_question_without_a_dialog_is_named(desk, capsys):
    desk.steps.filed = Value(questions=(question(), question(id=OTHER)), notes=())
    desk.dialogs = Value(tool="AskTheUser", calls=(CALL,), asks=(ID,), after_the_form=False)
    assert desk.run("file", desk.write("questions: [{question: x}]")) == 0
    assert f"no dialog holds {OTHER}" in capsys.readouterr().out


def test_a_reply_prints_the_dialog_for_everything_that_is_still_open(desk, capsys):
    desk.dialogs = Value(tool="AskTheUser", calls=(CALL,), asks=(ID, OTHER), after_the_form=False)
    reply = desk.write("words: Nothing at all.", "reply.yaml")
    desk.again = ((question(), question(id=OTHER)), ())
    assert desk.run("reply", ID, "--file", reply) == 0
    out = capsys.readouterr().out
    assert json.dumps(CALL, ensure_ascii=False) in out and f"invariant ask wait {ID} {OTHER}" in out


def test_and_not_while_the_user_waits_for_another_reply(desk, capsys):
    desk.dialogs = Value(tool="AskTheUser", calls=(CALL,), asks=(ID,), after_the_form=False)
    desk.again = ((question(),), (question(id=OTHER, question="Which colour?"),))
    reply = desk.write("words: Nothing at all.", "reply.yaml")
    assert desk.run("reply", ID, "--file", reply) == 0
    out = capsys.readouterr().out
    assert "AskTheUser" not in out
    assert "Which colour?" in out and f"invariant ask wait {OTHER}" in out


def test_without_a_dialog_nothing_is_said_of_one(desk, capsys):
    assert desk.run("file", desk.write("questions: [{question: x}]")) == 0
    out = capsys.readouterr().out
    assert "dialog" not in out and "AskTheUser" not in out


@pytest.mark.parametrize(("state", "shown"), [("open", True), ("read", False)])
def test_a_question_that_is_open_is_shown_with_its_dialog(desk, capsys, state, shown):
    desk.dialogs = Value(tool="AskTheUser", calls=(CALL,), asks=(ID,), after_the_form=False)
    desk.held = [question(state=state, answers=(answer(words="x"),) if state == "read" else ())]
    assert desk.run("show", ID) == 0
    assert (json.dumps(CALL, ensure_ascii=False) in capsys.readouterr().out) is shown


# -- its verbs --------------------------------------------------------------------------


def test_every_verb_has_its_help_and_none_answers_for_the_user():
    parser = argparse.ArgumentParser()
    add_arguments(parser)
    (group,) = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    assert list(group.choices) == ["file", "wait", "reply", "answered", "withdraw", "list", "show"]
    assert all(one.help for one in group._choices_actions)
    assert "answer" not in group.choices


@pytest.mark.parametrize("argv", [
    (), ("answer", ID), ("file",), ("wait",), ("reply", ID), ("answered", ID),
    ("answered", ID, "--choice", "two", "--words", "x"), ("withdraw", ID), ("show",),
    *(("wait", ID, "--minutes", minutes) for minutes in ("0", "121", "-1", "x", "nan"))])
def test_what_is_missing_or_wrong_on_the_line_is_refused(desk, argv):
    with pytest.raises(SystemExit) as refused:
        desk.run(*argv)
    assert refused.value.code == 2 and desk.steps.calls == []


# -- filing -----------------------------------------------------------------------------


def test_filing_prints_each_as_the_window_shows_it_and_what_to_run_next(desk, capsys):
    desk.steps.filed = Value(
        questions=(question(), question(id=OTHER, question="Which colour?", lacks=(
            {"part": "about", "says": "is empty"},))), notes=("oracle could not be told",))
    assert desk.run("file", desk.write("questions: [{question: x}]")) == 0
    out = capsys.readouterr().out
    for words in (f"Filed as {ID}", "<How should it be drawn?>", f"Filed as {OTHER}",
                  "<Which colour?>", "shown as not complete: about is empty",
                  "note: oracle could not be told", f"invariant ask wait {ID} {OTHER}"):
        assert words in out
    # What it attaches is read from the folder of its own file.
    assert desk.steps.calls == [("file", [{"question": "x"}], "s-1", b"What was tried\n")]


def test_as_a_value_filing_holds_the_same(desk, capsys):
    assert desk.run("--json", "file", desk.write("questions: [{question: x}]")) == 0
    assert json.loads(capsys.readouterr().out) == {"notes": [], "dialogs": [], "questions": [
        {"id": ID, "place": "", "shown": "<How should it be drawn?>", "lacks": []}]}


@pytest.mark.parametrize("text", ["questions: [", "\x00"])
def test_a_file_that_is_no_yaml_or_is_not_there_exits_two(desk, capsys, text):
    assert desk.run("file", desk.write(text)) == 2
    assert desk.run("file", desk.folder / "gone.yaml") == 2
    assert capsys.readouterr().out.count("cannot be read") == 2 and desk.steps.calls == []


# -- waiting ----------------------------------------------------------------------------


def test_waiting_in_vain_exits_one_and_reads_nothing(desk, capsys):
    assert desk.run("wait", ID, OTHER) == 1
    assert desk.run("wait", ID, "--minutes", "0.5") == 1
    assert capsys.readouterr().out == "not answered yet: run it again\n" * 2
    assert desk.steps.calls == [("wait", [ID, OTHER], 600.0), ("wait", [ID], 30.0)]


def test_an_answer_is_printed_whole_and_then_read(desk, capsys):
    sent = (Value(file="photo", over=None), Value(file="drawn", over="small"),
            Value(file="never", over=None))
    one = question(state="answered", uploads=sent, answers=(
        answer(), answer(choices=(2,), words="In grey.", files=("photo", "drawn"))))
    desk.steps.brings = (news(one),)
    assert desk.run("wait", ID) == 0
    out = capsys.readouterr().out
    for words in ("Answered in Oracle:", "2. Larger", "needs your user's signature",
                  "In their words: In grey.", f"a photo: /kept/{ID}/photo",
                  f"a drawing on “Drawn smaller”: /kept/{ID}/drawn", "They changed it"):
        assert words in out
    assert "never" not in out and desk.steps.calls[-1] == ("read", [ID])
    assert desk.run("--json", "wait", ID) == 0
    (said,) = json.loads(capsys.readouterr().out)["news"]
    assert said["answer"]["words"] == "In grey." and said["files"]["photo"] == f"/kept/{ID}/photo"


def test_what_is_asked_back_and_what_was_taken_back_are_told_apart(desk, capsys):
    desk.steps.brings = (news(question(), asked=("Why smaller?",)),
                         news(question(id=OTHER, state="taken_back", reason="It is settled.")))
    assert desk.run("wait", ID, OTHER) == 0
    out = capsys.readouterr().out
    assert "Why smaller?" in out and f"invariant ask reply {ID} --file" in out
    assert "It was taken back: It is settled." in out
    assert desk.steps.calls[-1] == ("read", [ID, OTHER])


def test_what_could_not_be_printed_is_not_read(desk, monkeypatch):
    class Gone:
        def write(self, _text):
            return 0

        def flush(self):
            raise BrokenPipeError

    desk.steps.brings = (news(question(state="answered", answers=(answer(choices=(1,)),))),)
    monkeypatch.setattr(sys, "stdout", Gone())
    with pytest.raises(BrokenPipeError):
        desk.run("wait", ID)
    assert [call[0] for call in desk.steps.calls] == ["wait"]


# -- the others -------------------------------------------------------------------------


def test_a_reply_is_a_mapping_and_the_next_step_is_said(desk, capsys):
    assert desk.run("reply", ID, "--file", desk.write("words: More fit.")) == 0
    assert desk.steps.calls == [("reply", ID, {"words": "More fit."}, "s-1")]
    assert f"invariant ask wait {ID}" in capsys.readouterr().out
    assert desk.run("reply", ID, "--file", desk.write("Just words")) == 2
    assert "holds no reply" in capsys.readouterr().out and len(desk.steps.calls) == 1


def test_words_typed_in_the_window_are_handed_in_as_the_windows(desk, capsys):
    desk.steps.brings = (news(question(state="answered", answers=(
        answer(channel="window", choices=(1,), words="small"),))),)
    argv = ("answered", ID, "--choice", 1, "--words", "small")
    assert desk.run(*argv) == 0
    assert desk.steps.calls == [("answer", ID, [1], "small", "window"), ("wait", [ID], 0),
                                ("read", [ID])]
    assert "Answered at the Mac" in capsys.readouterr().out
    desk.steps.counted = False
    assert desk.run(*argv) == 1
    assert "It was answered already" in capsys.readouterr().out


def test_taking_back_hands_in_the_reason(desk, capsys):
    assert desk.run("withdraw", ID, "--reason", "It is settled.") == 0
    assert desk.steps.calls == [("withdraw", ID, "It is settled.", "s-1")]
    assert "taken back" in capsys.readouterr().out


def test_the_list_holds_what_is_open_or_not_read(desk, capsys):
    assert desk.run("list") == 0
    assert capsys.readouterr().out == "No question is open.\n"
    desk.held = [question(id=state, state=state)
                 for state in ("open", "put_off", "answered", "read", "taken_back")]
    assert desk.run("list") == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split("  ")[:2] for line in lines] == [
        ["open", "open"], ["put_off", "put off"], ["answered", "answered, not read"]]


@pytest.mark.parametrize(("state", "says"), [
    ("open", "not answered yet"), ("answered", f"Read it with: invariant ask wait {ID}"),
    ("read", "In their words: In grey."), ("taken_back", "taken back: Settled.")])
def test_showing_says_where_it_stands_and_only_a_read_answer(desk, capsys, state, says):
    desk.held = [question(
        state=state, reason="Settled.", talk=(Value(by="you", words="Why?"),
                                              Value(by="agent", words="So.")),
        answers=(answer(words="In grey."),) if state in ("answered", "read") else ())]
    assert desk.run("show", ID) == 0
    out = capsys.readouterr().out
    assert says in out and "<<How should it be drawn?>>" in out
    assert "Your user: Why?" in out and "You: So." in out
    assert ("In grey." in out) is (state == "read")


# -- what a question attaches --------------------------------------------------------------


def test_a_file_is_read_from_its_folder_and_no_further_than_asked(tmp_path):
    (tmp_path / "shots").mkdir()
    (tmp_path / "shots" / "small.png").write_bytes(b"a picture")
    sources = FolderSources(tmp_path, lambda name, section: f"{name} {section}".encode())
    assert sources.file("shots/small.png", 4) == b"a pi"
    assert sources.file(str(tmp_path / "shots" / "small.png"), 99) == b"a picture"
    assert sources.page("panel", "Tokens") == b"panel Tokens"
    with pytest.raises(ValueError, match="not a file"):
        sources.file("shots", 4)
    with pytest.raises(OSError):
        sources.file("gone", 4)
