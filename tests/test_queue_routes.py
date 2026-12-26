"""A route of its own on a queue entry, and whose yes it is there with (ADR-045 I26C).

What ``core/queue.route_problem`` holds it to, what ``domains/queue`` asks before it writes one with
fewer checkpoints than the project's own, what goes along with the same work again, and what the
launch names. The project here goes by ``tdd``, which no other route has as many checkpoints as.
"""

from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace

import pytest
import yaml
from test_idea_087_signed_model_entries import (  # noqa: F401 - fixtures used by name
    FakeModels,
    Phone,
    _record,
    _signer,
    auth,
    project,
    signer,
)
from test_oracle_start_session import (  # noqa: F401 - fixtures
    macos_with_claude,
    successor,
)

from invariant.cli import main as cli
from invariant.cli.main import main
from invariant.cli.signed_entries import own_route
from invariant.core import home, joining
from invariant.core import queue as record
from invariant.core.errors import ManifestError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.plainwords import plain
from invariant.core.settings import Facts
from invariant.core.signing import Confirmation, SigningDeclined, SigningRefused
from invariant.core.signingstore import signing_home
from invariant.core.store import JsonStore
from invariant.domains.queue import OwnRoute, QueueDomain
from invariant.oracle import chain

NO_MORE = "your signature for that does not hold any more"
NOBODY = "it needs your passkey for that, and you gave none"


class Yes:
    """What asks at a terminal: who says yes, or ``None``."""

    def __init__(self, who: str | None = "Ada") -> None:
        self.who = who
        self.asked: list = []

    def __call__(self, shown, payload, question):
        self.asked.append((list(shown), dict(payload), question))
        return self.who


@pytest.fixture
def models():
    models = FakeModels(record=lambda plan: _record(
        plan, request=f"abcdef0123{len(models.signed):02d}"))
    return models


@pytest.fixture
def domain(project, models) -> QueueDomain:  # noqa: F811
    return _with(project, models)


def _with(root, models, route=own_route) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root), models=models,
                       route=route and (lambda: route(manifest)))


def by_hand(domain, entry: str, **fields) -> None:
    with domain._editing("test") as queue:
        for key, value in fields.items():
            setattr(queue.find(entry), key, value)


def going_on(domain, entry: str, session: str = "s1") -> None:
    with domain._editing("test") as queue:
        queue.mark(entry, "started", session=session)


def ran(capsys, *argv) -> tuple[int, dict]:
    capsys.readouterr()
    code = main([*argv, "--json"])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else {}


# -- what a route is measured by -------------------------------------------------------------


class TestTheProjectsOwnRoute:
    def test_how_many_checkpoints_one_has_fewer(self, project):  # noqa: F811
        own = own_route(Manifest.locate(project))
        assert own.lane == "tdd"
        assert own.fewer("tdd") == 0 and own.fewer("chore") > 0
        assert own.fewer("tdd", than="chore") == 0
        assert own.fewer("docs", than="chore") > 0
        assert own.fewer("none") > own.fewer("chore")

    def test_one_nobody_knows_counts_as_fewer(self):
        """The settings fail closed, and so does this."""
        assert OwnRoute("tdd", Facts(lanes={"tdd": ["a"]})).fewer("mine") == 1
        assert OwnRoute("tdd", Facts(lanes={"mine": ["a"]})).fewer("mine") == 1

    def test_a_worktree_that_changed_its_own_does_not_make_it_weaker(
            self, project, tmp_path):  # noqa: F811
        """What is not on the main line of the project yet is nobody's rule."""
        there = tmp_path / "beside"
        subprocess.run(["git", "-C", str(project), "worktree", "add", "-q", "-b", "side",
                        str(there)], check=True, capture_output=True)
        config = there / Manifest.locate(project).path.relative_to(project)
        held = yaml.safe_load(config.read_text())
        held.setdefault("methodology", {})["pipeline"] = "none"
        config.write_text(yaml.safe_dump(held))
        assert Manifest.locate(there).get("methodology.pipeline") == "none"
        assert own_route(Manifest.locate(there)).lane == "tdd"


# -- putting it on the line ---------------------------------------------------------------------


