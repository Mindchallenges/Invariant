"""ADR-045 I18B, I26C: what a task may run on and which route it may take
(``cli/model_choices``), against real projects, the user's own file and the host's own
models and levels."""

from __future__ import annotations

import json

import pytest
import yaml
from test_oracle_scan import make_project

from invariant.cli import main as cli
from invariant.cli.model_choices import EntryChoices, Waiting, effort_words
from invariant.core.errors import StateError
from invariant.core.home import user_config_path
from invariant.core.machines import MACHINE_DIR
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.queue import parse, queue_digest, queue_path

DESK = EntryChoices(cli._queue_at)


@pytest.fixture
def root(tmp_path):
    return make_project(tmp_path, "Billing").root


def has(root, **host) -> None:
    writes(root, host=host)


def writes(root, **sections) -> None:
    path = root / MANIFEST_RELPATH
    path.write_text(yaml.safe_dump({**yaml.safe_load(path.read_text()), **sections}))


def signing(**keys) -> None:
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"version": 1, "signing": keys}))


def models(root, model, effort, **more):
    return DESK.models(root, Waiting(model, effort, **more))


def efforts(root, model, effort, **more):
    return DESK.efforts(root, Waiting(model, effort, **more))


def rows(picks) -> list[tuple]:
    return [(one.value, one.says, one.size) for one in picks]


def asks(picks) -> list[str | None]:
    return [one.value for one in picks if one.locked]


def now(picks) -> list[str | None]:
    return [one.value for one in picks if one.now]


class TestTheLists:
    def test_the_projects_own_is_first_and_not_there_twice(self, root):
        big, high = models(root, None, None), efforts(root, None, None)
        assert rows(big) == [
            (None, "Opus", "same"), ("sonnet", "Sonnet", "smaller"), ("fable", "Fable", "bigger")]
        assert rows(high) == [
            (None, "High", "same"), ("low", "Low", "smaller"), ("medium", "Medium", "smaller"),
            ("xhigh", "Extra high", "bigger"), ("max", "Highest", "bigger")]
        assert now(big) == now(high) == [None]
        assert (asks(big), asks(high)) == (["fable"], ["xhigh", "max"])

    def test_the_projects_own_is_what_the_project_says(self, root):
        has(root, window_model="sonnet", window_effort="max")
        assert rows(models(root, None, None))[:2] == [
            (None, "Sonnet", "same"), ("opus", "Opus", "bigger")]
        assert rows(efforts(root, None, None))[0] == (None, "Highest", "same")
        assert asks(efforts(root, None, None)) == []

    def test_one_that_is_never_used_is_there_only_where_the_task_has_it(self, root):
        has(root, forbidden_models=["sonnet"])
        assert [one.value for one in models(root, None, None)] == [None, "haiku", "fable"]
        found = models(root, "sonnet", None)
        assert [one.value for one in found] == [None, "haiku", "sonnet", "fable"]
        assert found[2].size == "bigger" and found[2].now

    def test_what_the_task_has_stands_in_its_place_whatever_it_is(self, root):
        assert [one.value for one in models(root, "opus", None)] == [
            None, "sonnet", "opus", "fable"]
        found = models(root, "claude-sonnet-4-5", None)
        assert rows(found)[1:3] == [
            ("sonnet", "Sonnet", "smaller"),
            ("claude-sonnet-4-5", "Claude Sonnet 4.5", "smaller")]
        assert now(found) == ["claude-sonnet-4-5"]
        assert rows(models(root, "llama", None))[-1] == ("llama", "Llama", "bigger")
        assert rows(efforts(root, None, "high"))[3] == ("high", "High", "same")
        assert [one.value for one in efforts(root, None, "endless")][-1] == "endless"

    def test_a_host_whose_levels_nobody_knows_offers_no_other_effort(self, root):
        """The queue would refuse each of them."""
        has(root, kind="another")
        assert rows(efforts(root, None, None)) == [(None, "High", "same")]
        assert [one.value for one in efforts(root, None, "low")] == [None, "low"]

    def test_a_lock_is_about_what_would_hold_with_the_other(self, root):
        """A task that keeps a signed model is signed anew for its effort."""
        assert asks(efforts(root, "fable", None)) == ["low", "medium", "xhigh", "max"]
        assert asks(models(root, "fable", None)) == []
        assert asks(models(root, None, "max")) == ["sonnet", "fable"]


    def test_where_the_signature_is_for_the_route_too_every_other_one_asks(self, root):
        assert asks(models(root, "opus", None, route_signed=True)) == [None, "sonnet", "fable"]
        assert asks(efforts(root, "opus", None, route_signed=True)) == [
            "low", "medium", "xhigh", "max"]
        found = DESK.weigh(root, Waiting(None, "max", route_signed=True), ("sonnet", "low"))
        assert (found.bigger, found.always, found.route_signed, found.asks) == (
            False, False, True, True)


