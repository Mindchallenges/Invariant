"""ADR-043 increment 5: a proposal's three actions, the queue's accept, and folding.

Ruling 6 (DEC_ADR_043_D9, DEC_ADR_043_I5). A proposal's card under Needs you and
its row on the Chain screen offer "Add to queue…", "Start now…" and "Dismiss…":

* **the verb** (``domains/queue.accept``, ``invariant queue accept``): a queued
  entry of the ``propose`` mode becomes an ordinary entry where it stands, so
  the chain runs it in its turn (BUG_171);
* **the read** (``oracle/chainview``): Add to queue… (not on an entry the
  project's own chain setting proposes, which is on the queue already) and
  Dismiss… (not on a backlog item; since BUG_287 also where others wait for it) are
  offered whatever the chain does, Start now… only while it follows no start;
* **the words** (``oracle/panel``): the chip by who proposed it, the note and
  its why-not, the buttons, the sheets, and past three a project's proposals
  folded into one row. Every one has something to press since BUG_287, and one
  that is put off is no card;
* **the page** (``oracle/webpage``): the card's grid, the fold row, the Chain
  screen's pills, and each card drawn by its kind, the full card by default.

Nothing here runs a real command or opens a window.
"""

from __future__ import annotations

import json

import pytest
from test_adr_027_inc3 import (
    KEY,
    NOW,
    ChainWorld,
    _chain_confirm,
    _derive,
    _doc,
    _domain,
    _entries,
    _file,
    _git,
    _ledger,
    _needs,
    _offers,
    _page_state,
    _reader,
    _view,
    needs_js,
)
from test_oracle_web_actions import PHONE
from test_oracle_webpage import _run

from invariant.cli.main import main
from invariant.core.errors import UsageError
from invariant.core.queue import queue_digest
from invariant.oracle import chain, chainstep, chainview, panel


@pytest.fixture(name="home")
def _home(tmp_path):
    path = tmp_path / "oracle-home"
    path.mkdir()
    return path


@pytest.fixture(name="project")
def _project(tmp_path, monkeypatch):
    """A project of its own with the manifest committed, as increment 3's tests use."""
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


@pytest.fixture(name="chained")
def _chained(tmp_path) -> ChainWorld:
    return ChainWorld(tmp_path)


def _current(entry="Q1", ref="IDEA_7"):
    return {"id": "C1", "state": "running", "source": "queue", "ref": ref, "entry": entry,
            "mode": "auto", "name": "heap-idea-7", "pid": 4100, "session": "s9",
            "at": "2026-11-18T09:00:00+00:00", "at_epoch": NOW - 3600, "stall": None}


def _proposed(*tokens: str) -> dict:
    return {token: {"since": "2026-11-18T08:00:00+00:00"} for token in tokens}


# -- the verb: queue accept (BUG_171: the queue command has it) ----------------------------


