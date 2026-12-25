"""The talk path answering a permission prompt (ADR-029 increment 6).

``oracle/talk`` reads the prompt a window waits on through the seam's
``pending``, serves it as plain words, issues a confirm nonce bound to one
choice (``Talker.confirm``), holds the answer that spends it for no Undo,
types it only into the same prompt after it has sat untouched, confirms it by
the window's evidence, and for an always finds the one rule that appeared and
hands it to the phone-rule list (DEC_ADR_029_D49 to D53). The recorder types
nothing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import pytest
from test_oracle_talk import HOST, PHONE, World, _events, _row

from invariant.oracle import talk
from invariant.oracle.talk import (
    RecordedLook,
    RecordedReceipt,
    RecordedRules,
    TalkHost,
    fingerprint,
)


@dataclass(frozen=True)
class Choice:
    label: str
    kind: str
    rule: str | None = None


@dataclass(frozen=True)
class Prompt:
    id: str = "toolu_b1"
    tool: str = "Bash"
    asks: str = "python3 -c 'print(6*7)'\nand more"
    question: str = "Do you want to proceed?"
    choices: tuple = (Choice("Yes", "once"),
                      Choice("Yes, and don’t ask again for: python3 *", "always", "python3 *"),
                      Choice("Yes, and switch to auto mode", "session"), Choice("No", "deny"))
    kind: str = "permission"
    version: str = "2.1.332"


@dataclass(frozen=True)
class Gone:
    reason: str
    version: str | None = None


LOCAL = "/p/.claude/settings.local.json"


def _waiting(prompt=None, **host):
    """A world whose window waits on a permission prompt the host reads."""
    world = World(turn="running", waiting="permission", **host)
    world.record = {"turn": "running", "turn_since": "2026-11-20T10:00:00+00:00",
                    "waiting": {"kind": "permission", "since": "2026-11-20T10:01:00+00:00"}}
    world.talk.permissions[HOST] = prompt if prompt is not None else Prompt()
    world.book: list[dict] = []  # type: ignore[attr-defined]
    return world


def _talker(world, **kw):
    return world.talker(rules_book=world.book.append, **kw)


def _read(world):
    return talk.read_prompt(world.talk, TalkHost(HOST, "ttys004"), "permission")


def _confirm(talker, world, choice=1, device=PHONE):
    return talker.confirm(device, "K|s1", fingerprint(world.row), True, False, _read(world),
                          choice, "K", "Heap", "Ship it")


def _post(talker, world, choice=1, sent=None, device=PHONE):
    reply = _confirm(talker, world, choice, device)
    return talker.post(device, "K|s1", reply.body["nonce"], "permission", None,
                       choice=choice if sent is None else sent)


def _delivered(world, talker, choice=1, evidence="allow", rules=None):
    """Confirm and post ``choice``, let one beat pass; the window's evidence
    is the call's verdict, and ``rules`` what its settings hold before and
    after."""
    if rules is not None:
        world.talk.rule_sets = [RecordedRules(tuple(r)) for r in rules]
    if evidence is not None:
        world.talk.receipts.append(RecordedReceipt(
            talk.text_hash(json.dumps(["toolu_b1", evidence])), world.wall + 60))
    send = _post(talker, world, choice).body["send"]
    talker.tick()
    return next(s for s in talker.sends(PHONE.id, "K|s1") if s["id"] == send["id"])


class TestReadingThePrompt:
    def test_the_hosts_prompt_is_read_for_its_kind_only(self):
        world = _waiting()
        assert _read(world) == talk.QuestionRead(Prompt(), False, "permission")
        # As a question it is none, and it is there all the same.
        other = talk.read_question(world.talk, TalkHost(HOST))
        assert (other.question, other.unreadable, other.other) == (None, False, True)
        assert talk.pending_view(other) == {"kind": "question", "unreadable": True}

    def test_none_unreadable_or_raising(self):
        world = _waiting()
        world.talk.permissions[HOST] = None
        assert _read(world) == talk.QuestionRead(None, False, "permission")
        world.talk.permissions[HOST] = Gone("a subagent's prompt")
        assert _read(world) == talk.QuestionRead(None, True, "permission")
        world.talk.pending = lambda host: 1 / 0
        assert _read(world) == talk.QuestionRead(None, True, "permission")

    def test_the_page_is_served_its_words(self):
        view = talk.pending_view(_read(_waiting()))
        assert view == {"kind": "permission", "id": "toolu_b1", "unreadable": False,
                        "tool": "Bash", "asks": "python3 -c 'print(6*7)'\nand more",
                        "question": "Do you want to proceed?", "choices": [
                            {"label": "Yes", "kind": "once", "rule": None},
                            {"label": "Yes, and don’t ask again for: python3 *",
                             "kind": "always", "rule": "python3 *"},
                            {"label": "Yes, and switch to auto mode", "kind": "session",
                             "rule": None},
                            {"label": "No", "kind": "deny", "rule": None}]}
        assert talk.pending_view(talk.QuestionRead(None, True, "permission")) == {
            "kind": "permission", "unreadable": True}

    def test_a_cards_note_is_the_first_line_it_asks(self):
        assert talk.first_line(_read(_waiting())) == "python3 -c 'print(6*7)'"
        long = Prompt(asks="x" * 500)
        assert talk.first_line(talk.QuestionRead(long, False, "permission")) == "x" * 200
        assert talk.first_line(talk.QuestionRead(Prompt(asks="  "), False)) is None


class TestWhatIsOffered:
    def test_a_window_waiting_on_a_prompt_it_can_read_offers_an_answer(self):
        world = _waiting()
        shown = _talker(world).offered(fingerprint(world.row), True, False, _read(world))
        assert shown["answer"] is True

    @pytest.mark.parametrize("case", ["question_waits", "unreadable", "no_tab", "marked"])
    def test_otherwise_none(self, case):
        world = _waiting(tty=None if case == "no_tab" else "ttys004")
        talker = _talker(world)
        read = _read(world)
        fp = fingerprint(world.row)
        if case == "question_waits":
            fp = fingerprint(_row(turn="running", waiting="question"))
        elif case == "unreadable":
            read = talk.QuestionRead(None, True, "permission")
        elif case == "marked":
            talker._mark(fp, "unreadable")
        assert talker.offered(fp, True, False, read)["answer"] is False


class TestTheConfirmSheet:
    def test_it_names_the_choice_and_binds_a_nonce_to_it(self):
        world = _waiting()
        reply = _confirm(_talker(world), world, 1)
        assert reply.status == 200
        assert reply.body["chosen"] == {"label": "Yes, and don’t ask again for: python3 *",
                                        "kind": "always", "rule": "python3 *"}
        assert reply.body["choice"] == 1 and reply.body["expires_in"] == 120.0
        assert reply.body["pending"]["kind"] == "permission" and reply.body["nonce"]

    @pytest.mark.parametrize("choice", [-1, 4, "1", True, None])
    def test_a_choice_the_prompt_does_not_offer_is_refused(self, choice):
        world = _waiting()
        reply = _confirm(_talker(world), world, choice)
        assert (reply.status, reply.body["reason"]) == (400, "answer")

    def test_a_window_that_offers_no_answer_says_why(self):
        world = _waiting(tty=None)
        reply = _confirm(_talker(world), world)
        assert (reply.status, reply.body["reason"]) == (409, "no_tab")
        world = _waiting()
        world.talk.permissions[HOST] = Gone("x")
        assert _confirm(_talker(world), world).body["reason"] == "unreadable"
        world = World(turn="running", waiting="permission")
        assert _confirm(world.talker(), world).body["reason"] == "prompt"

    def test_the_answer_spends_it_once_for_its_choice_only(self):
        world = _waiting()
        talker = _talker(world)
        nonce = _confirm(talker, world, 1).body["nonce"]
        reply = talker.post(PHONE, "K|s1", nonce, "permission", None, choice=2)
        assert (reply.status, reply.body["reason"]) == (403, "choice")
        reply = talker.post(PHONE, "K|s1", nonce, "permission", None, choice=1)
        assert reply.status == 403
        assert world.lines == []

    def test_a_nonce_from_the_talk_read_is_not_a_confirm(self):
        world = _waiting()
        talker = _talker(world)
        nonce = talker.issue(PHONE.id, "K|s1", fingerprint(world.row), "K", "Heap", "x")
        reply = talker.post(PHONE, "K|s1", nonce, "permission", None, choice=1)
        assert reply.status == 403

    def test_an_expired_sheet_is_refused(self):
        world = _waiting()
        talker = _talker(world)
        nonce = _confirm(talker, world, 0).body["nonce"]
        world.sleep(121)
        assert talker.post(PHONE, "K|s1", nonce, "permission", None, choice=0).status == 403
        _confirm(talker, world, 0)
        world.sleep(121)
        _confirm(talker, world, 0, device=type(PHONE)("d2", "tablet", "x"))
        assert ("d1", "K|s1") not in talker._confirms


class TestTheAnswerTapped:
    def test_it_is_audited_by_index_and_kind_never_its_words(self):
        world = _waiting()
        reply = _post(_talker(world), world, 1)
        assert reply.status == 202 and reply.body["send"]["kind"] == "permission"
        line = world.lines[0]
        assert (line["event"], line["kind"], line["choice"], line["choice_kind"],
                line["length"]) == ("talk-held", "permission", [1], "always", 0)
        assert "python3" not in repr(world.lines)

    def test_it_carries_no_text_and_has_no_undo(self):
        world = _waiting()
        talker = _talker(world)
        assert talker.post(PHONE, "K|s1", "n", "permission", "hi", choice=1).status == 400
        send = _post(talker, world).body["send"]
        assert talker.cancel(PHONE, send["id"]).status == 409

    def test_a_prompt_gone_by_the_post_is_refused(self):
        world = _waiting()
        talker = _talker(world)
        nonce = _confirm(talker, world, 1).body["nonce"]
        world.row["hosts"][0]["tty"] = None
        talker2 = _talker(world)
        talker2._confirms = talker._confirms
        issued = talker._confirms[(PHONE.id, "K|s1")]
        talker2._confirms[(PHONE.id, "K|s1")] = talk.Issued(
            issued.nonce, fingerprint(_row(turn="running", waiting="question")), "K", "Heap",
            "x", issued.expires, issued.pending, 1)
        reply = talker2.post(PHONE, "K|s1", nonce, "permission", None, choice=1)
        assert (reply.status, reply.body["reason"]) == (409, "prompt")
        assert _events(world) == ["talk-refused"]


class TestTheAnswerDelivered:
    def test_it_is_due_at_the_next_beat_and_never_queued(self):
        world = _waiting()
        talker = _talker(world)
        send = _delivered(world, talker, 0)
        assert send["state"] == "delivered"
        assert world.talk.chose == [(HOST, "ttys004", 0)]
        assert world.locks == ["ttys004"]
        assert _events(world) == ["talk-held", "talk-typed", "talk-delivered"]
        assert world.book == []

    def test_a_deny_is_confirmed_by_its_verdict(self):
        world = _waiting()
        assert _delivered(world, _talker(world), 3, evidence="deny")["state"] == "delivered"

    def test_another_verdict_or_none_is_not_confirmed_with_one_alert(self):
        world = _waiting()
        send = _delivered(world, _talker(world), 0, evidence="deny")
        assert (send["state"], send["reason"]) == ("not_confirmed", "other_hash")
        world = _waiting()
        send = _delivered(world, _talker(world), 0, evidence=None)
        assert (send["state"], send["reason"]) == ("not_confirmed", "no_receipt")
        assert world.alerts == [("Heap", "Ship it", "K|s1")]

    def test_a_window_with_a_delivery_under_way_waits_a_beat(self):
        world = _waiting()
        talker = _talker(world)
        _post(talker, world)
        talker._inflight.add(HOST)
        talker.tick()
        assert talker.sends(PHONE.id, "K|s1")[0]["state"] == "held"
        talker._inflight.discard(HOST)
        talker.tick()
        assert world.talk.chose

    def test_an_always_records_the_one_rule_that_appeared(self):
        world = _waiting()
        send = _delivered(world, _talker(world), 1, rules=[
            [(LOCAL, "Read")], [(LOCAL, "Read"), (LOCAL, "Bash(python3 *)")]])
        assert send["state"] == "delivered"
        assert world.book == [{"device": "d1", "device_name": "phone", "project": "Heap",
                               "session": "s1", "host": HOST, "rule": "Bash(python3 *)",
                               "settings": LOCAL}]

    @pytest.mark.parametrize("after, why, kept", [
        ([], "no_rule", 0),
        ([(LOCAL, "Bash(python3 *)"), (LOCAL, "Bash(ls *)")], "rules", 2),
        ([(LOCAL, "Read(/x)")], "other_rule", 1),
    ])
    def test_an_always_without_one_rule_of_its_tool_is_not_confirmed(self, after, why, kept):
        world = _waiting()
        send = _delivered(world, _talker(world), 1, rules=[[], after])
        assert (send["state"], send["reason"]) == ("not_confirmed", why)
        assert len(world.book) == kept
        assert world.alerts

    def test_an_always_whose_rules_cannot_be_read_is_refused_and_not_typed(self):
        world = _waiting()
        world.talk.rule_sets = [Gone("a settings file that is not JSON")]
        send = _delivered(world, _talker(world), 1, rules=None)
        assert (send["state"], send["reason"]) == ("refused", "settings")
        assert world.talk.chose == []

    def test_a_rule_book_that_fails_or_none_costs_the_record_only(self):
        world = _waiting()

        def broken(entry):
            raise OSError("disk full")

        send = _delivered(world, world.talker(rules_book=broken), 1,
                          rules=[[], [(LOCAL, "Bash(python3 *)")]])
        assert send["state"] == "delivered"
        world = _waiting()
        send = _delivered(world, world.talker(), 1, rules=[[], [(LOCAL, "Bash(python3 *)")]])
        assert send["state"] == "delivered"

    def test_a_session_choice_records_no_rule(self):
        world = _waiting()
        assert _delivered(world, _talker(world), 2)["state"] == "delivered"
        assert world.book == []


class TestTheAnswerRefused:
    def _refused(self, world, **kw):
        send = _delivered(world, _talker(world, **kw), 1)
        return send["state"], send["reason"]

    def test_the_input_box_back_means_it_was_answered_at_the_mac(self):
        world = _waiting()
        world.talk.looks = [RecordedLook("box", shows="input")]
        assert self._refused(world) == ("refused", "prompt")
        assert world.talk.chose == []

    def test_a_highlight_moved_at_the_mac_is_busy_then_refused(self):
        world = _waiting()
        world.talk.looks = [RecordedLook(f"d{n}", empty=False, shows="permission")
                            for n in range(200)]
        assert self._refused(world) == ("refused", "typing")

    def test_a_prompt_that_changed_is_refused(self):
        world = _waiting()
        talker = _talker(world)
        send = _post(talker, world).body["send"]
        world.talk.permissions[HOST] = Prompt(id="toolu_other")
        talker.tick()
        assert self._state(talker, send) == ("refused", "prompt")
        assert world.talk.chose == []

    def test_a_record_waiting_on_something_else_or_a_new_since_is_refused(self):
        world = _waiting()
        talker = _talker(world)
        send = _post(talker, world).body["send"]
        world.row["hosts"][0]["attention"]["waiting"]["since"] = "2026-11-20T10:09:00+00:00"
        talker.tick()
        found = next(s for s in talker.sends(PHONE.id, "K|s1") if s["id"] == send["id"])
        assert (found["state"], found["reason"]) == ("refused", "prompt")

    @pytest.mark.parametrize("code, why", [("busy", "typing"), ("answered", "prompt"),
                                           ("unknown_shape", "unreadable"),
                                           ("no_claude", "no_claude"),
                                           ("not_allowed", "not_allowed")])
    def test_what_the_host_found_before_its_key_refuses(self, code, why):
        world = _waiting()
        world.talk.permission_code = code
        assert self._refused(world) == ("refused", why)

    def test_a_typer_that_failed_waits_for_its_receipt(self):
        world = _waiting()
        world.talk.permission_code = "failed"
        world.talk.rule_sets = [RecordedRules(), RecordedRules(((LOCAL, "Bash(python3 *)"),))]
        assert _delivered(world, _talker(world), 1, rules=None)["state"] == "delivered"

    def test_a_host_that_raises_is_a_failed_typing(self):
        world = _waiting()

        def boom(host, pending, choice):
            raise OSError("x")

        world.talk.answer_permission = boom
        send = _delivered(world, _talker(world), 0)
        assert send["state"] == "delivered"
        assert [line.get("reason") for line in world.lines][1] == "failed"

    def test_an_unreadable_fresh_read_is_unreadable_and_turns_answer_off(self):
        world = _waiting()
        talker = _talker(world)
        send = _post(talker, world).body["send"]
        world.talk.permissions[HOST] = Gone("x")
        talker.tick()
        found = next(s for s in talker.sends(PHONE.id, "K|s1") if s["id"] == send["id"])
        assert (found["state"], found["reason"]) == ("refused", "unreadable")
        # Another prompt may well be read: that this one could not be is so of it alone.
        world.talk.permissions[HOST] = Prompt()
        asked = lambda: talker.offered(fingerprint(world.row), True, False, _read(world))["answer"]
        assert asked() is False
        world.row["hosts"][0]["attention"]["waiting"]["since"] = "2026-11-20T11:30:00+00:00"
        assert asked() is True

    def test_a_machine_that_cannot_be_read_or_a_gone_window(self):
        world = _waiting()

        def broken():
            raise OSError("x")

        talker = _talker(world)
        talker.fresh = broken
        assert self._refused_with(world, talker) == ("refused", "failed")
        world = _waiting()
        talker = _talker(world)
        send = _post(talker, world).body["send"]
        world.row["hosts"][0]["alive"] = False
        talker.tick()
        assert self._state(talker, send) == ("refused", "gone")

    def test_another_window_or_no_typist(self):
        world = _waiting()
        talker = _talker(world)
        send = _post(talker, world).body["send"]
        world.row["hosts"][0]["pid"] = 9
        talker.tick()
        assert self._state(talker, send) == ("refused", "changed")
        world = _waiting()
        talker = _talker(world)
        talker.typist = None
        assert self._refused_with(world, talker) == ("refused", "no_tab")
        world = _waiting()
        world.lock_fails = True
        assert self._refused(world) == ("refused", "typing")

    @staticmethod
    def _state(talker, send):
        found = next(s for s in talker.sends(PHONE.id, "K|s1") if s["id"] == send["id"])
        return found["state"], found["reason"]

    def _refused_with(self, world, talker):
        send = _post(talker, world).body["send"]
        talker.tick()
        return self._state(talker, send)


class TestTheRecordersPermission:
    def test_it_reads_types_and_removes_nothing_real(self):
        recorder = talk.RecordingTalk()
        recorder.permissions["h"] = Prompt()
        assert recorder.pending(TalkHost("h")) == Prompt()
        assert recorder.quiet(TalkHost("h")).shows == "permission"
        assert recorder.answer_permission(TalkHost("h", "ttys1"), Prompt(), 2) == ("typed", "")
        assert recorder.chose == [("h", "ttys1", 2)]
        assert recorder.permission_digest(Prompt(), 3) == talk.text_hash(
            json.dumps(["toolu_b1", "deny"]))
        assert recorder.rules(TalkHost("h")) == RecordedRules()
        recorder.rule_sets = [RecordedRules(((LOCAL, "Read"),))]
        assert recorder.rules(TalkHost("h")).rules == ((LOCAL, "Read"),)
        assert recorder.remove_rule(LOCAL, "Read") == ("removed", "")
        assert recorder.removed == [(LOCAL, "Read")]


def test_rules_a_host_cannot_read_by_raising_refuse_the_always():
    world = _waiting()

    def broken(host):
        raise OSError("settings")

    world.talk.rules = broken
    send = _delivered(world, _talker(world), 1, rules=None)
    assert (send["state"], send["reason"]) == ("refused", "settings")


# -- each input kind is a strategy (ADR-029 D56) -----------------------------------------


class TestTheInputStrategies:
    def test_each_kind_has_one_strategy_and_its_traits(self):
        assert set(talk.INPUTS) == set(talk.KINDS)
        for kind, strategy in talk.INPUTS.items():
            assert strategy.kind == kind
            assert callable(strategy.prepare) and callable(strategy.attempt)
        assert [k for k, s in talk.INPUTS.items() if s.queued] == ["message"]
        assert [k for k, s in talk.INPUTS.items() if not s.undo] == ["permission"]

    def test_talker_dispatches_with_no_branch_on_the_kind(self):
        import inspect

        for name in ("post", "tick", "cancel", "_attempt"):
            source = inspect.getsource(getattr(talk.Talker, name))
            assert "KIND_" not in source, name

    def test_a_new_kind_is_a_new_strategy(self):
        world = _waiting()
        seen = []

        class Ping:
            kind, queued, undo = "ping", False, True

            def prepare(self, talker, device, row, nonce, text, answers, choice):
                return talk.Reply(418, {"error": "pong", "reason": "ping"})

            def attempt(self, talker, send, now_mode):
                seen.append(send)

        talker = world.talker(inputs={**talk.INPUTS, "ping": Ping()})
        assert talker.post(PHONE, "K|s1", "n", "ping", None).status == 418
        assert world.talker().post(PHONE, "K|s1", "n", "ping", None).status == 400