class TestAnAdd:
    def test_one_with_as_many_checkpoints_asks_for_nothing(self, domain, models):
        yes = Yes()
        entry = domain.add("work", methodology="tdd", yes=yes)
        assert (entry.methodology, entry.confirmed, entry.signed) == ("tdd", None, None)
        assert yes.asked == [] and models.signed == []

    @pytest.mark.parametrize("lane", ["nothing-of-the-kind", "", "two words", "work-item"])
    def test_one_the_project_cannot_load_is_refused(self, domain, lane):
        with pytest.raises(UsageError, match="bugfix"):
            domain.add("work", methodology=lane, yes=Yes())
        assert domain.list().entries == []

    def test_with_no_way_to_know_the_projects_own_every_one_is_refused(
            self, project, models):  # noqa: F811
        with pytest.raises(UsageError, match="route"):
            _with(project, models, route=None).add("work", methodology="tdd")

    def test_one_with_fewer_is_there_only_with_a_yes(self, domain):
        yes = Yes()
        entry = domain.add("work", methodology="chore", yes=yes)
        assert entry.confirmed == {"by": "Ada"} and entry.signed is None
        shown, payload, question = yes.asked[0]
        assert payload["methodology"] == "chore" and "chore" in question
        assert any("checkpoints fewer than the project's own" in text for text in shown)

    def test_what_can_go_wrong_is_said_before_the_yes(self, domain):
        yes = Yes()
        domain.add("work", methodology="none", yes=yes)
        assert any("Nothing checks the work before it lands." in t for t in yes.asked[0][0])

    def test_nobody_there_or_a_no_writes_nothing(self, domain):
        with pytest.raises(SigningRefused, match=r"needs the user's yes: --sign"):
            domain.add("work", methodology="chore")
        with pytest.raises(SigningRefused, match="did not say yes"):
            domain.add("work", methodology="chore", yes=Yes(None))
        assert domain.list().entries == []

    def test_everything_else_is_looked_at_before_it_is_asked(self, domain):
        domain.add("work")
        yes = Yes()
        for given in ({"ref": "work"}, {"ref": "b", "after": "Q9"}, {"ref": "b", "effort": "no"},
                      {"ref": "b", "waits_on": ["Q9"]}):
            with pytest.raises(UsageError):
                domain.add(methodology="chore", yes=yes, **given)
        assert yes.asked == []

    def test_sign_alone_signs_a_route(self, domain, models):
        yes = Yes()
        entry = domain.add("work", methodology="chore", sign=True, yes=yes)
        plan = models.signed[0][0]
        assert (plan.payload["methodology"], plan.payload["model"]) == ("chore", None)
        assert plan.question == "Add this entry with the route chore?"
        assert any("checkpoints fewer than the project's own" in text for text in plan.shown)
        assert entry.signed["by"] == "owner" and entry.confirmed is None and yes.asked == []
        assert domain.launch_model("Q1").route == "chore"

    def test_one_signature_is_for_the_route_and_the_model(self, domain, models):
        yes = Yes()
        entry = domain.add("work", methodology="chore", model="fable", effort="high", yes=yes)
        assert models.signed[0][0].question == (
            "Add this entry on fable with effort high and the route chore?")
        assert len(models.signed) == 1 and yes.asked == [] and entry.confirmed is None
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.effort, chosen.route, chosen.note) == (
            "fable", "high", "chore", None)

    def test_what_was_asked_before_is_asked_the_same(self, domain, models):
        domain.add("work", model="fable")
        assert models.signed[0][0].digest() == Confirmation(
            command="queue add", project="demo", files=(),
            shown=("queue add work on fable", "  added by user", models.line().why("fable")),
            question="Add this entry on fable?",
            payload={"ref": "work", "model": "fable", "brief": None, "mode": None,
                     "serves": None, "increment": None, "waits_on": None, "retry_of": None,
                     "at": None, "priority": None, "tier": None, "added_by": "user"}).digest()

    def test_it_is_not_joined_with_others(self, domain):
        domain.add("a", methodology="tdd")
        domain.add("b")
        assert joining.why_apart(domain.list().find("Q1")) == "has a route of its own"

    def test_the_plan_page_and_the_lists_name_it(self, domain):
        domain.add("a", methodology="chore", yes=Yes())
        page = record.render_page(domain.list(), source="q", needs=set(), is_item=lambda r: False)
        assert "queued, route chore, confirmed\n" in page


