"""A suggestion on the queue is put off, brought back and dismissed (BUG_287,
DEC_ADR_045_B287): the operations under the lock, and ``queue put-off`` and
``queue dismiss``. A refusal writes nothing."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest
from test_adr_027_inc3 import (  # noqa: F401 - a fixture used by name
    _domain,
    _file,
    project,
)
from test_queue_verbs import Shell, _refused

from invariant.cli.main import main
from invariant.core.queue import carried_reason, page_standing, queue_digest
from invariant.oracle import chain

TODAY = "2026-12-31"
NOON = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)


@pytest.fixture
def domain(project):  # noqa: F811
    """Q1 and Q2 are suggestions, Q2 waits for Q1; Q3 is a suggestion behind Q2; Q4 is on the
    line and waits for Q1 and for Q5, which is on it too."""
    domain = _domain(project)
    domain.today = lambda: TODAY
    domain.add("a", brief="Do a.", mode="propose")
    domain.add("b", mode="propose", waits_on=["Q1"])
    domain.add("c", mode="propose", waits_on=["Q2"])
    domain.add("d", waits_on=["Q1"])
    domain.add("e")
    domain.wait_on("Q4", ["Q1", "Q5"])
    return domain


def _waits(domain) -> dict:
    return {e.id: e.waits_on for e in domain.list().entries}


def _set(domain, **settings) -> None:
    """The project's own chain settings, as its manifest would have them."""
    held = domain.manifest.get
    domain.manifest.get = lambda key, *more: settings.get(key.rpartition(".")[2], held(key, *more)
                                                          ) if key.startswith("oracle.chain.") else held(key, *more)


class TestPutOff:
    @pytest.mark.parametrize("until", ["2027-01-01", "open"])
    def test_it_is_kept_on_the_entry_and_nothing_else_changes(self, domain, until):
        before = domain.list().find("Q1").to_dict()
        assert domain.put_off("Q1", until).put_off == until
        assert domain.list().find("Q1").to_dict() == {**before, "put_off": until}

    def test_it_is_brought_back(self, domain):
        domain.put_off("Q1", "open")
        assert domain.put_off("Q1", None).put_off is None
        _refused(domain, lambda: domain.put_off("Q1", None), "Q1 is not put off")

    def test_another_day_takes_the_place_of_the_first(self, domain):
        domain.put_off("Q1", "2027-01-07")
        assert domain.put_off("Q1", "2027-01-31").put_off == "2027-01-31"

    @pytest.mark.parametrize("entry, until, needle", [
        ("Q1", TODAY, "to come"), ("Q1", "2026-12-01", "to come"), ("Q1", "soon", "YYYY-MM-DD"),
        ("Q5", "2027-01-01", "Q5 is not a suggestion"), ("Q9", "2027-01-01", "no entry")])
    def test_a_refusal(self, domain, entry, until, needle):
        _refused(domain, lambda: domain.put_off(entry, until), needle)

    def test_taking_it_clears_it(self, domain):
        domain.put_off("Q1", "open")
        assert domain.accept("Q1").put_off is None

    def test_the_plan_page_says_it_and_is_the_queues(self, domain):
        page = domain.render().path
        domain.put_off("Q1", "2027\u201101\u201107".replace("\u2011", "-"))
        text = page.read_text(encoding="utf-8")
        assert "queued, proposed, put off until 2027\\-01\\-07" in text
        assert page_standing(text, domain.list()) == "current"


class TestWhatIsASuggestion:
    """One of the propose mode, or one the project's own setting offers."""

    @pytest.mark.parametrize("setting, by, may", [
        ("queue", "user", True), ("queue", "backlog", False),
        ("backlog", "backlog", True), ("backlog", "user", False)])
    def test_the_setting_that_offers_it_decides(self, domain, setting, by, may):
        with domain._editing("test") as queue:
            queue.find("Q5").added_by = by
        _set(domain, **{setting: "propose"})
        if may:
            assert domain.put_off("Q5", "open").put_off == "open"
        else:
            _refused(domain, lambda: domain.put_off("Q5", "open"), "not a suggestion")

    def test_one_that_runs_is_none_any_more(self, domain):
        domain.begin("Q1", "a")
        _refused(domain, lambda: domain.put_off("Q1", "open"), "Q1 is started")
        _refused(domain, lambda: domain.dismiss(["Q1"]), "Q1 is started")


