"""What the page could not read: ``oracle/talkdrift`` (ADR-029 increment 7).

``NotingTalk`` is a decorator on the ``SessionTalk`` seam (D57): it hands
every answer back unchanged and notes, in ``TalkDrift``, each read that
stopped at a shape the host did not know, answered ``Unreadable`` or raised.
``TalkDrift`` is the bounded, aged, in-memory ledger whose report
``oracle/web.json`` carries (D58). Nothing here imports ``hosts/``: the
values are plain stand-ins with the host's shapes.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from invariant.oracle import talkdrift
from invariant.oracle.talk import (
    Pick,
    RecordedLook,
    RecordedRules,
    RecordingTalk,
    TalkHost,
)
from invariant.oracle.talkdrift import NotingTalk, TalkDrift, unread

HOST = TalkHost("h1", "ttys001", 4242)
T0 = 1_792_640_000.0


@dataclass(frozen=True)
class Unreadable:
    reason: str
    version: str | None = None


@dataclass(frozen=True)
class Conversation:
    entries: tuple = ()
    unreadable: Unreadable | None = None


@dataclass(frozen=True)
class Question:
    id: str = "q1"
    kind: str = "question"
    version: str | None = "2.1.330"


class Clock:
    def __init__(self) -> None:
        self.now = T0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def drift(clock) -> TalkDrift:
    return TalkDrift(clock=clock)


class Notes:
    def __init__(self) -> None:
        self.notes: list[tuple[str, str | None]] = []

    def __call__(self, reason: str, version: str | None) -> None:
        self.notes.append((reason, version))


# -- unread ---------------------------------------------------------------------------


class TestUnread:
    def test_an_unreadable_answer_is_its_reason_and_version(self):
        assert unread(Unreadable("an entry that is not JSON", "2.1.340")) == (
            "an entry that is not JSON", "2.1.340")

    def test_a_version_that_is_not_text_is_none(self):
        assert unread(Unreadable("x", 2)) == ("x", None)  # type: ignore[arg-type]

    @pytest.mark.parametrize("value", [
        None, RecordedLook(), RecordedRules(), Question(), "text", Conversation()])
    def test_anything_else_is_not_unreadable(self, value):
        assert unread(value) is None

    def test_a_reason_without_a_version_is_not_the_shape(self):
        @dataclass(frozen=True)
        class Sent:
            reason: str = "busy"

        assert unread(Sent()) is None


# -- the ledger -----------------------------------------------------------------------


class TestTheLedger:
    def test_nothing_noted_reports_nothing(self, drift):
        assert drift.report() == []

    def test_a_note_is_its_reason_version_and_when_first_met(self, drift, clock):
        drift.note("an assistant entry with an unknown block 'x'", "2.1.340")
        assert drift.report() == [{"reason": "an assistant entry with an unknown block 'x'",
                                   "version": "2.1.340", "since": "2026-10-22T03:33:20Z"}]

    def test_the_same_shape_again_is_one_entry_since_it_was_first_met(self, drift, clock):
        drift.note("r", "2.1.340")
        clock.now += 60
        drift.note("r", "2.1.340")
        (entry,) = drift.report()
        assert entry["since"] == "2026-10-22T03:33:20Z"

    def test_another_version_is_another_entry_oldest_first(self, drift, clock):
        drift.note("r", "2.1.341")
        clock.now += 1
        drift.note("r", None)
        clock.now += 1
        drift.note("s", "2.1.341")
        assert [(e["reason"], e["version"]) for e in drift.report()] == [
            ("r", "2.1.341"), ("r", None), ("s", "2.1.341")]

    def test_a_long_reason_is_cut(self, drift):
        drift.note("x" * 500, None)
        (entry,) = drift.report()
        assert len(entry["reason"]) == talkdrift.REASON_CAP
        assert entry["reason"].endswith("…")

    def test_a_reason_that_is_not_text_is_said_as_text(self, drift):
        drift.note(7, 3)  # type: ignore[arg-type]
        assert drift.report()[0]["reason"] == "7" and drift.report()[0]["version"] is None

    def test_it_keeps_at_most_its_bound_dropping_the_least_recently_met(self, clock):
        drift = TalkDrift(clock=clock, entries=3)
        for reason in ("a", "b", "c"):
            drift.note(reason, None)
            clock.now += 1
        drift.note("a", None)
        clock.now += 1
        drift.note("d", None)
        assert [e["reason"] for e in drift.report()] == ["a", "c", "d"]

    def test_one_not_met_again_for_the_hold_is_dropped(self, drift, clock):
        drift.note("old", None)
        clock.now += 3600
        drift.note("new", None)
        clock.now = T0 + talkdrift.DRIFT_HOLD - 1
        assert [e["reason"] for e in drift.report()] == ["old", "new"]
        clock.now = T0 + talkdrift.DRIFT_HOLD
        assert [e["reason"] for e in drift.report()] == ["new"]

    def test_met_again_keeps_it(self, drift, clock):
        drift.note("r", None)
        clock.now += talkdrift.DRIFT_HOLD - 1
        drift.note("r", None)
        clock.now += 10
        assert [e["reason"] for e in drift.report()] == ["r"]

    def test_the_default_clock_is_the_wall_clock(self):
        drift = TalkDrift()
        drift.note("r", None)
        assert drift.report()[0]["since"].endswith("Z")


# -- the decorator --------------------------------------------------------------------


@pytest.fixture
def seam() -> RecordingTalk:
    return RecordingTalk()


@pytest.fixture
def notes() -> Notes:
    return Notes()


@pytest.fixture
def noting(seam, notes) -> NotingTalk:
    return NotingTalk(seam, notes)


class TestTheDecorator:
    def test_it_keeps_the_seam_it_wraps(self, noting, seam):
        assert noting.talk is seam

    def test_a_conversation_read_in_full_notes_nothing_and_is_handed_back(
            self, noting, seam, notes):
        read = Conversation(("one",))
        seam.conversations["h1"] = read
        assert noting.conversation(HOST) is read
        assert notes.notes == []

    def test_a_conversation_that_stopped_is_noted_and_still_handed_back(
            self, noting, seam, notes):
        read = Conversation(("newer",), Unreadable("a user entry with no message", "2.1.340"))
        seam.conversations["h1"] = read
        assert noting.conversation(HOST) is read
        assert notes.notes == [("a user entry with no message", "2.1.340")]

    def test_an_unreadable_prompt_is_noted(self, noting, seam, notes):
        asked = Unreadable("a permission choice this build does not know", "2.1.340")
        seam.permissions["h1"] = asked
        assert noting.pending(HOST) is asked
        assert notes.notes == [("a permission choice this build does not know", "2.1.340")]

    def test_a_readable_prompt_or_none_is_not(self, noting, seam, notes):
        seam.questions["h1"] = Question()
        assert noting.pending(HOST) == Question()
        assert noting.pending(TalkHost("h2")) is None
        assert notes.notes == []

    def test_an_unreadable_look_is_noted(self, noting, seam, notes):
        seam.looks = [Unreadable("the tab shows no input box this build knows")]
        assert noting.quiet(HOST) == Unreadable("the tab shows no input box this build knows")
        assert notes.notes == [("the tab shows no input box this build knows", None)]

    def test_a_look_is_not(self, noting, notes):
        assert noting.quiet(HOST) == RecordedLook()
        assert notes.notes == []

    def test_unreadable_rules_are_noted(self, noting, seam, notes):
        seam.rule_sets = [Unreadable("settings.json is not JSON")]
        assert noting.rules(HOST) == Unreadable("settings.json is not JSON")
        assert notes.notes == [("settings.json is not JSON", None)]

    def test_rules_are_not(self, noting, notes):
        assert noting.rules(HOST) == RecordedRules()
        assert notes.notes == []

    @pytest.mark.parametrize("method", ["conversation", "pending", "quiet", "rules"])
    def test_a_read_that_raises_is_noted_by_its_type_and_raised_again(
            self, noting, seam, notes, method, monkeypatch):
        def boom(host):
            raise OSError("/Users/someone/.claude/projects/secret text")

        monkeypatch.setattr(seam, method, boom)
        with pytest.raises(OSError):
            getattr(noting, method)(HOST)
        assert notes.notes == [("the host's read raised OSError", None)]

    def test_the_typing_and_the_digests_are_forwarded_and_note_nothing(
            self, noting, seam, notes):
        picks = (Pick((0,), None),)
        assert noting.deliver(HOST, "hi") == ("typed", "")
        assert noting.interrupt(HOST) == ("typed", "")
        assert noting.answer(HOST, Question(), picks) == ("typed", "")
        assert noting.digest("message", " hi ") == seam.digest("message", " hi ")
        assert noting.refuses("message", "hi") is None
        assert noting.answer_digest(Question(), picks) == seam.answer_digest(Question(), picks)
        assert noting.receipt(HOST, "message", T0) is None
        assert noting.remove_rule("/p/.claude/settings.json", "Bash(ls)") == ("removed", "")
        assert seam.typed == [("h1", "ttys001", "hi")]
        assert seam.keys == [("h1", "ttys001")]
        assert seam.answered == [("h1", "ttys001", picks)]
        assert seam.removed == [("/p/.claude/settings.json", "Bash(ls)")]
        assert notes.notes == []

    def test_a_permission_answer_is_forwarded(self, noting, seam):
        @dataclass(frozen=True)
        class Choice:
            kind: str

        @dataclass(frozen=True)
        class Prompt:
            id: str
            choices: tuple

        prompt = Prompt("c1", (Choice("once"), Choice("deny")))
        assert noting.answer_permission(HOST, prompt, 1) == ("typed", "")
        assert noting.permission_digest(prompt, 1) == seam.permission_digest(prompt, 1)
        assert seam.chose == [("h1", "ttys001", 1)]

    def test_a_ledger_behind_it_reports_what_the_reads_met(self, seam, drift):
        noting = NotingTalk(seam, drift.note)
        seam.conversations["h1"] = Conversation((), Unreadable("an entry with no time", "2.1.9"))
        noting.conversation(HOST)
        noting.conversation(HOST)
        assert [(e["reason"], e["version"]) for e in drift.report()] == [
            ("an entry with no time", "2.1.9")]