class TestWhatAChangeNeeds:
    def weighed(self, root, was, becomes):
        found = DESK.weigh(root, Waiting(*was), becomes)
        return found.was, found.becomes, found.bigger, found.always

    def test_bigger_than_the_projects_own_asks(self, root):
        nothing = (None, None)
        assert self.weighed(root, nothing, ("sonnet", "low")) == (
            "Opus, high effort", "Sonnet, low effort", False, False)
        assert self.weighed(root, nothing, (None, "xhigh")) == (
            "Opus, high effort", "Opus, extra high effort", True, False)
        assert self.weighed(root, nothing, ("fable", None))[2:] == (True, True)
        assert self.weighed(root, ("fable", "max"), nothing)[2:] == (False, False)

    def test_what_the_task_had_before_does_not_count(self, root):
        has(root, window_model="sonnet")
        assert self.weighed(root, ("fable", None), ("opus", None)) == (
            "Fable, high effort", "Opus, high effort", True, False)

    def test_the_line_where_the_signature_starts_asks_by_itself(self, root):
        signing(minimum_model="sonnet")
        assert self.weighed(root, (None, None), ("sonnet", None))[2:] == (False, True)
        assert asks(models(root, None, None)) == ["sonnet", "fable"]
        assert self.weighed(root, ("sonnet", None), (None, "low"))[2:] == (False, False)

    def test_the_users_own_order_of_models_counts(self, root):
        signing(model_ladder=["fable", "opus", "sonnet"], minimum_model="sonnet")
        assert rows(models(root, None, None)) == [
            (None, "Opus", "same"), ("fable", "Fable", "smaller"), ("sonnet", "Sonnet", "bigger")]


class TestTheRoutes:
    """What a new task may take (I26C). One with fewer checkpoints is the smaller one."""

    def test_the_projects_own_is_first_then_as_the_settings_have_them(self, root):
        routes = DESK.routes(root)
        assert rows(routes)[:3] == [(None, "A new feature", "same"),
                                    ("spec-first", "A design first", "smaller"),
                                    ("bugfix", "A fix", "smaller")]
        assert asks(routes) == ["spec-first", "bugfix", "docs-project", "docs", "chore", "none"]
        assert [(one.value, one.warning) for one in routes if one.warning] == [
            ("none", "Nothing checks the work before it lands.")]
        assert now(routes) == [None]

    def test_one_with_more_checkpoints_asks_for_nothing(self, root):
        writes(root, methodology={"pipeline": "none"})
        routes = DESK.routes(root)
        assert rows(routes)[0] == (None, "No steps at all", "same")
        assert asks(routes) == [] and {one.size for one in routes[1:]} == {"bigger"}

    def test_a_route_of_the_projects_own_making_is_its_own(self, root):
        lane = root / "lanes" / "our-way.yaml"
        lane.parent.mkdir()
        lane.write_text((MACHINE_DIR / "chore.yaml").read_text().replace(
            "chore", "our-way", 1))
        writes(root, methodology={"pipeline": "our-way", "extra_machines": ["lanes"]})
        routes = DESK.routes(root)
        assert rows(routes)[0] == (None, "our-way", "same")
        assert "tdd" in [one.value for one in routes] and "tdd" not in asks(routes)

    def test_all_that_a_new_task_picks_is_weighed_together(self, root):
        found = DESK.weigh_all(root, "none", "fable", "low")
        assert (found.was, found.becomes) == (
            "A new feature, Opus, high effort", "No steps at all, Fable, low effort")
        assert (found.fewer, found.bigger, found.always, found.asks) == (True,) * 4
        assert found.warning == "Nothing checks the work before it lands."
        nothing = DESK.weigh_all(root, None, None, None)
        assert nothing.was == nothing.becomes and not nothing.asks and nothing.warning is None
        only = DESK.weigh_all(root, "chore", None, None)
        assert (only.asks, only.bigger, only.always) == (True, False, False)


class TestTheEntry:
    def queue(self, root, *entries) -> None:
        path = queue_path(Manifest.locate(root))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": 1, "next": 9, "entries": [
            {"added_by": "user", "ref": "work", **one} for one in entries]}))

    def test_as_it_is_now_with_the_queues_digest(self, root):
        self.queue(root, {"id": "Q1", "state": "queued", "model": "sonnet", "effort": "low"},
                   {"id": "Q2", "state": "done"}, {"id": "Q3", "state": "queued"})
        path = queue_path(Manifest.locate(root))
        digest = queue_digest(parse(json.loads(path.read_text()), "x"))
        assert DESK.waiting(root, "Q1") == Waiting("sonnet", "low", digest)
        assert DESK.waiting(root, "Q3") == Waiting(None, None, digest)

    @pytest.mark.parametrize(("fields", "signed"), [
        ({"signed": {"by": "Ada"}, "methodology": "chore"}, True),
        ({"signed": {"by": "Ada"}, "methodology": "tdd"}, False),
        ({"signed": {"by": "Ada"}}, False), ({"methodology": "chore"}, False),
        ({"confirmed": {"by": "Ada"}, "methodology": "chore"}, False)])
    def test_whether_its_signature_is_the_yes_to_its_route(self, root, fields, signed):
        """As the command decides it: only where the route needs one."""
        self.queue(root, {"id": "Q1", "state": "queued", **fields})
        assert DESK.waiting(root, "Q1").route_signed is signed

    def test_with_every_entry_joined_into_it(self, root):
        joined = [{"entry": "Q2", "ref": "IDEA_2"}, {"entry": "Q3", "ref": "sort", "brief": "Sort."}]
        self.queue(root, {"id": "Q1", "state": "queued", "joined": joined})
        assert list(DESK.waiting(root, "Q1").joined) == joined

    @pytest.mark.parametrize("entry", ["Q2", "Q9"])
    def test_one_that_does_not_wait_is_none(self, root, entry):
        self.queue(root, {"id": "Q2", "state": "started", "session": "s1"})
        assert DESK.waiting(root, entry) is None

    def test_a_queue_nobody_can_read_says_so(self, root):
        self.queue(root)
        queue_path(Manifest.locate(root)).write_text("{")
        with pytest.raises(StateError):
            DESK.waiting(root, "Q1")


@pytest.mark.parametrize(("level", "says"), [
    ("low", "Low"), ("xhigh", "Extra high"), ("max", "Highest"), ("another", "Another")])
def test_a_level_in_words(level, says):
    assert effort_words(level) == says