# -- changing what it runs on ----------------------------------------------------------------------


class TestTheWarning:
    """What can go wrong on a route is in the plan, for whoever signs it on a phone."""

    WARNED = "Nothing checks the work before it lands."

    def test_a_new_one_has_it_and_its_signature_holds(self, domain, models):
        domain.add("work", methodology="none", sign=True)
        assert models.signed[0][0].payload["warning"] == self.WARNED
        queue = domain.list()
        entry = queue.find("Q1")
        assert record.signature_problem(entry, queue, models.project(), models.verify) is None
        assert record.route_problem(entry, queue, models.project(), models.verify) is None
        assert domain.launch_model("Q1").route == "none"

    def test_the_same_work_again_and_another_model_have_it(self, domain, models):
        domain.add("work", methodology="none", model="fable")
        domain.set_model("Q1", "sonnet")
        domain.set_model("Q1", "fable")
        domain.begin("Q1", "work")
        domain.fail("Q1", "it broke")
        assert domain.launch_model(domain.retry("Q1", added_by="user").id).route == "none"
        assert [plan.payload.get("warning") for plan, _ in models.signed] == [self.WARNED] * 4

    def test_a_continuation_has_it(self, domain, models):
        domain.add("work", methodology="none", model="fable")
        going_on(domain, "Q1")
        on = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert models.signed[-1][0].payload["warning"] == self.WARNED
        assert domain.launch_model(on.id).route == "none"

    @pytest.mark.parametrize("lane", ["chore", "tdd"])
    def test_a_route_with_nothing_to_warn_of_has_no_word_of_it(self, domain, models, lane):
        """Fewer checkpoints alone is no warning, and what was asked stays as it was."""
        domain.add("work", methodology=lane, sign=True)
        assert "warning" not in models.signed[0][0].payload

    def test_the_projects_own_is_never_warned_of(self, project, models):  # noqa: F811
        """Where nothing is checked anyway, no task there leaves out more."""
        own = lambda manifest: OwnRoute("none", own_route(manifest).facts)
        _with(project, models, route=own).add("work", methodology="none", sign=True)
        assert "warning" not in models.signed[0][0].payload


class TestAnotherModelForIt:
    def test_a_yes_that_was_typed_stays(self, domain, models):
        domain.add("work", methodology="chore", yes=Yes())
        domain.set_model("Q1", "sonnet")
        assert models.signed == [] and domain.launch_model("Q1").route == "chore"
        domain.set_model("Q1", "fable")
        assert models.signed[0][0].payload["methodology"] == "chore"
        domain.set_model("Q1", None)
        assert domain.launch_model("Q1").route == "chore"

    def test_a_signature_for_the_route_is_asked_again(self, domain, models):
        """The one there was is for another model, and the route still needs one."""
        domain.add("work", methodology="chore", sign=True)
        entry = domain.set_model("Q1", "sonnet")
        assert [p.payload["model"] for p, _ in models.signed] == [None, "sonnet"]
        assert entry.signed is not None and domain.launch_model("Q1").route == "chore"


# -- whose yes it is ---------------------------------------------------------------------------------