class TestDismiss:
    def test_only_this_one_and_what_waited_for_it_goes_on_without(self, domain):
        gone, freed = domain.dismiss(["Q1"])
        assert ([e.id for e in gone], [e.id for e in freed]) == (["Q1"], ["Q2", "Q4"])
        assert _waits(domain) == {"Q2": None, "Q3": ["Q2"], "Q4": ["Q5"], "Q5": None}
        assert [e.mode for e in domain.list().entries] == ["propose", "propose", None, None]

    def test_all_of_them_at_once(self, domain):
        gone, freed = domain.dismiss(["Q1", "Q2", "Q3", "Q3"])
        assert ([e.id for e in gone], [e.id for e in freed]) == (["Q1", "Q2", "Q3"], ["Q4"])
        assert _waits(domain) == {"Q4": ["Q5"], "Q5": None}

    def test_one_that_is_no_suggestion_refuses_them_all(self, domain):
        _refused(domain, lambda: domain.dismiss(["Q1", "Q4"]), "Q4 is not a suggestion")

    def test_it_is_one_write_and_one_commit(self, domain):
        said = []
        domain.committer = type("Desk", (), {"commit": lambda self, paths, message: said.append(message)})()
        domain.dismiss(["Q1", "Q2"])
        assert len(said) == 1 and said[0].startswith("Queue: dismiss Q1, Q2")

    def test_once_the_queue_is_another_it_is_refused(self, domain):
        stale = queue_digest(domain.list())
        domain.put_off("Q3", "open", unchanged=stale)
        for act in (lambda: domain.dismiss(["Q1"], unchanged=stale),
                    lambda: domain.put_off("Q1", "open", unchanged=stale)):
            _refused(domain, act, "changed since this was confirmed")

    def test_what_waited_for_a_rest_that_went_to_it_waits_for_nothing_gone(self, domain):
        with domain._editing("test") as queue:
            queue.mark("Q5", "done", reason=carried_reason(["Q1"]))
        domain.dismiss(["Q1"])
        assert _waits(domain)["Q4"] is None