class TestTheAcceptVerb:
    def test_a_proposal_becomes_an_ordinary_entry_where_it_stands(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b", brief="do b", mode="propose", waits_on=["Q1"])
        domain.add("c")
        accepted = domain.accept("Q2", expect_at=2)
        assert accepted.id == "Q2" and accepted.mode is None
        entries = domain.list().entries
        assert [e.id for e in entries] == ["Q1", "Q2", "Q3"]
        kept = entries[1]
        assert kept.mode is None and kept.brief == "do b" and kept.waits_on == ["Q1"]
        assert kept.state == "queued" and kept.added_by == "user"

    def test_the_chain_then_runs_it_in_its_turn(self, project):
        domain = _domain(project)
        domain.add("b", mode="propose")
        domain.add("c")
        settings = chain.ChainSettings()
        before = chain.walk(domain.list(), settings, {})
        assert before.head.id == "Q2"
        assert before.skipped[0]["kind"] == chain.SKIP_PROPOSAL
        domain.accept("Q1")
        after = chain.walk(domain.list(), settings, {})
        assert after.head.id == "Q1" and after.skipped == ()

    @pytest.mark.parametrize("entry, at, needle", [
        ("Q9", None, "no entry"),
        ("Q1", None, "not a proposal"),
        ("Q3", None, "started"),
        ("Q2", 1, "position 1"),
    ])
    def test_a_refusal_writes_nothing(self, project, entry, at, needle):
        domain = _domain(project)
        domain.add("a")
        domain.add("b", mode="propose")
        domain.add("c", mode="propose")
        domain.begin("Q3", "c")
        before = domain.path.read_text()
        with pytest.raises(UsageError, match=needle) as raised:
            domain.accept(entry, expect_at=at)
        assert "nothing was changed" in str(raised.value) or entry == "Q9"
        assert domain.path.read_text() == before

    def test_the_command_has_the_verb(self, project, capsys):
        assert main(["queue", "add", "a"]) == 0
        assert main(["queue", "add", "b", "--propose"]) == 0
        capsys.readouterr()
        assert main(["queue", "accept", "Q2", "--if-queued-at", "1"]) == 2
        assert "nothing was changed" in capsys.readouterr().err
        assert main(["queue", "accept", "Q2", "--if-queued-at", "2", "--json"]) == 0
        out = json.loads(capsys.readouterr().out)
        assert out["accepted"]["id"] == "Q2" and "mode" not in out["accepted"]
        assert [e["id"] for e in out["entries"]] == ["Q1", "Q2"]
        assert main(["queue", "accept", "Q2"]) == 2
        assert "not a proposal" in capsys.readouterr().err
        assert main(["queue", "list"]) == 0
        assert "[proposed]" not in capsys.readouterr().out

    def test_the_text_says_what_was_accepted(self, project, capsys):
        assert main(["queue", "add", "b", "--propose"]) == 0
        capsys.readouterr()
        assert main(["queue", "accept", "Q1"]) == 0
        out = capsys.readouterr().out
        assert out.splitlines()[0] == ("accepted Q1: b, an ordinary entry at position 1; the "
                                       "chain runs it in its turn")


# -- the read: what each proposal is offered (BUG_160 a, BUG_171) ---------------------------


class TestTheOffers:
    def test_a_proposed_entry_is_offered_all_three_on_an_idle_chain(self, home):
        queue = _entries(("a", {"mode": "propose"}))
        _ledger(home, {KEY: {"proposed": _proposed("entry:Q1")}})
        offers = _offers(_reader(home, queue).read(_doc()))
        assert {("accept", "Q1"), ("start", "Q1"), ("dismiss", "Q1")} <= set(offers)

    @pytest.mark.parametrize("state", ["running", "paused"])
    def test_add_to_queue_and_dismiss_whatever_the_chain_does(self, home, state):
        queue = _entries(("IDEA_7", {"state": "started"}), ("x", {"mode": "propose"}))
        projects = {KEY: {"proposed": _proposed("entry:Q2")}}
        if state == "running":
            projects[KEY]["current"] = _current()
        else:
            projects[KEY]["paused"] = {"reason": "lunch", "by": "user", "since": "t"}
        _ledger(home, projects)
        offers = _offers(_reader(home, queue).read(_doc()))
        assert ("accept", "Q2") in offers and ("dismiss", "Q2") in offers
        assert (("start", "Q2") in offers) is (state == "paused")

    def test_an_entry_another_waits_on_is_dismissed_too_and_not_removed(self, home):
        """BUG_287: who waits for it is let go. Remove, for a task, stays as it was."""
        queue = _entries(("a", {"mode": "propose"}), ("b", {}))
        queue.entries[1].waits_on = ["Q1"]
        offers = _offers(_reader(home, queue).read(_doc()))
        assert {("accept", "Q1"), ("dismiss", "Q1")} <= set(offers)
        assert ("remove", "Q1") not in offers

    def test_one_that_was_taken_is_none_before_the_step_looks_again(self, home):
        queue = _entries(("a", {}))
        _ledger(home, {KEY: {"proposed": _proposed("entry:Q1")}})
        read = _reader(home, queue).read(_doc())
        assert read["projects"][KEY]["proposals"] == []
        assert ("dismiss", "Q1") not in _offers(read)

    def test_a_backlog_proposal_is_added_or_started_never_dismissed(self, home):
        _ledger(home, {KEY: {"proposed": _proposed("backlog:IDEA_9")}})
        offers = _offers(_reader(home).read(_doc()))
        assert ("add_item", "IDEA_9") in offers and ("start_item", "IDEA_9") in offers
        assert not [o for o in offers if o[0] == "dismiss"]

    def test_a_proposal_the_chain_setting_makes_is_not_added_again(self, home):
        queue = _entries(("a", {}))
        _ledger(home, {KEY: {"proposed": _proposed("queue:Q1")}})
        read = _reader(home, queue).read(_doc())
        offers = _offers(read)
        assert ("accept", "Q1") not in offers
        assert ("dismiss", "Q1") in offers and ("start", "Q1") in offers
        assert read["projects"][KEY]["proposals"][0]["mode"] is None

    def test_each_proposal_carries_its_entrys_mode(self, home):
        queue = _entries(("a", {"mode": "propose"}))
        _ledger(home, {KEY: {"proposed": _proposed("entry:Q1", "backlog:IDEA_9")}})
        proposals = _reader(home, queue).read(_doc())["projects"][KEY]["proposals"]
        assert [p["mode"] for p in proposals] == ["propose", None]

    @pytest.mark.parametrize("key, parsed", [
        ("K|chain:accept:Q1", ("K", "accept", "Q1")),
        ("K|chain:dismiss:Q1", ("K", "dismiss", "Q1")),
        ("K|chain:add_item:IDEA_9", ("K", "add_item", "IDEA_9")),
    ])
    def test_the_new_keys(self, key, parsed):
        assert chainview.parse_key(key) == parsed
        assert chainview.parse_key(key.rpartition(":")[0]) is None


class TestTheSteps:
    def test_add_to_queue_accepts_at_the_position_the_confirm_saw(self, home):
        queue = _entries(("a", {}), ("b", {"mode": "propose"}))
        derived = _derive(home, "K|chain:accept:Q2", queue)
        assert derived.argv == ("invariant", "queue", "accept", "Q2", "--if-queued-at", "2")
        assert derived.facts["entry"] == "Q2" and derived.facts["ref"] == "b"
        assert derived.cwd == "/r"

    def test_dismiss_names_the_queue_it_was_asked_about(self, home):
        queue = _entries(("a", {}), ("b", {"mode": "propose"}), ("c", {}))
        queue.entries[2].waits_on = ["Q2"]
        derived = _derive(home, "K|chain:dismiss:Q2", queue)
        assert derived.argv == ("invariant", "queue", "dismiss", "Q2", "--if-unchanged",
                                queue_digest(queue))
        assert derived.facts["awaited"] == ("Q3",)

    def test_a_backlog_proposal_is_added_by_the_users_add(self, home):
        derived = _derive(home, "K|chain:add_item:IDEA_9",
                          ledger={KEY: {"proposed": _proposed("backlog:IDEA_9")}})
        assert derived.argv == ("invariant", "queue", "add", "IDEA_9")
        assert derived.facts["ref"] == "IDEA_9" and derived.facts["title"] == "Title of IDEA_9"

    @pytest.mark.parametrize("key, needle", [
        ("K|chain:accept:Q1", "not a proposal"),
        ("K|chain:accept:Q9", "not queued any more"),
        ("K|chain:dismiss:Q1", "not a proposal"),
        ("K|chain:add_item:IDEA_1", "not a proposal"),
        # Boy-Scout: a remove refused for a waiter said it was "the last queued entry".
        ("K|chain:remove:Q2", "so Q2 is not removed"),
    ])
    def test_what_is_not_offered_is_refused_with_why(self, home, key, needle):
        queue = _entries(("a", {}), ("b", {"mode": "propose"}), ("c", {}))
        queue.entries[2].waits_on = ["Q2"]
        why = _derive(home, key, queue)
        assert isinstance(why, str) and needle in why

    def test_the_old_verbs_still_derive_as_before(self, home):
        queue = _entries(("a", {}), ("b", {"mode": "propose"}))
        assert _derive(home, "K|chain:move_up:Q2", queue).argv[2:4] == ("move", "Q2")
        assert _derive(home, "K|chain:start:Q2", queue).argv[-2:] == ("--entry", "Q2")
        assert _derive(home, "K|chain:pause", queue).argv[-2:] == ("pause", KEY)
        assert "already the first" in _derive(home, "K|chain:move_up:Q1", queue)
        chainstep.pause(home, KEY, "x", NOW)
        assert "already paused" in _derive(home, "K|chain:pause", queue)


# -- the words: the card, its note, the fold, the rows, the sheets -------------------------


class TestTheCard:
    def test_a_proposal_offers_three_actions_and_says_what_it_is(self, home):
        view = _view(home, _entries(("fix it", {"mode": "propose"})),
                     ledger={KEY: {"proposed": _proposed("entry:Q1")}})
        card = _needs(view)[0]
        assert card["title"] == "fix it" and card["chain"] == KEY
        assert card["chips"] == [{"text": "Proposed by a session", "tone": "needs"}]
        assert card["note"] == "Not on the queue. It runs only if you take it."
        assert card["button"] is None
        assert card["actions"] == [
            {"text": "Add to queue…", "row": "K|chain:accept:Q1"},
            {"text": "Start now…", "row": "K|chain:start:Q1"},
            {"text": "Dismiss…", "row": "K|chain:dismiss:Q1"}]

    def test_under_a_followed_start_the_card_still_acts_and_says_why_not_start(self, home):
        queue = _entries(("IDEA_7", {"state": "started"}), ("x", {"mode": "propose"}))
        view = _view(home, queue, ledger={KEY: {"current": _current(),
                                                "proposed": _proposed("entry:Q2")}})
        card = next(c for c in _needs(view) if c["title"] == "x")
        assert [a["text"] for a in card["actions"]] == ["Add to queue…", "Dismiss…"]
        assert card["note"] == ("Not on the queue. It runs only if you take it. It cannot "
                                "start now: Heap is running other work.")

    def test_a_backlog_proposal_is_added_or_started(self, home):
        view = _view(home, ledger={KEY: {"proposed": _proposed("backlog:IDEA_9")}})
        card = _needs(view)[0]
        assert card["title"] == "Title of IDEA_9"
        assert card["actions"] == [
            {"text": "Add to queue…", "row": "K|chain:add_item:IDEA_9"},
            {"text": "Start now…", "row": "K|chain:start_item:IDEA_9"}]
        assert card["note"] == "Not on the queue. It runs only if you take it."

    def test_a_proposal_the_chain_setting_makes_says_it_is_queued(self, home):
        view = _view(home, _entries(("a", {})),
                     ledger={KEY: {"proposed": _proposed("queue:Q1")}})
        card = _needs(view)[0]
        assert card["note"] == "It is on the queue, but Heap starts it only when you do."
        assert [a["text"] for a in card["actions"]] == ["Start now…", "Dismiss…"]

    @pytest.mark.parametrize("token, chip", [
        ("queue:Q1", "Proposed from the queue"),
        ("entry:Q1", "Proposed from the queue"),
        ("backlog:IDEA_9", "Proposed from the backlog"),
    ])
    def test_what_the_chain_setting_proposes_names_no_session(self, home, token, chip):
        view = _view(home, _entries(("a", {"by": "backlog"})),
                     ledger={KEY: {"proposed": _proposed(token)}})
        assert _needs(view)[0]["chips"] == [{"text": chip, "tone": "needs"}]

    def test_a_page_that_may_not_act_draws_no_card_and_keeps_the_row(self, home):
        queue = _entries(("IDEA_7", {"state": "started"}), ("x", {"mode": "propose"}))
        view = _view(home, queue, acting=False, ledger={
            KEY: {"current": _current(), "proposed": _proposed("entry:Q2")}})
        assert view["summary"]["needs"] == 0
        assert view["chain"]["projects"][KEY]["proposed"] == [
            {"title": "x", "line": "Not on the queue. It runs only if you take it.",
             "actions": []}]

    def test_the_old_chip_and_pill_are_gone(self):
        words = json.dumps(panel.WORDS) + json.dumps(panel._CHAIN)
        assert '"Proposed"' not in json.dumps(panel._CHAIN)
        assert "From the queue: it starts only when you start it." not in words
        for text in ("Proposed by a session", "Not on the queue. It runs only if you take it.",
                     "Add to queue…", "Start now…", "Dismiss…",
                     "{n} more proposals from sessions"):
            assert text in panel.WORDS.values()


class TestAProposalOthersWaitFor:
    """The chain setting proposes it, another entry waits on it, and the chain follows a
    start: Dismiss… is what is left to press (BUG_287)."""

    def _view(self, home, entry=None, token="queue:Q2"):
        queue = _entries(("IDEA_7", {"state": "started"}), ("held", entry or {}), ("waiter", {}))
        queue.entries[2].waits_on = ["Q2"]
        if entry:
            queue.entries[1].put_off = entry.get("put_off")
        return _view(home, queue, ledger={KEY: {"proposed": _proposed(token),
                                                "current": _current()}})

    def test_its_card_and_its_row_can_dismiss_it(self, home):
        view = self._view(home)
        (card,) = _needs(view)
        assert (card["title"], [a["text"] for a in card["actions"]]) == ("held", ["Dismiss…"])
        assert card["note"].endswith("It cannot start now: Heap is running other work.")
        (row,) = view["chain"]["projects"][KEY]["proposed"]
        assert [a["text"] for a in row["actions"]] == ["Dismiss…"]

    @pytest.mark.parametrize("put_off, said", [
        ("2999-01-07", "You put it off until 7 January."), ("open", "You put it off until you look for it.")])
    @pytest.mark.parametrize("token", ["entry:Q2", "entry:Q9"])
    def test_one_put_off_is_no_card_and_not_counted_and_its_row_says_until_when(
            self, home, token, put_off, said):
        view = self._view(home, {"mode": "propose", "put_off": put_off}, token)
        assert not [g for g in view["groups"] if g["id"] == "needs"]
        assert view["summary"]["needs"] == 0
        assert "proposed" not in next(p for p in view["projects"] if p["id"] == KEY)["chain"]
        (row,) = view["chain"]["projects"][KEY]["proposed"]
        assert row["line"].endswith(said)
        assert "Dismiss…" in [a["text"] for a in row["actions"]]


class TestFolding:
    def _five(self, home, n=5):
        refs = [f"p{i}" for i in range(1, n + 1)]
        queue = _entries(*[(ref, {"mode": "propose"}) for ref in refs])
        return _view(home, queue, ledger={KEY: {"proposed": _proposed(
            *[f"entry:Q{i}" for i in range(1, n + 1)])}})

    def test_past_three_a_projects_proposals_fold_into_one_row(self, home):
        view = self._five(home)
        cards = _needs(view)
        assert [c["title"] for c in cards[:3]] == ["p1", "p2", "p3"]
        fold = cards[3]
        assert fold["kind"] == "fold" and fold["title"] == "2 more proposals from sessions"
        assert fold["line"] == "Heap" and fold["chain"] == KEY
        assert fold["actions"] == [] and fold["button"] is None
        assert len(cards) == 4 and view["summary"]["needs"] == 4

    def test_one_more_is_said_in_the_singular(self, home):
        fold = _needs(self._five(home, 4))[3]
        assert fold["title"] == "1 more proposal from a session"

    @pytest.mark.parametrize("own, title", [(4, "2 more proposals"), (3, "1 more proposal")])
    def test_a_fold_with_one_the_setting_made_names_no_session(self, home, own, title):
        queue = _entries(*[(f"p{n}", {"mode": "propose"}) for n in range(own)])
        view = _view(home, queue, ledger={KEY: {"proposed": _proposed(
            *[f"entry:Q{n}" for n in range(1, own + 1)], "backlog:IDEA_9")}})
        assert _needs(view)[3]["title"] == title

    def test_three_fold_nothing(self, home):
        assert not [c for c in _needs(self._five(home, 3)) if c.get("kind") == "fold"]


class TestTheChainScreenRows:
    def test_each_proposed_row_offers_the_same_three(self, home):
        queue = _entries(("a", {}), ("b", {"mode": "propose"}))
        screen = _view(home, queue)["chain"]["projects"][KEY]
        row = screen["proposed"][0]
        assert row["title"] == "b"
        assert row["line"] == "Not on the queue. It runs only if you take it."
        assert row["actions"] == [
            {"text": "Add to queue…", "row": "K|chain:accept:Q2"},
            {"text": "Start now…", "row": "K|chain:start:Q2"},
            {"text": "Dismiss…", "row": "K|chain:dismiss:Q2"}]
        assert "button" not in row

    def test_a_backlog_row_and_a_running_chain(self, home):
        queue = _entries(("IDEA_7", {"state": "started"}), ("x", {"mode": "propose"}))
        screen = _view(home, queue, ledger={KEY: {
            "current": _current(), "proposed": _proposed("backlog:IDEA_9")}})["chain"][
            "projects"][KEY]
        rows = {r["title"]: r for r in screen["proposed"]}
        assert [a["text"] for a in rows["Title of IDEA_9"]["actions"]] == ["Add to queue…"]
        assert [a["text"] for a in rows["x"]["actions"]] == ["Add to queue…", "Dismiss…"]
        assert rows["x"]["line"].endswith("It cannot start now: Heap is running other work.")


class TestTheSheets:
    def _words(self, home, key, queue=None, ledger=None):
        derived = _derive(home, key, queue, ledger=ledger)
        return panel.chain_confirm_words(derived.action, derived.name, derived.facts,
                                         derived.argv, derived.cwd, now=NOW)

    def test_add_to_queue(self, home):
        words = self._words(home, "K|chain:accept:Q1", _entries(("fix it", {"mode": "propose"})))
        assert words["title"] == "Add Q1 to the queue?"
        assert words["sentence"] == ("Makes Q1, fix it, an ordinary entry where it stands in "
                                     "Heap's queue, so the chain runs it in its turn. Nothing "
                                     "starts now.")
        assert words["button"] == "Add to queue" and words["destructive"] is False
        assert words["command"] == "invariant queue accept Q1 --if-queued-at 1"

    def test_add_a_backlog_item(self, home):
        words = self._words(home, "K|chain:add_item:IDEA_9",
                            ledger={KEY: {"proposed": _proposed("backlog:IDEA_9")}})
        assert words["title"] == "Add IDEA_9 to the queue?"
        assert words["sentence"] == ("Puts Title of IDEA_9 at the end of Heap's queue, so the "
                                     "chain runs it in its turn. Nothing starts now.")

    def test_dismiss(self, home):
        words = self._words(home, "K|chain:dismiss:Q1", _entries(("fix it", {"mode": "propose"})))
        assert words["title"] == "Dismiss Q1?"
        assert words["sentence"] == ("Takes Q1, fix it, off Heap's queue, so it never runs. A "
                                     "work item it came from stays open on the backlog.")
        assert words["button"] == "Remove from queue"

    @pytest.mark.parametrize("n, said", [(1, " Q2 no longer waits on it."), (2, " Q2, Q3 no longer wait on it.")])
    def test_dismiss_names_who_waits_no_longer(self, home, n, said):
        queue = _entries(("fix it", {"mode": "propose"}), *[(f"after {k}", {}) for k in range(n)])
        for entry in queue.entries[1:]:
            entry.waits_on = ["Q1"]
        assert self._words(home, "K|chain:dismiss:Q1", queue)["sentence"].endswith(f"on the backlog.{said}")

    @pytest.mark.parametrize("argv, deed", [
        (["invariant", "queue", "accept", "Q1", "--if-queued-at", "1"], "Add to queue"),
        (["invariant", "queue", "add", "IDEA_9"], "Add to queue"),
        (["invariant", "queue", "remove", "Q1", "--if-queued-at", "1"], "Remove from queue"),
        (["invariant", "queue", "move", "Q2", "--to", "1", "--if-queued-at", "2"], "Move up"),
        (["invariant", "oracle", "chain", "start", "K", "--item", "IDEA_9"], "Start session"),
    ])
    def test_each_deed_is_named(self, argv, deed):
        job = {"argv": argv, "kind": "run", "state": "done", "ok": True, "elapsed": 1.0}
        assert panel.result_words(job)["line"] == deed

    @pytest.mark.parametrize("argv", [
        ["invariant", "queue", "accept", "Q1"],
        ["invariant", "queue", "move", "Q1"],
        ["invariant", "queue", "move", "Q1", "--to", "x", "--if-queued-at", "1"],
    ])
    def test_an_unguarded_or_malformed_edit_is_not_a_known_step(self, argv):
        assert panel.step_words(argv) is None


# -- the server runs the derived step ---------------------------------------------------------


class TestTheServer:
    def test_add_to_queue_is_confirmed_and_runs_accept(self, chained):
        chained.queue = _entries(("a", {}), ("b", {"mode": "propose"}))
        shown = chained.remote.confirm(PHONE, "K|chain:accept:Q2")
        assert shown.status == 200, shown.body
        assert shown.body["words"]["title"] == "Add Q2 to the queue?"
        answer = chained.remote.act(PHONE, "K|chain:accept:Q2", shown.body["nonce"])
        assert answer.status == 202, answer.body
        argv, cwd, _ = chained.runner.calls[0]
        assert argv == ("invariant", "queue", "accept", "Q2", "--if-queued-at", "2")
        assert cwd == str(chained.root)
        assert answer.body["job"]["words"]["line"] == "Add to queue"

    def test_a_proposal_accepted_since_the_confirm_is_a_409(self, chained):
        chained.queue = _entries(("a", {}), ("b", {"mode": "propose"}))
        nonce = chained.remote.confirm(PHONE, "K|chain:accept:Q2").body["nonce"]
        chained.queue.entries[1].mode = None
        answer = chained.remote.act(PHONE, "K|chain:accept:Q2", nonce)
        assert answer.status == 409 and "not a proposal" in answer.body["error"]
        assert chained.runner.calls == []


# -- the page ---------------------------------------------------------------------------------


@needs_js
class TestThePage:
    def test_the_card_draws_its_grid_and_add_to_queue_opens_its_confirm(self, home):
        state = _page_state(home, _entries(("fix it", {"mode": "propose"})),
                            ledger={KEY: {"proposed": _proposed("entry:Q1")}})
        result = _run({"/api/state": [200, state], "/api/confirm": [200, _chain_confirm()]},
                      r"""
  const card = withClass(screen(), "chain-card")[0];
  const grid = withClass(card, "grid").length;
  const buttons = texts(card, "btn");
  const primary = texts(card, "primary");
  byText(card, "Add to queue…").fire("click");
  await settle();
  say({grid: grid, buttons: buttons, primary: primary, fetched: fetched.slice(-1)[0]});""")
        assert result["grid"] == 1
        assert result["buttons"] == ["Add to queue…", "Start now…", "Dismiss…", "Details"]
        assert result["primary"] == ["Add to queue…"]
        assert result["fetched"] == "/api/confirm?row=K%7Cchain%3Aaccept%3AQ1"

    def test_the_fold_row_opens_the_chain_screen(self, home):
        refs = [(f"p{i}", {"mode": "propose"}) for i in range(1, 6)]
        state = _page_state(home, _entries(*refs), ledger={KEY: {"proposed": _proposed(
            *[f"entry:Q{i}" for i in range(1, 6)])}})
        result = _run({"/api/state": [200, state]}, r"""
  const fold = withClass(screen(), "fold-row")[0];
  const title = texts(fold, "row-title");
  const line = texts(fold, "row-line");
  const chevrons = withClass(fold, "chevron").length;
  const cards = withClass(screen(), "chain-card").length;
  fold.fire("click");
  say({title: title, line: line, chevrons: chevrons, cards: cards,
       opened: texts(screen(), "detail-title"), pushed: history.state});""")
        assert result["title"] == ["2 more proposals from sessions"]
        assert result["line"] == ["Heap"] and result["chevrons"] == 1
        assert result["cards"] == 3
        assert result["opened"] == ["Heap"]
        assert result["pushed"] == {"screen": "chain", "key": KEY}

    def test_a_card_of_a_kind_the_page_does_not_name_is_a_full_card(self, home):
        state = _page_state(home, _entries(("fix it", {"mode": "propose"})),
                            ledger={KEY: {"proposed": _proposed("entry:Q1")}})
        _needs(state["view"])[0]["kind"] = "new"
        result = _run({"/api/state": [200, state]}, r"""
  say({titles: texts(screen(), "card-title"), buttons: texts(screen(), "btn")});""")
        assert result["titles"] == ["fix it"]
        assert result["buttons"] == ["Add to queue…", "Start now…", "Dismiss…", "Details"]

    def test_the_chain_screens_proposed_row_draws_its_pills(self, home):
        state = _page_state(home, _entries(("a", {}), ("b", {"mode": "propose"})))
        result = _run({"/api/state": [200, state], "/api/confirm": [200, _chain_confirm()]},
                      r"""
  withClass(screen(), "chain-open")[0].fire("click");
  const row = withClass(screen(), "proposal-row")[0];
  const pills = texts(row, "pill");
  withClass(row, "pill")[2].fire("click");
  await settle();
  say({pills: pills, line: texts(row, "row-line"), fetched: fetched.slice(-1)[0]});""")
        assert result["pills"] == ["Add to queue…", "Start now…", "Dismiss…"]
        assert result["line"] == ["Not on the queue. It runs only if you take it."]
        assert result["fetched"] == "/api/confirm?row=K%7Cchain%3Adismiss%3AQ2"


def test_an_item_on_the_backlog_is_queued_by_the_users_add(project, capsys):
    """What Add to queue… runs for a backlog proposal: the user's add, at the end."""
    item = _file(project, "A thing worth doing")
    assert main(["queue", "add", "a"]) == 0
    capsys.readouterr()
    assert main(["queue", "add", item, "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert [e["ref"] for e in out["entries"]] == ["a", item]
    assert out["entry"]["added_by"] == "user" and "mode" not in out["entry"]