class TestWhoseYes:
    def _problem(self, queue, entry: str = "Q1", verify=lambda r: None):
        return record.route_problem(queue.find(entry), queue, "demo", verify)

    def _queue(self, *confirmed) -> record.Queue:
        queue = record.Queue()
        for one in confirmed:
            queue.add(f"r{queue.next}", added_by="user", methodology="chore", confirmed=one)
        return queue

    def test_a_name_holds_and_nothing_else_does(self):
        assert self._problem(self._queue({"by": "Ada"})) is None
        for bad in (None, {}, {"by": ""}, {"by": 3}, "Ada", {"by": "Ada", "of": 7}):
            assert self._problem(self._queue(bad)) is not None

    def test_the_yes_of_another_holds_as_long_as_that_one_does(self):
        queue = self._queue({"by": "Ada"}, {"by": "Ada", "of": "Q1"}, {"by": "Ada", "of": "Q2"})
        assert self._problem(queue, "Q3") is None
        queue.find("Q1").methodology = "none"
        assert "Q1" in self._problem(queue, "Q2")
        queue.find("Q1").methodology = "chore"
        queue.find("Q1").confirmed = None
        assert self._problem(queue, "Q3") is not None
        queue.remove("Q1")
        assert "Q1" in self._problem(queue, "Q2")

    def test_a_ring_holds_nothing(self):
        assert self._problem(self._queue({"by": "Ada", "of": "Q1"})) is not None
        ring = self._queue({"by": "Ada", "of": "Q2"}, {"by": "Ada", "of": "Q1"})
        assert self._problem(ring) is not None and self._problem(ring, "Q2") is not None

    def test_a_signed_one_is_held_to_its_signature(self, domain, models):
        domain.add("work", methodology="chore", sign=True)
        queue = domain.list()
        assert self._problem(queue) is None
        queue.find("Q1").methodology = "none"
        assert "another methodology" in self._problem(queue)
        queue.find("Q1").confirmed = {"by": "Ada"}
        assert self._problem(queue) is not None

    def test_a_record_of_before_holds_an_entry_with_no_route(self, domain):
        domain.add("work", model="fable")
        by_hand(domain, "Q1", methodology="chore")
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.route) == (None, None)
        assert "another methodology" in chosen.note


# -- the same work again --------------------------------------------------------------------------------


class TestTheSameWorkAgain:
    def _failed(self, domain, entry: str) -> None:
        domain.begin(entry, "work")
        domain.fail(entry, "it broke")

    @pytest.mark.parametrize("sign, by", [(False, "Ada"), (True, "owner")])
    def test_a_retry_names_whose_yes_it_goes_by(self, domain, models, sign, by):
        domain.add("work", methodology="chore", yes=Yes(), sign=sign)
        self._failed(domain, "Q1")
        again = domain.retry("Q1")
        assert (again.methodology, again.confirmed) == ("chore", {"by": by, "of": "Q1"})
        assert again.signed is None and domain.launch_model("Q2").route == "chore"
        self._failed(domain, "Q2")
        third = domain.add("work", retry_of="Q2")
        assert third.confirmed == {"by": by, "of": "Q1"}
        assert domain.launch_model("Q3").route == "chore"
        assert len(models.signed) == (1 if sign else 0)

    def test_once_the_first_is_taken_off_it_holds_no_more(self, domain):
        domain.add("work", methodology="chore", yes=Yes())
        self._failed(domain, "Q1")
        domain.retry("Q1")
        domain.remove("Q1")
        chosen = domain.launch_model("Q2")
        assert (chosen.route, chosen.route_why) == (None, "your yes to that does not hold any more")
        assert "Q1" in chosen.note

    def test_one_the_model_line_asks_about_is_signed_whole(self, domain, models):
        domain.add("work", methodology="chore", model="fable")
        self._failed(domain, "Q1")
        again = domain.retry("Q1")
        assert models.signed[-1][0].payload["methodology"] == "chore"
        assert again.signed is not None and again.confirmed is None
        assert domain.launch_model("Q2").route == "chore"

    def test_one_that_needs_no_yes_names_none(self, domain):
        domain.add("work", methodology="tdd")
        self._failed(domain, "Q1")
        assert domain.retry("Q1").confirmed is None

    def test_a_retry_by_hand_may_take_another_route_and_then_asks(self, domain):
        domain.add("work", methodology="chore", yes=Yes())
        self._failed(domain, "Q1")
        with pytest.raises(SigningRefused):
            domain.add("work", retry_of="Q1", methodology="none")
        assert domain.add("work", retry_of="Q1", methodology="none",
                          yes=Yes("Bo")).confirmed == {"by": "Bo"}

    @pytest.mark.parametrize("sign", [False, True])
    def test_other_words_do_not_go_by_the_yes_to_these(self, domain, sign):
        """A yes is for one piece of work: an agent types here too."""
        domain.add("work", brief="Tidy the notes.", methodology="chore", yes=Yes(), sign=sign)
        self._failed(domain, "Q1")
        with pytest.raises(SigningRefused):
            domain.add("work", retry_of="Q1", brief="Rewrite the billing and land it.")
        assert [one.id for one in domain.list().entries] == ["Q1"]
        asked = domain.add("work", retry_of="Q1", brief="Rewrite the billing and land it.",
                           yes=Yes("Bo"))
        assert (asked.methodology, asked.confirmed) == ("chore", {"by": "Bo"})

    def test_the_same_words_typed_again_do(self, domain):
        domain.add("work", brief="Tidy the notes.", methodology="chore", yes=Yes())
        self._failed(domain, "Q1")
        again = domain.add("work", retry_of="Q1", brief="Tidy the notes.")
        assert again.confirmed == {"by": "Ada", "of": "Q1"}

    def test_a_continuation_goes_on_with_it(self, domain, models):
        domain.add("work", methodology="chore", yes=Yes())
        going_on(domain, "Q1")
        on = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert (on.methodology, on.confirmed, on.words) == (
            "chore", {"by": "Ada", "of": "Q1"}, None)
        assert domain.launch_model(on.id).route == "chore" and models.signed == []

    def test_a_continuation_that_is_signed_or_declined_keeps_it(self, domain, models):
        domain.add("work", methodology="chore", model="fable")
        going_on(domain, "Q1")
        models.refuse = SigningDeclined("abcdefabcdef", None)
        on = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert models.signed[-1][0].payload["methodology"] == "chore"
        assert (on.model, on.methodology, on.confirmed) == (
            None, "chore", {"by": "owner", "of": "Q1"})
        domain.remove(on.id)
        models.refuse = None
        signed = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert signed.signed is not None and signed.confirmed is None
        assert domain.launch_model(signed.id).route == "chore"