class TestADismissedItemDoesNotComeBackByItself:
    """From the dismissal to what the chain decides: neither the mirror nor the backlog's
    fallback takes it up, whatever ``oracle.chain.backlog`` says."""

    @pytest.fixture
    def item(self, domain):
        """An accepted idea, suggested, on a queue with nothing to start."""
        domain.remove_all(["Q1", "Q2", "Q3", "Q4", "Q5"])
        item = _file(domain.manifest.root, "Send the reminders")
        domain.items.transition(item, "accepted", reason="yes")
        domain.add(item, mode="propose")
        return item

    @staticmethod
    def decided(domain, item, backlog="auto"):
        return chain.decide(queue=domain.list(), ready=[chain.Ready(item, "Send the reminders", "accepted")],
                            settings=chain.ChainSettings(backlog=backlog), live=[], windows=0, now=NOON)

    @pytest.mark.parametrize("backlog", ["auto", "propose"])
    def test_nothing_is_to_start_before_it_nor_after(self, domain, item, backlog):
        assert self.decided(domain, item, backlog).candidate is None
        domain.dismiss([domain.list().entries[0].id])
        assert domain.list().dismissed == [item]
        verdict = self.decided(domain, item, backlog)
        assert (verdict.verdict, verdict.candidate, verdict.proposals) == ("idle", None, [])
        assert f"{item} was dismissed, so it is passed over" in verdict.reasons
        assert domain.mirror()["added"] == [] and domain.list().dismissed == [item]
        assert chain.by_hand(domain.list(), [chain.Ready(item, "x", "accepted")]) is None

    def test_it_comes_back_by_its_name(self, domain, item):
        domain.dismiss([domain.list().entries[0].id])
        ready = [chain.Ready(item, "Send the reminders", "accepted")]
        assert chain.backlog_candidate(domain.list(), ready, item).ref == item
        entry = domain.add(item)
        assert (entry.state, domain.list().dismissed) == ("queued", [])
        assert self.decided(domain, item).candidate.entry == entry.id

    def test_a_start_by_its_name_takes_the_no_back(self, domain, item):
        domain.dismiss([domain.list().entries[0].id])
        domain.begin(None, item)
        assert domain.list().dismissed == []

    def test_reopened_it_is_an_item_like_any_other(self, domain, item):
        domain.dismiss([domain.list().entries[0].id])
        domain.items.transition(item, "dropped", reason="no")
        domain.mirror()
        assert domain.list().dismissed == []

    def test_a_bug_that_went_back_to_the_backlog_still_has_its_way(self, domain, item):
        """``mirrored`` says that the mirror had it, and no more: once it is proven the fallback
        is how it comes back."""
        with domain._editing("test") as queue:
            queue._to_backlog(queue.entries[0].id)
        assert (domain.list().mirrored, domain.list().dismissed) == ([item], [])
        assert self.decided(domain, item).candidate.ref == item

    def test_a_label_leaves_the_item_it_serves_as_it_was(self, domain, item):
        entry = domain.add("one part of it", mode="propose", serves=item)
        domain.dismiss([entry.id])
        assert domain.list().dismissed == []

    def test_the_list_names_it(self, domain, item, capsys):
        assert main(["queue", "list"]) == 0
        assert "dismissed" not in capsys.readouterr().out
        assert main(["queue", "dismiss", domain.list().entries[0].id]) == 0
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        assert capsys.readouterr().out.rstrip().endswith(f"dismissed: {item}")
        assert main(["queue", "list", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["dismissed"] == [item]


class TestTheCommands:
    @pytest.fixture
    def shell(self, domain):
        return Shell(domain)

    @pytest.mark.parametrize("words, kept", [
        (("--until", "2027-01-07"), "2027-01-07"), (("--no-day",), "open")])
    def test_put_off(self, shell, words, kept):
        assert shell("put-off", "Q1", *words) == 0
        assert shell.domain.list().find("Q1").put_off == kept
        assert shell("put-off", "Q1", "--clear") == 0
        assert shell.domain.list().find("Q1").put_off is None

    @pytest.mark.parametrize("words", [(), ("--no-day", "--clear"), ("--until", "2027-01-07", "--no-day")])
    def test_one_of_the_three_is_named(self, shell, words):
        _refused(shell.domain, lambda: shell("put-off", "Q1", *words), "name one of the three")

    def test_dismiss_says_what_goes_and_what_waits_for_less(self, shell):
        digest = queue_digest(shell.domain.list())
        assert shell("dismiss", "Q1", "Q2", "--if-unchanged", digest) == 0
        payload, text = shell.out[-1]
        assert [e["id"] for e in payload["dismissed"]] == ["Q1", "Q2"]
        assert [e["id"] for e in payload["unwaited"]] == ["Q3", "Q4"]
        assert "dismissed Q1: a\ndismissed Q2: b\nQ3 waits on nothing\nQ4 waits on Q5" in text

    def test_from_the_command_line_and_the_list_says_until_when(self, project, capsys):  # noqa: F811
        assert main(["queue", "add", "a", "--propose"]) == 0
        assert main(["queue", "put-off", "Q1", "--until", "2999-01-07"]) == 0
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        assert "a [proposed] (put off until 2999-01-07)" in capsys.readouterr().out
        assert main(["queue", "put-off", "Q1", "--no-day"]) == 0
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        assert "a [proposed] (put off)" in capsys.readouterr().out
        assert main(["queue", "dismiss", "Q1", "--json"]) == 0
        assert json.loads(capsys.readouterr().out)["entries"] == []
