"""A queue entry's effort beside its model (ADR-045 increment 18, DEC_ADR_045_I18B).

The record (``core/queue``), what joins (``core/joining``), what is signed and what
the launch holds an entry to (``domains/queue``), and the signed route
(``cli/signed_entries``). The commands are in ``test_queue_verbs``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_idea_087_signed_model_entries import (  # noqa: F401 - fixtures used by name
    NOW,
    FakeModels,
    Phone,
    _config,
    _domain,
    _record,
    auth,
    project,
    signer,
)

from invariant.cli import main as cli_main
from invariant.cli.setting_wiring import RUN_ENV
from invariant.cli.signed_entries import CliEntryModels, NotSpent, refusal
from invariant.core import joining
from invariant.core import queue as record
from invariant.core.errors import ManifestError, StateError, UsageError
from invariant.core.manifest import Manifest
from invariant.core.plainwords import plain
from invariant.core.signing import Confirmation, SigningDeclined, SigningRefused
from invariant.core.signingstore import signing_home
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain

JOINED = [{"entry": "Q7", "ref": "Parts", "brief": "Split the parts."},
          {"entry": "Q8", "ref": "Rules"}]


@pytest.fixture
def models():
    return FakeModels(record=_record)


@pytest.fixture
def domain(project, models) -> QueueDomain:  # noqa: F811
    return _domain(project, models)


def _by_hand(domain: QueueDomain, entry_id: str, **fields) -> None:
    """The record as somebody changed it outside of every command."""
    with domain._editing("test") as queue:
        for key, value in fields.items():
            setattr(queue.find(entry_id), key, value)


def _failed(domain: QueueDomain, entry_id: str) -> None:
    domain.begin(entry_id, "work")
    domain.fail(entry_id, "it broke")


def _payload(models: FakeModels) -> dict:
    return dict(models.signed[-1][0].payload)


# -- the record --------------------------------------------------------------------------


class TestTheRecord:
    def test_an_effort_round_trips_and_is_left_out_unset(self, tmp_path):
        queue = record.Queue()
        queue.add("a", added_by="user", effort="high")
        queue.add("b", added_by="user")
        path = tmp_path / "queue.json"
        record.write_queue(path, queue)
        first, second = json.loads(path.read_text())["entries"]
        assert first["effort"] == "high" and "effort" not in second
        assert record.read_queue(path).entries[0].effort == "high"

    @pytest.mark.parametrize("effort", [3, "", "two words", ["high"]])
    def test_an_effort_that_is_not_one_word_is_refused_at_read(self, tmp_path, effort):
        path = tmp_path / "queue.json"
        path.write_text(json.dumps({"version": 1, "entries": [
            {"id": "Q1", "ref": "a", "effort": effort}]}))
        with pytest.raises(StateError, match="effort"):
            record.read_queue(path)

    def test_the_plan_page_names_it(self):
        queue = record.Queue()
        queue.add("a", added_by="user", model="opus", effort="max", signed={"by": "owner"})
        queue.add("b", added_by="user", effort="low")
        page = record.render_page(queue, source="docs/queue.json", needs=set(),
                                  is_item=lambda ref: False)
        assert "queued, model opus, effort max, signed\n" in page
        assert "queued, effort low\n" in page

    def test_an_entry_with_an_effort_of_its_own_is_not_joined(self):
        queue = record.Queue()
        queue.add("a", added_by="user", effort="high")
        queue.add("b", added_by="user")
        assert joining.why_apart(queue.find("Q1")) == "has an effort of its own"
        with pytest.raises(UsageError, match="has an effort of its own"):
            joining.join(queue, ["Q1", "Q2"])


# -- putting it on the line ----------------------------------------------------------------


class TestAnAdd:
    def test_an_effort_alone_asks_for_nothing(self, domain, models):
        entry = domain.add("work", effort="max")
        assert (entry.model, entry.effort, entry.signed) == (None, "max", None)
        assert models.signed == []

    def test_a_level_the_host_does_not_know_is_refused_with_its_levels(self, domain):
        with pytest.raises(UsageError, match="low, medium, high, xhigh, max"):
            domain.add("work", effort="extreme")
        assert domain.list().entries == []

    def test_a_host_with_no_levels_takes_none(self, domain, models):
        models.levels = ()
        with pytest.raises(UsageError, match="knows none"):
            domain.add("work", effort="high")

    def test_what_is_signed_names_both(self, domain, models):
        entry = domain.add("work", model="fable", effort="high")
        asked, _by = models.signed[0]
        assert (_payload(models)["model"], _payload(models)["effort"]) == ("fable", "high")
        assert asked.question == "Add this entry on fable with effort high?"
        assert entry.effort == "high" and entry.signed["by"] == "owner"

    def test_sign_asks_where_the_line_would_not(self, domain, models):
        entry = domain.add("work", effort="max", sign=True)
        asked, _by = models.signed[0]
        assert (_payload(models)["model"], _payload(models)["effort"]) == (None, "max")
        assert asked.question == "Add this entry with effort max?"
        assert not any("signing.minimum_model" in line for line in asked.shown)
        assert entry.signed["by"] == "owner"

    def test_sign_with_nothing_to_sign_is_refused(self, domain, models):
        with pytest.raises(UsageError, match="neither"):
            domain.add("work", sign=True)
        assert domain.list().entries == [] and models.signed == []

    def test_without_an_effort_the_plan_is_what_it_was(self, domain, models):
        """So a request that is open already, and a record that is kept, stay as they are."""
        domain.add("work", model="fable", brief="do it")
        asked, _by = models.signed[0]
        assert asked.digest() == Confirmation(
            command="queue add", project="demo", files=(),
            shown=("queue add work on fable", "  brief: do it", "  added by user",
                   models.line().why("fable")),
            question="Add this entry on fable?",
            payload={"ref": "work", "model": "fable", "brief": "do it", "mode": None,
                     "serves": None, "increment": None, "waits_on": None, "retry_of": None,
                     "at": None, "priority": None, "tier": None,
                     "added_by": "user"}).digest()


# -- changing it ---------------------------------------------------------------------------


class TestAChange:
    def test_what_is_not_named_stays(self, domain):
        domain.add("work", model="opus", effort="low")
        assert domain.set_model("Q1", effort="high").model == "opus"
        entry = domain.set_model("Q1", "sonnet")
        assert (entry.model, entry.effort) == ("sonnet", "high")
        entry = domain.set_model("Q1", None, None)
        assert (entry.model, entry.effort) == (None, None)

    def test_the_whole_is_signed_not_the_half_that_changed(self, domain, models):
        domain.add("work", model="fable", effort="low")
        first = domain.list().find("Q1").signed["request"]
        models.record = lambda plan: _record(plan, request="fedcba987654")
        entry = domain.set_model("Q1", effort="medium")
        assert _payload(models) == {"entry": "Q1", "ref": "work", "brief": None,
                                    "model": "fable", "effort": "medium"}
        assert entry.signed["request"] == "fedcba987654" != first

    def test_what_is_shown_says_from_what_to_what(self, domain, models):
        domain.add("work", model="opus")
        domain.set_model("Q1", "fable", "high")
        asked, _by = models.signed[0]
        assert asked.question == "Run Q1 on fable with effort high?"
        assert asked.shown[0] == ("queue model Q1 work: opus, the default effort to fable, "
                                  "effort high")

    def test_without_an_effort_the_plan_is_what_it_was(self, domain, models):
        domain.add("work", brief="do it")
        domain.set_model("Q1", "fable")
        asked, _by = models.signed[0]
        assert asked.digest() == Confirmation(
            command="queue model", project="demo", files=(),
            shown=("queue model Q1 work: the default model to fable", "  brief: do it",
                   models.line().why("fable")),
            question="Run Q1 on fable?",
            payload={"entry": "Q1", "ref": "work", "brief": "do it",
                     "model": "fable"}).digest()

    def test_every_task_joined_into_it_is_named(self, domain, models):
        """BUG_239: the request named the first of them alone."""
        domain.add("work")
        _by_hand(domain, "Q1", joined=JOINED)
        domain.set_model("Q1", "fable")
        asked, _by = models.signed[0]
        assert _payload(models)["joined"] == JOINED
        assert "  with Q7 Parts" in asked.shown and "  with Q8 Rules" in asked.shown
        assert domain.launch_model("Q1").model == "fable"
        _by_hand(domain, "Q1", joined=JOINED[:1])
        assert "joined" in domain.launch_model("Q1").note

    def test_below_the_line_a_signature_goes_with_what_it_was_for(self, domain):
        domain.add("work", model="fable")
        assert domain.set_model("Q1", "opus").signed is None

    def test_sign_keeps_one_below_the_line_too(self, domain, models):
        domain.add("work")
        entry = domain.set_model("Q1", "opus", "max", sign=True)
        assert entry.signed["by"] == "owner"
        assert domain.launch_model("Q1").effort == "max" and len(models.verified) == 1

    def test_sign_with_nothing_left_to_sign_is_refused(self, domain, models):
        domain.add("work", model="opus")
        with pytest.raises(UsageError, match="neither"):
            domain.set_model("Q1", None, None, sign=True)
        assert domain.list().find("Q1").model == "opus" and models.signed == []

    @pytest.mark.parametrize("had", [{}, {"model": "opus", "effort": "high"},
                                     {"model": "fable", "effort": "high"}])
    def test_a_change_that_changes_nothing_is_refused(self, domain, models, had):
        domain.add("work", **had)
        asked = len(models.signed)
        with pytest.raises(UsageError, match="nothing to change"):
            domain.set_model("Q1", had.get("model"), had.get("effort"))
        assert len(models.signed) == asked

    def test_the_same_again_signs_what_nobody_signed(self, domain, models):
        """Written by hand the model does not run, so asking for it is a change."""
        domain.add("work")
        _by_hand(domain, "Q1", model="fable")
        assert domain.set_model("Q1", "fable").signed["by"] == "owner"
        domain.add("other", effort="max")
        assert domain.set_model("Q2", effort="max", sign=True).signed["by"] == "owner"

    def test_another_queue_than_the_one_asked_about_refuses(self, domain, models):
        domain.add("work")
        digest = record.queue_digest(domain.list())
        domain.add("other")
        with pytest.raises(UsageError, match="changed since this was confirmed"):
            domain.set_model("Q1", "fable", unchanged=digest)
        assert models.signed == []
        domain.set_model("Q1", "opus", unchanged=record.queue_digest(domain.list()))

    @pytest.mark.parametrize("edit, holds", [
        (lambda d: d.add("other"), True),
        (lambda d: _by_hand(d, "Q1", brief="another"), False),
        (lambda d: _by_hand(d, "Q1", effort="low"), False),
        (lambda d: _by_hand(d, "Q1", model="sonnet"), False),
        (lambda d: _by_hand(d, "Q1", joined=JOINED), False),
        (lambda d: d.begin("Q1", "work"), False),
        (lambda d: d.remove("Q1"), False)])
    def test_the_entry_must_still_be_what_was_signed(self, domain, models, edit, holds):
        """Asked before the signature is spent, and once more under the lock."""
        domain.add("work", brief="first")
        said = []

        def meanwhile(plan):
            assert models.ready() is None
            edit(domain)
            said.append(models.ready())
            return _record(plan)

        models.record = meanwhile
        digest = record.queue_digest(domain.list())
        if holds:
            assert domain.set_model("Q1", "fable", unchanged=digest).model == "fable"
            assert said == [None]
            return
        with pytest.raises(UsageError, match="Q1 .*nothing was written"):
            domain.set_model("Q1", "fable", unchanged=digest)
        assert said[0].startswith("Q1 ")
        assert not any(e.model == "fable" for e in domain.list().entries)


# -- doing it again and going on --------------------------------------------------------------


class TestTheSameWorkAgain:
    def test_a_retry_keeps_the_effort_and_asks_for_nothing_below_the_line(self, domain, models):
        domain.add("work", model="opus", effort="max", sign=True)
        _failed(domain, "Q1")
        again = domain.retry("Q1")
        assert (again.model, again.effort, again.signed) == ("opus", "max", None)
        assert len(models.signed) == 1
        assert domain.launch_model(again.id).effort == "max"

    def test_a_retry_the_line_asks_about_is_signed_whole(self, domain, models):
        domain.add("work", model="fable", effort="high")
        _failed(domain, "Q1")
        _by_hand(domain, "Q1", joined=JOINED)
        again = domain.retry("Q1")
        assert _payload(models)["effort"] == "high" and _payload(models)["joined"] == JOINED
        assert models.signed[-1][0].question == "Try this again on fable with effort high?"
        models.verify = lambda record: None
        assert again.signed["by"] == "owner"

    @pytest.mark.parametrize("given, kept", [({}, "low"), ({"effort": "high"}, "high")])
    def test_a_retry_added_by_hand_takes_it_where_none_is_given(self, domain, given, kept):
        domain.add("work", effort="low")
        _failed(domain, "Q1")
        assert domain.add("work", retry_of="Q1", **given).effort == kept

    def _on(self, domain, **had) -> None:
        domain.add("work", **had)
        with domain._editing("test") as queue:
            queue.mark("Q1", "started", session="s1")

    def test_a_continuation_keeps_it(self, domain, models):
        self._on(domain, model="opus", effort="max")
        going_on = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert (going_on.model, going_on.effort, going_on.signed) == ("opus", "max", None)
        assert models.signed == []

    def test_a_continuation_with_an_effort_alone_keeps_it(self, domain):
        self._on(domain, effort="low")
        assert domain.add_continuation("s1", "the-task-s1", "resume it").effort == "low"

    def test_a_declined_one_goes_on_with_the_projects_own_of_both(self, domain, models):
        self._on(domain, model="fable", effort="max")
        assert _payload(models)["effort"] == "max"
        models.refuse = SigningDeclined("abcdefabcdef", "too much")
        going_on = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert _payload(models) == {"resumes": "s1", "ref": "the-task-s1",
                                    "brief": "resume it", "model": "fable", "effort": "max"}
        assert (going_on.model, going_on.effort) == (None, None)
        assert going_on.reason.endswith("it runs on the default model and effort")


# -- the launch ------------------------------------------------------------------------------


class TestTheLaunch:
    def test_no_entry_and_an_entry_with_neither_run_as_the_project_has_it(self, domain):
        domain.add("work")
        for entry in (None, "Q1", "Q9"):
            chosen = domain.launch_model(entry)
            assert (chosen.model, chosen.effort, chosen.note) == (None, None, None)

    @pytest.mark.parametrize("had", [
        {"effort": "max"}, {"model": "opus", "effort": "max"}, {"model": "fable", "effort": "low"}])
    def test_it_runs_on_both(self, domain, had):
        domain.add("work", **had)
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.effort, chosen.note) == (
            had.get("model"), had["effort"], None)

    @pytest.mark.parametrize("edited, why", [
        ({"effort": "max"}, "another effort"), ({"effort": None}, "another effort"),
        ({"model": "sonnet"}, "another model"), ({"model": None}, "another model")])
    def test_a_signed_one_below_the_line_edited_by_hand_runs_on_neither(self, domain, edited,
                                                                       why):
        domain.add("work", model="opus", effort="high", sign=True)
        _by_hand(domain, "Q1", **edited)
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.effort) == (None, None)
        assert why in chosen.note
        assert chosen.note.endswith("so it runs on the default model and effort")

    def test_a_record_from_before_holds_an_entry_with_no_effort_alone(self, domain):
        domain.add("work", model="fable")
        assert "effort" not in domain.list().find("Q1").signed["record"]["plan"]["payload"]
        assert domain.launch_model("Q1").model == "fable"
        _by_hand(domain, "Q1", effort="max")
        assert "another effort" in domain.launch_model("Q1").note

    def test_an_effort_nobody_signed_runs_where_no_line_asks(self, domain):
        domain.add("work", model="opus")
        _by_hand(domain, "Q1", effort="max")
        assert domain.launch_model("Q1").effort == "max"

    def test_a_level_the_host_does_not_know_opens_the_window_all_the_same(self, domain):
        domain.add("work", model="opus")
        _by_hand(domain, "Q1", effort="extreme")
        chosen = domain.launch_model("Q1")
        assert (chosen.model, chosen.effort) == (None, None) and "extreme" in chosen.note
        assert chosen.why == "the effort it asks for is not known here"

    def test_with_no_line_in_force_neither_runs(self, project, domain):  # noqa: F811
        domain.add("work", effort="max")
        chosen = _domain(project).launch_model("Q1")
        assert chosen.effort is None and "no model line" in chosen.note
        assert chosen.why == "what needs your passkey is not known here"

    @pytest.mark.parametrize("signed, why", [
        (True, "your signature for that does not hold any more"),
        (False, "it needs your passkey for that, and you gave none")])
    def test_why_is_said_in_words_for_a_person_too(self, domain, signed, why):
        domain.add("work", **({"model": "opus", "sign": True} if signed else {}))
        _by_hand(domain, "Q1", model="fable")
        chosen = domain.launch_model("Q1")
        assert chosen.why == why and plain(why) and "Q1" in chosen.note

    def test_what_cannot_be_read_is_no_reason_against_the_user(self, domain, models, monkeypatch):
        def broken():
            raise ManifestError("the user config cannot be read")

        domain.add("work", model="opus")
        monkeypatch.setattr(models, "line", broken)
        assert domain.launch_model("Q1").why == "what you allowed for it could not be read"


# -- the signed route -------------------------------------------------------------------------


@pytest.fixture
def announced(monkeypatch) -> list:
    sent: list = []
    monkeypatch.setattr(cli_main, "_signing_announce", sent.append)
    return sent


def _real(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root),
                       models=CliEntryModels(manifest))


class TestTheSignedRoute:
    def test_the_hosts_own_levels(self, project):  # noqa: F811
        assert CliEntryModels(Manifest.locate(project)).efforts() == (
            "low", "medium", "high", "xhigh", "max")

    def test_a_host_with_no_adapter_names_none(self):
        class Other:
            def get(self, key, default=None):
                return "other" if key == "host.kind" else default

        assert CliEntryModels(Other()).efforts() == ()

    def test_a_signed_effort_holds_at_the_launch(self, project, auth, signer,  # noqa: F811
                                                 monkeypatch, announced):
        Phone(auth, monkeypatch)
        domain = _real(project)
        domain.add("work")
        entry = domain.set_model("Q1", effort="max", sign=True)
        assert entry.signed["by"] == "owner" and len(announced) == 1
        assert domain.launch_model("Q1").effort == "max"

    def test_the_pages_own_run_is_on_its_request_and_nobody_is_told(
            self, project, auth, signer, monkeypatch, announced):  # noqa: F811
        """Its user is looking at it."""
        Phone(auth, monkeypatch, sign=False)
        monkeypatch.setenv(RUN_ENV, "a1b2")
        domain = _real(project)
        domain.add("work")
        with pytest.raises(SigningRefused, match="not signed yet"):
            domain.set_model("Q1", "fable")
        (request,) = signing_home().open_requests(int(NOW))
        assert request.run == "a1b2" and announced == []

    def test_a_signature_for_what_changed_meanwhile_is_not_spent(
            self, project, auth, signer, monkeypatch, announced, capsys):  # noqa: F811
        phone = Phone(auth, monkeypatch)
        domain = _real(project)
        domain.add("work", brief="first")
        sign = phone.sign_open

        def then_somebody_edits() -> None:
            sign()
            _by_hand(domain, "Q1", brief="another")

        phone.sign_open = then_somebody_edits
        with pytest.raises(NotSpent) as raised:
            domain.set_model("Q1", "fable")
        assert domain.list().find("Q1").model is None
        (request,) = signing_home().open_requests(int(phone.now))
        assert raised.value.request == request.id
        assert signing_home().signature(request.id) is not None
        args = type("Args", (), {"json": True})()
        assert refusal(args, raised.value) == 1
        said = json.loads(capsys.readouterr().out)
        assert said["refused"] == "Q1 changed while this was asked"
        assert (said["written"], said["request"]) == (False, request.id)

    def test_with_no_signer_it_says_so_for_an_effort_too(self, project):  # noqa: F811
        _config()
        domain = _real(project)
        with pytest.raises(SigningRefused, match="no signer is registered"):
            domain.add("work", effort="max", sign=True)
        assert domain.list().entries == []