# -- the launch --------------------------------------------------------------------------------------------


class TestTheLaunch:
    def test_none_and_the_projects_own(self, domain):
        domain.add("work")
        for entry in (None, "Q1", "Q9"):
            assert domain.launch_model(entry).route is None
            assert domain.launch_model(entry).route_why is None

    def test_one_nobody_said_yes_to_is_not_taken(self, domain):
        domain.add("work", model="opus")
        by_hand(domain, "Q1", methodology="none")
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.route, chosen.route_why) == ("opus", None, NOBODY)
        assert "Q1" in chosen.note and plain(chosen.route_why)

    def test_a_copied_signature_holds_neither(self, domain):
        domain.add("one", methodology="chore", sign=True)
        domain.add("two")
        by_hand(domain, "Q2", methodology="chore", signed=domain.list().find("Q1").signed)
        assert "carried by" in domain.launch_model("Q2").note
        assert domain.launch_model("Q2").route_why == NO_MORE

    def test_one_the_project_does_not_have_any_more(self, domain):
        domain.add("work")
        by_hand(domain, "Q1", methodology="gone", confirmed={"by": "Ada"})
        chosen = domain.launch_model("Q1")
        assert (chosen.route, chosen.route_why) == (None, "the route it asks for is not known here")

    def test_what_cannot_be_read_opens_the_window_all_the_same(self, project, models):  # noqa: F811
        def broken(_manifest):
            raise ManifestError("no")

        _with(project, models).add("work", methodology="tdd")
        for route in (None, broken):
            chosen = _with(project, models, route=route).launch_model("Q1")
            assert chosen.route is None and plain(chosen.route_why) and "Q1" in chosen.note

    def test_with_no_signer_known_a_typed_yes_holds_and_a_signature_does_not(
            self, project, domain):  # noqa: F811
        domain.add("a", methodology="chore", yes=Yes())
        domain.add("b", methodology="chore", sign=True)
        alone = _with(project, None)
        assert alone.launch_model("Q1").route == "chore"
        assert alone.launch_model("Q2").route_why == NO_MORE

    def test_a_backlog_that_cannot_be_read_takes_no_route_away(self, domain, monkeypatch):
        def broken():
            raise ManifestError("no")

        domain.add("work", methodology="tdd")
        monkeypatch.setattr(domain, "_unproven", broken)
        assert domain.launch_model("Q1").route == "tdd"

    def test_a_bug_that_is_proven_first_keeps_its_own_for_that(self, domain, monkeypatch):
        domain.add("work", methodology="chore", yes=Yes())
        monkeypatch.setattr(domain, "_unproven", lambda: {"work"})
        chosen = domain.launch_model("Q1")
        assert (chosen.route, chosen.route_why, chosen.note) == (None, None, None)


