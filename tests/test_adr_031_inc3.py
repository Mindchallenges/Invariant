"""ADR-031 increment 3: a session's follow-up by rank, and session handoff deprecated.

D10 (ruling 9): ``invariant queue add`` run by a session, with no ``--at``,
places its entry by rank among the queued ranked entries (the mirror's and
those placed by rank), and a free label names its priority. D11 (ruling 10):
``session handoff`` prints a deprecation line and no shipped text names it.
The design readings are :need:`DEC_ADR_031_I3`'s.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from invariant.cli.main import main
from invariant.core import manifest as manifest_module
from invariant.core import queue as queue_record
from invariant.core.errors import UsageError
from invariant.core.manifest import Manifest
from invariant.core.queue import BACKLOG, Queue, rank_key
from invariant.core.store import JsonStore
from invariant.domains.queue import QueueDomain

SESSION = "abcd1234"
DATA = Path(manifest_module.__file__).resolve().parent.parent / "data"


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _set_chain(root, mirror=True)
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


def _set_chain(root: Path, **values) -> None:
    path = root / ".claude" / "invariant.yaml"
    text = path.read_text(encoding="utf-8")
    lines = ["oracle:", "  chain:"] + [f"    {k}: {json.dumps(v)}" for k, v in values.items()]
    path.write_text(text + "\n" + "\n".join(lines) + "\n", encoding="utf-8")


def _domain(root: Path) -> QueueDomain:
    manifest = Manifest.locate(root)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


def _file(root: Path, title: str, tier=None, priority=None, item_type="idea") -> str:
    argv = ["item", "new", item_type, "--title", title, "--json"]
    if tier is not None:
        argv += ["--field", f"tier={tier}"]
    if priority is not None:
        argv += ["--field", f"priority={priority}"]
    assert main(argv) == 0
    return _domain(root).items.list()[-1].id


def _refs(root: Path) -> list[str]:
    return [e.ref for e in _domain(root).list().entries]


def _out(capsys) -> dict:
    return json.loads(capsys.readouterr().out)


# -- the record ---------------------------------------------------------------


class TestTheRecord:
    def test_rank_and_placed_are_left_out_while_unset(self):
        entry = Queue().add("a label", added_by="user")
        body = entry.to_dict()
        assert "rank" not in body and "placed" not in body

    def test_rank_and_placed_round_trip_beside_unknown_keys(self, tmp_path):
        path = tmp_path / "queue.json"
        path.write_text(json.dumps({
            "version": 1, "next": 2,
            "entries": [{"id": "Q1", "ref": "a label", "added_by": SESSION,
                         "state": "queued", "rank": {"tier": 2, "priority": "high"},
                         "placed": "rank", "later": {"kept": True}}],
        }), encoding="utf-8")
        queue_record.write_queue(path, queue_record.read_queue(path))
        row = json.loads(path.read_text(encoding="utf-8"))["entries"][0]
        assert row["rank"] == {"tier": 2, "priority": "high"}
        assert row["placed"] == queue_record.RANK and row["later"] == {"kept": True}


class TestRanksAfter:
    def test_between_items_the_id_breaks_a_tie(self):
        ten, nine = rank_key("IDEA_10", 1, "high"), rank_key("IDEA_9", 1, "high")
        assert queue_record.ranks_after(ten, nine)
        assert not queue_record.ranks_after(nine, ten)

    def test_a_label_ties_with_an_item_of_its_tier_and_priority(self):
        label = queue_record.label_key(1, "high")
        assert not queue_record.ranks_after(label, rank_key("IDEA_1", 1, "high"))
        assert not queue_record.ranks_after(rank_key("IDEA_1", 1, "high"), label)
        assert queue_record.ranks_after(label, rank_key("IDEA_1", 1, "medium")) is False
        assert queue_record.ranks_after(rank_key("IDEA_1", 1, "medium"), label)

    def test_an_untiered_label_ranks_after_the_tiered_items_of_its_priority(self):
        """The priority comes first since ADR-045 ruling 46."""
        untiered = queue_record.label_key(None, "high")
        assert queue_record.ranks_after(untiered, rank_key("IDEA_1", 9, "high"))
        assert queue_record.ranks_after(rank_key("IDEA_1", 1, "medium"), untiered)

    def test_last_ranks_after_everything_and_ties_with_itself(self):
        assert queue_record.ranks_after(queue_record.LAST, rank_key("IDEA_1", None, None))
        assert queue_record.ranks_after(queue_record.LAST, queue_record.label_key(None, None))
        assert not queue_record.ranks_after(queue_record.LAST, queue_record.LAST)


# -- the domain ---------------------------------------------------------------


class TestASessionsAddByRank:
    def test_a_label_goes_before_the_first_ranked_entry_that_ranks_after_it(self, project):
        domain = _domain(project)
        domain.add("by hand")
        top = _file(project, "top", tier=1, priority="high")
        low = _file(project, "low", tier=3, priority="low")
        domain.mirror()
        entry = domain.add("follow-up", added_by=SESSION, priority="high", tier=2)
        assert _refs(project) == ["by hand", top, "follow-up", low]
        assert (entry.placed, entry.rank) == (queue_record.RANK, {"tier": 2, "priority": "high"})

    def test_hand_queued_and_started_entries_are_never_ranked_against(self, project):
        domain = _domain(project)
        low = _file(project, "low", tier=5, priority="low")
        domain.mirror()
        domain.mark("Q1", "started")
        domain.add("by hand", at=None)
        domain.add("follow-up", added_by=SESSION, priority="high", tier=1)
        assert _refs(project) == [low, "by hand", "follow-up"]

    def test_the_oracles_entries_are_never_ranked_against(self, project):
        domain = _domain(project)
        failed = domain.begin(None, "work")
        domain.fail(failed, "it broke")
        domain.add("work", retry_of=failed)
        domain.add("follow-up", added_by=SESSION, priority="high", tier=0)
        assert [e.ref for e in domain.list().entries][-1] == "follow-up"

    def test_a_work_item_ranks_by_its_own_fields(self, project):
        domain = _domain(project)
        first = _file(project, "first", tier=1, priority="high")
        third = _file(project, "third", tier=3, priority="medium")
        domain.mirror()
        second = _file(project, "second", tier=2, priority="medium")
        entry = domain.add(second, added_by=SESSION, priority="low", tier=9)
        assert _refs(project) == [first, second, third]
        assert entry.rank == {"tier": "2", "priority": "medium"}

    def test_an_equal_rank_goes_behind_the_entries_already_there(self, project):
        domain = _domain(project)
        item = _file(project, "same", tier=1, priority="high")
        domain.mirror()
        domain.add("one", added_by=SESSION, priority="high", tier=1)
        domain.add("two", added_by=SESSION, priority="high", tier=1)
        assert _refs(project) == [item, "one", "two"]

    def test_a_label_takes_the_tier_of_the_item_it_serves(self, project):
        domain = _domain(project)
        served = _file(project, "served", tier=1, priority="low")
        later = _file(project, "later", tier=2, priority="high")
        domain.mirror()
        domain.remove(domain.list().serving(served).id)
        entry = domain.add("inc 1", added_by=SESSION, priority="high", serves=served)
        assert entry.rank == {"tier": "1", "priority": "high"}
        assert _refs(project) == ["inc 1", later]

    def test_a_label_with_no_tier_ranks_after_the_tiered_items_of_its_priority(self, project):
        domain = _domain(project)
        tiered = _file(project, "tiered", tier=9, priority="high")
        untiered = _file(project, "untiered", priority="low")
        domain.mirror()
        domain.add("follow-up", added_by=SESSION, priority="high")
        assert _refs(project) == [tiered, "follow-up", untiered]

    def test_a_free_label_without_a_priority_is_refused(self, project):
        with pytest.raises(UsageError, match="--priority"):
            _domain(project).add("follow-up", added_by=SESSION)
        assert not (project / "docs/queue.json").exists()

    def test_at_places_exactly_and_still_needs_the_priority(self, project):
        domain = _domain(project)
        domain.add("a")
        domain.add("b")
        with pytest.raises(UsageError, match="--priority"):
            domain.add("follow-up", added_by=SESSION, at=1)
        entry = domain.add("follow-up", added_by=SESSION, at=1, priority="low")
        assert _refs(project) == ["follow-up", "a", "b"]
        assert entry.placed is None and entry.rank == {"tier": None, "priority": "low"}

    def test_a_users_add_appends_and_refuses_rank_flags(self, project):
        domain = _domain(project)
        _file(project, "late", tier=9, priority="low")
        domain.mirror()
        assert domain.add("by hand").placed is None
        assert _refs(project)[-1] == "by hand"
        for flags in ({"priority": "high"}, {"tier": 1}):
            with pytest.raises(UsageError, match="appends"):
                domain.add("other", **flags)

    @pytest.mark.parametrize("flags", [{"priority": "urgent"}, {"priority": "high", "tier": True},
                                       {"priority": "high", "tier": "2"}])
    def test_bad_flags_are_refused(self, project, flags):
        with pytest.raises(UsageError):
            _domain(project).add("follow-up", added_by=SESSION, **flags)
        assert not (project / "docs/queue.json").exists()

    def test_a_rank_that_is_not_an_object_ranks_last(self, project):
        domain = _domain(project)
        domain.add("odd", added_by=SESSION, priority="high", tier=1)
        raw = json.loads((project / "docs/queue.json").read_text(encoding="utf-8"))
        raw["entries"][0]["rank"] = "nonsense"
        (project / "docs/queue.json").write_text(json.dumps(raw), encoding="utf-8")
        domain.add("follow-up", added_by=SESSION, priority="low", tier=9)
        assert _refs(project) == ["follow-up", "odd"]


def _worktree(project: Path, tmp_path: Path) -> Path:
    """A session's worktree, branched once the main checkout's items are committed."""
    _git(project, "add", "-A")
    _git(project, "commit", "-qm", "items", "--allow-empty")
    tree = tmp_path / "wt"
    _git(project, "worktree", "add", "-q", str(tree), "-b", "side")
    return tree


class TestAnItemTheMainCheckoutDoesNotHold:
    def _file_in(self, tree: Path, monkeypatch, title: str) -> str:
        monkeypatch.chdir(tree)
        assert main(["item", "new", "idea", "--title", title, "--json"]) == 0
        return _domain(tree).items.list()[-1].id

    def test_it_ranks_by_its_flags(self, project, tmp_path, monkeypatch):
        top = _file(project, "top", tier=1, priority="high")
        low = _file(project, "low", tier=4, priority="low")
        _domain(project).mirror()
        worktree = _worktree(project, tmp_path)
        item = self._file_in(worktree, monkeypatch, "filed here")
        assert item not in (top, low)
        entry = _domain(worktree).add(item, added_by=SESSION, priority="medium", tier=2)
        assert _refs(project) == [top, item, low]
        assert entry.rank == {"tier": 2, "priority": "medium"}

    def test_with_no_flags_it_ranks_last(self, project, tmp_path, monkeypatch):
        top = _file(project, "top", tier=1, priority="high")
        _domain(project).mirror()
        worktree = _worktree(project, tmp_path)
        item = self._file_in(worktree, monkeypatch, "filed here")
        entry = _domain(worktree).add(item, added_by=SESSION)
        assert _refs(project) == [top, item]
        assert entry.rank is None and entry.placed == queue_record.RANK

    def test_a_label_serving_it_takes_its_tier_from_the_worktree(
        self, project, tmp_path, monkeypatch
    ):
        worktree = _worktree(project, tmp_path)
        monkeypatch.chdir(worktree)
        assert main(["item", "new", "idea", "--title", "here", "--field", "tier=1",
                     "--json"]) == 0
        served = _domain(worktree).items.list()[-1].id
        entry = _domain(worktree).add("inc 1", added_by=SESSION, priority="low",
                                      serves=served)
        assert entry.rank == {"tier": "1", "priority": "low"}


class TestTheMirrorRanksAroundSessionEntries:
    def test_a_new_item_goes_around_a_placed_label(self, project):
        domain = _domain(project)
        domain.add("follow-up", added_by=SESSION, priority="high", tier=2)
        ahead = _file(project, "ahead", tier=1, priority="high")
        tie = _file(project, "tie", tier=2, priority="high")
        behind = _file(project, "behind", tier=3, priority="high")
        domain.mirror()
        assert _refs(project) == [ahead, "follow-up", tie, behind]

    def test_a_new_item_goes_before_a_placed_item_that_ranks_after_it(self, project):
        domain = _domain(project)
        placed = _file(project, "placed", tier=2, priority="high")
        domain.add(placed, added_by=SESSION)
        earlier = _file(project, "earlier", tier=1, priority="high")
        domain.mirror()
        assert _refs(project) == [earlier, placed]
        assert [e.added_by for e in domain.list().entries] == [BACKLOG, SESSION]


# -- the commands ---------------------------------------------------------------


class TestTheCommand:
    def _session(self, capsys) -> str:
        assert main(["session", "start", "work", "--json"]) == 0
        return _out(capsys)["session"]["id"]

    def test_a_sessions_label_is_placed_by_rank_and_says_so(self, project, capsys):
        assert main(["queue", "add", "by hand"]) == 0
        capsys.readouterr()
        session = self._session(capsys)
        assert main(["queue", "add", "follow-up", "--priority", "high", "--tier", "1",
                     "--id", session, "--json"]) == 0
        doc = _out(capsys)
        assert doc["entry"]["placed"] == "rank"
        assert doc["entry"]["rank"] == {"tier": 1, "priority": "high"}
        assert main(["queue", "add", "second", "--priority", "low", "--id", session]) == 0
        assert "by rank" in capsys.readouterr().out
        assert main(["queue", "list"]) == 0
        assert "(by rank)" in capsys.readouterr().out

    def test_a_sessions_label_without_a_priority_exits_2_writing_nothing(
        self, project, capsys
    ):
        session = self._session(capsys)
        assert main(["queue", "add", "follow-up", "--id", session]) == 2
        assert "--priority" in capsys.readouterr().err
        assert not (project / "docs/queue.json").exists()

    def test_a_sessions_at_and_a_users_add_say_where_they_went(self, project, capsys):
        assert main(["queue", "add", "by hand"]) == 0
        assert "appended" in capsys.readouterr().out
        session = self._session(capsys)
        assert main(["queue", "add", "first", "--at", "1", "--priority", "low",
                     "--id", session]) == 0
        assert "at position 1" in capsys.readouterr().out

    def test_a_users_priority_exits_2(self, project, capsys):
        assert main(["queue", "add", "by hand", "--priority", "high"]) == 2
        assert "appends" in capsys.readouterr().err

    def test_an_unknown_priority_is_refused_by_the_parser(self, project, capsys):
        with pytest.raises(SystemExit) as caught:
            main(["queue", "add", "x", "--priority", "urgent"])
        assert caught.value.code == 2


# -- session handoff, deprecated (D11) --------------------------------------------

DEPRECATED = "invariant session handoff is deprecated"


class TestHandoffIsDeprecated:
    def test_every_run_says_so_first_on_stderr(self, project, capsys):
        assert main(["session", "start", "work"]) == 0
        capsys.readouterr()
        assert main(["session", "handoff", "--dismiss"]) == 2
        err = capsys.readouterr().err
        assert err.startswith(DEPRECATED)
        assert "invariant queue add" in err.splitlines()[0]
        assert "no fresh handoff" in err

    def test_a_run_with_no_note_says_so_too(self, project, capsys):
        assert main(["session", "start", "work"]) == 0
        capsys.readouterr()
        assert main(["session", "handoff"]) == 2
        assert capsys.readouterr().err.startswith(DEPRECATED)

    def test_help_says_so(self, capsys):
        with pytest.raises(SystemExit) as caught:
            main(["session", "handoff", "--help"])
        assert caught.value.code == 0
        out = " ".join(capsys.readouterr().out.split())
        assert "deprecated" in out and "invariant queue add" in out


# -- no shipped text names it (D11) -----------------------------------------------


def _shipped_texts():
    for path in sorted(DATA.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            try:
                yield str(path.relative_to(DATA)), path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
    for name in ("DEFAULT_CHAIN_PROMPT", "DEFAULT_CONTINUE_PROMPT", "DEFAULT_REPRODUCE_PROMPT"):
        yield name, getattr(manifest_module, name)


class TestNoShippedTextNamesIt:
    def test_the_shipped_data_is_read(self):
        names = [name for name, _ in _shipped_texts()]
        assert "agents/compliance-reviewer.md" in names
        assert "DEFAULT_CHAIN_PROMPT" in names

    def test_no_shipped_agent_template_or_prompt_names_session_handoff(self):
        found = [name for name, text in _shipped_texts()
                 if "session handoff" in " ".join(text.split())]
        assert found == []