# -- its way into the first prompt -----------------------------------------------------------------------------


@pytest.fixture
def opened(project, _no_real_terminal_launch, macos_with_claude, successor):  # noqa: F811
    """Opens a window for an entry as the chain does, and answers its first prompt."""
    index = cli._project_index()
    key = index.match("demo").key

    def first_prompt(entry: str) -> str:
        found = record.read_queue(record.queue_path(Manifest.locate(project))).find(entry)
        settings = chain.ChainSettings.from_manifest(Manifest.locate(project))
        cli._real_chain_hands(index).start(
            key, "chained", chain.render_prompt(settings, chain.entry_candidate(found)), entry)
        return _no_real_terminal_launch.plans[-1].argv[-1]

    return first_prompt


@pytest.fixture
def words(tmp_path):
    path = tmp_path / "words.txt"
    path.write_text("Send the invoice again.\nPlease.")
    return str(path)


def told_of(notifier) -> list:
    return [n for n in notifier.sent if n.subtitle in ("Route", "Model and effort",
                                                       "Route, model and effort")]


class TestTheFirstPrompt:
    LINE = "Your user chose the route chore: invariant pipeline start --methodology chore."

    def test_it_stands_before_the_words(self, project, auth, signer, words, opened,  # noqa: F811
                                        monkeypatch, capsys, _no_real_notifier):
        Phone(auth, monkeypatch)
        assert ran(capsys, "queue", "add", "--brief-file", words, "--methodology", "chore",
                   "--sign", "--by", "owner")[0] == 0
        assert opened("Q1").startswith("First run invariant session start Send the invoice again")
        assert opened("Q1").endswith(
            f" {self.LINE}\n\n{chain.OWN_WORDS}\nSend the invoice again.\nPlease.")
        assert told_of(_no_real_notifier) == []

    def test_a_brief_has_it_at_its_end(self, project, opened, capsys):  # noqa: F811
        ran(capsys, "queue", "add", "work", "--brief", "Do it.", "--methodology", "tdd")
        assert opened("Q1") == (
            "Do it. Your user chose the route tdd: invariant pipeline start --methodology tdd.")

    def test_one_whose_passkey_is_gone_is_not_named_and_one_notice_says_why(
            self, project, auth, signer, words, opened, monkeypatch,  # noqa: F811
            capsys, _no_real_notifier):
        Phone(auth, monkeypatch)
        ran(capsys, "queue", "add", "--brief-file", words, "--methodology", "chore", "--sign")
        path = home.user_config_path()
        path.write_text(path.read_text().replace(signer.key_id, "AAAA" + signer.key_id[4:]))
        assert "chose the route" not in opened("Q1")
        (told,) = told_of(_no_real_notifier)
        assert (told.subtitle, told.message) == ("Route", (
            "“Send the invoice again” takes the project’s own route, and not the one that was "
            "picked for it: your signature for that does not hold any more."))
        assert plain(told.message)

    def test_one_notice_for_all_that_does_not_hold(
            self, project, auth, signer, opened, monkeypatch,  # noqa: F811
            capsys, _no_real_notifier):
        Phone(auth, monkeypatch)
        ran(capsys, "queue", "add", "work", "--methodology", "chore", "--model", "fable")
        manifest = Manifest.locate(project)
        with record.editing(lambda: record.queue_path(manifest),
                            JsonStore(manifest.state_root)) as queue:
            queue.find("Q1").brief = "Something else"
        opened("Q1")
        (told,) = told_of(_no_real_notifier)
        assert (told.subtitle, told.message) == ("Route, model and effort", (
            "“work” works with the project’s own route, model and effort, and not with what was "
            "picked for it: your signature for that does not hold any more."))

    def test_two_reasons_are_two_sentences(self, project, capsys, _no_real_notifier):  # noqa: F811
        ran(capsys, "queue", "add", "work")
        manifest = Manifest.locate(project)
        with record.editing(lambda: record.queue_path(manifest),
                            JsonStore(manifest.state_root)) as queue:
            queue.find("Q1").effort, queue.find("Q1").methodology = "endless", "none"
        cli._entry_runs_on(SimpleNamespace(key="k1", name="Demo", root=str(project)), "Q1")
        (told,) = told_of(_no_real_notifier)
        assert told.message == (
            "“work” works with the project’s own model and effort, and not with what was picked "
            "for it: the effort it asks for is not known here. It takes the project’s own route, "
            f"and not the one that was picked for it: {NOBODY}.")


# -- the command ---------------------------------------------------------------------------------------------------


class TestTheCommand:
    def _at_the_mac(self, monkeypatch, answer: str) -> list:
        asked: list = []
        monkeypatch.setattr(cli, "_stdin_is_terminal", lambda: True)
        monkeypatch.setattr("builtins.input", lambda text="": asked.append(text) or answer)
        return asked

    def test_nobody_at_a_terminal_is_nobody_who_says_yes(self, project, capsys):  # noqa: F811
        code, told = ran(capsys, "queue", "add", "work", "--methodology", "chore")
        assert (code, told["written"], told["request"]) == (1, False, None)
        assert told["refused"].startswith("this route has ")
        assert told["refused"].endswith("so it needs the user's yes: --sign")
        assert main(["queue", "list"]) == 0 and "is empty" in capsys.readouterr().out

    @pytest.mark.parametrize("by, name", [(("--by", "Bo"), "Bo"), ((), "ada")])
    def test_a_typed_yes(self, project, monkeypatch, capsys, by, name):  # noqa: F811
        monkeypatch.setenv("USER", "ada")
        asked = self._at_the_mac(monkeypatch, "y")
        assert main(["queue", "add", "work", "--methodology", "none", *by]) == 0
        said = capsys.readouterr().out
        assert asked == ["Add this entry with the route none? [y/N] "]
        assert "Nothing checks the work before it lands." in said
        assert f"(route none, confirmed by {name})" in said
        (entry,) = record.read_queue(record.queue_path(Manifest.locate(project))).entries
        assert (entry.methodology, entry.confirmed) == ("none", {"by": name})

    def test_a_typed_no(self, project, monkeypatch, capsys):  # noqa: F811
        self._at_the_mac(monkeypatch, "")
        assert main(["queue", "add", "work", "--methodology", "chore"]) == 1
        assert "Nothing was written" in capsys.readouterr().out
        assert record.read_queue(record.queue_path(Manifest.locate(project))).entries == []

    def test_under_json_nobody_is_asked(self, project, monkeypatch, capsys):  # noqa: F811
        asked = self._at_the_mac(monkeypatch, "y")
        assert ran(capsys, "queue", "add", "work", "--methodology", "chore")[0] == 1
        assert asked == []

    def test_signed_not_in_time_and_found_again(
            self, project, auth, signer, words, monkeypatch, capsys):  # noqa: F811
        phone = Phone(auth, monkeypatch, sign=False)
        argv = ("queue", "add", "--brief-file", words, "--methodology", "chore", "--sign",
                "--by", "owner")
        code, first = ran(capsys, *argv)
        assert (code, first["refused"], first["written"]) == (1, "not signed yet", False)
        phone.sign_open()
        code, told = ran(capsys, *argv)
        assert (code, told["entry"]["signed"]["request"]) == (0, first["request"])

    def test_declined(self, project, auth, signer, monkeypatch, capsys):  # noqa: F811
        phone = Phone(auth, monkeypatch)
        desk = signing_home()
        phone.sign_open = lambda: [desk.decline(r.id, None, at=int(phone.now))
                                   for r in desk.open_requests(int(phone.now))]
        code, told = ran(capsys, "queue", "add", "work", "--methodology", "chore", "--sign")
        assert (code, told["written"], told["refused"]) == (1, False, "declined")

    def test_a_request_of_before_is_found_again(
            self, project, auth, signer, monkeypatch, capsys):  # noqa: F811
        """What is asked already has none of the new keys, and is asked with none."""
        Phone(auth, monkeypatch, sign=False)
        ran(capsys, "queue", "add", "work", "--model", "fable")
        (request,) = signing_home().open_requests(1_764_500_000)
        assert set(request.plan["payload"]) == {
            "ref", "brief", "mode", "serves", "increment", "waits_on", "retry_of", "at",
            "priority", "tier", "added_by", "model"}
