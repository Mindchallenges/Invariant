"""The task that sorts the notes on the line, and the order what comes of them is placed by
(ADR-045 I24B, ruling 46: the priority first, then the tier, a bug after the ideas of its own).
Every project here is a repository of its own under a temporary folder.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from invariant.cli.main import main
from invariant.core.manifest import SORT_NOTES_PROMPT, Manifest
from invariant.core.queue import (
    BACKLOG,
    DONE,
    FAILED,
    HAND,
    LAST,
    QUEUED,
    RANK,
    SORTING,
    STARTED,
    Queue,
    label_key,
    parse,
    rank_key,
    ranks_after,
)
from invariant.core.store import JsonStore
from invariant.domains.queue import BRIEF_MAX, ORACLE, QueueDomain
from invariant.oracle import chain

SESSION = "abcd1234"


def git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    root = tmp_path / "shop"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    monkeypatch.delenv("INVARIANT_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "shop"]) == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "the start")
    return root


@pytest.fixture
def line(project) -> QueueDomain:
    manifest = Manifest.locate(project)
    return QueueDomain(manifest, JsonStore(manifest.state_root))


def filed(line: QueueDomain, title: str, kind: str = "idea", **fields) -> str:
    argv = ["item", "new", kind, "--title", title]
    for name, value in fields.items():
        argv += ["--field", f"{name}={value}"]
    assert main(argv) == 0
    (item,) = [one for one in line.items.list() if one.title == title]
    return item.id


def refs(line: QueueDomain) -> list[str]:
    return [entry.ref for entry in line.list().entries]


# -- the task that sorts them -------------------------------------------------------------------


class TestTheTaskThatSortsThem:
    def test_two_hands_make_one_entry(self, line):
        first = line.sort_notes(SORT_NOTES_PROMPT)
        written = line.path.read_bytes()
        assert line.sort_notes(SORT_NOTES_PROMPT).id == first.id
        assert refs(line) == [SORTING] and line.path.read_bytes() == written

    def test_the_one_that_is_under_way_sorts_what_comes_meanwhile(self, line):
        first = line.sort_notes(SORT_NOTES_PROMPT)
        line.mark(first.id, STARTED, session=SESSION)
        assert line.sort_notes(SORT_NOTES_PROMPT).id == first.id

    @pytest.mark.parametrize("over", [DONE, FAILED])
    def test_one_that_is_over_is_followed_by_another(self, line, over):
        first = line.sort_notes(SORT_NOTES_PROMPT)
        line.mark(first.id, over)
        assert line.sort_notes(SORT_NOTES_PROMPT).id != first.id
        assert refs(line) == [SORTING, SORTING]

    def test_it_stands_before_what_is_queued_and_after_what_is_under_way(self, line):
        for ref in ("under way", "moved up", "later"):
            line.add(ref)
        line.mark("Q1", STARTED, session=SESSION)
        before = {e.id: e.to_dict() for e in line.list().entries}
        entry = line.sort_notes(SORT_NOTES_PROMPT)
        assert refs(line) == ["under way", SORTING, "moved up", "later"]
        assert {e.id: e.to_dict() for e in line.list().entries if e.id != entry.id} == before

    def test_with_nothing_queued_it_stands_last(self, line):
        line.add("landed")
        line.mark("Q1", DONE)
        line.sort_notes(SORT_NOTES_PROMPT)
        assert refs(line) == ["landed", SORTING]

    def test_it_is_the_oracles_and_changes_only_the_notes(self, line):
        line.add("landed")
        entry = line.sort_notes(SORT_NOTES_PROMPT)
        assert (entry.ref, entry.added_by, entry.state, entry.parts) == (
            "Sort your notes", ORACLE, QUEUED, ["thing:notes"])
        assert (entry.placed, entry.mode, entry.model) == (None, None, None)

    def test_its_text_names_its_own_entry_and_is_one_a_brief_may_be(self, line):
        line.add("landed")
        entry = line.sort_notes(SORT_NOTES_PROMPT)
        assert entry.brief == SORT_NOTES_PROMPT.format(entry="Q2")
        assert len(SORT_NOTES_PROMPT.format(entry="Q99999")) <= BRIEF_MAX == 2000
        assert line._vet_brief(entry.brief) == entry.brief

    def test_a_new_item_is_not_ranked_against_it(self, line):
        line.sort_notes(SORT_NOTES_PROMPT)
        item = filed(line, "Sooner", priority="high", tier=1)
        line.mirror()
        assert refs(line) == [SORTING, item]

    def test_what_is_written_is_handed_to_who_keeps_it(self, line):
        said = []

        class Keeps:
            def commit(self, paths, message):
                said.append(message)

        line.committer = Keeps()
        line.sort_notes(SORT_NOTES_PROMPT)
        line.sort_notes(SORT_NOTES_PROMPT)
        assert len(said) == 1 and "Q1" in said[0]


# -- the order ----------------------------------------------------------------------------------


class TestTheOrder:
    def test_the_priority_then_the_tier_then_the_number(self):
        items = [("IDEA_1", 1, "low"), ("IDEA_2", 3, "high"), ("IDEA_10", 1, "medium"),
                 ("IDEA_9", 1, "medium"), ("IDEA_3", 2, "high"), ("IDEA_4", 1, None),
                 ("IDEA_5", None, "high")]
        assert [i[0] for i in sorted(items, key=lambda i: rank_key(*i))] == [
            "IDEA_3", "IDEA_2", "IDEA_5", "IDEA_9", "IDEA_10", "IDEA_1", "IDEA_4"]

    @pytest.mark.parametrize("written, read", [
        ("T2", 2), ("t2", 2), (" T2 ", 2), ("2", 2), (2.0, 2), ("T1.5", 1.5)])
    def test_a_tier_may_have_its_letter(self, written, read):
        assert rank_key("IDEA_1", written, "high") == rank_key("IDEA_1", read, "high")

    @pytest.mark.parametrize("written", [None, "", "x", "T", "TT2", "2T", True, "nan", "Tier 2"])
    def test_what_is_no_tier_is_none(self, written):
        assert rank_key("IDEA_1", written, "high") == rank_key("IDEA_1", None, "high")

    def test_critical_is_as_high(self):
        assert rank_key("BUG_1", None, "Critical", bug=True) == rank_key(
            "BUG_1", None, "high", bug=True)
        assert rank_key("IDEA_1", 1, "urgent") == rank_key("IDEA_1", 1, None)

    def test_a_bug_comes_after_every_idea_of_its_priority(self):
        bug = rank_key("BUG_1", 1, "high", bug=True)
        assert ranks_after(bug, rank_key("IDEA_999", None, "high"))
        assert ranks_after(rank_key("IDEA_1", 1, "medium"), bug)
        assert ranks_after(rank_key("BUG_10", 1, "high", bug=True),
                           rank_key("BUG_9", 5, "high", bug=True))

    def test_a_label_ties_with_its_own_kind_and_the_last_is_after_all(self):
        label = label_key("T2", "critical")
        assert not ranks_after(label, rank_key("IDEA_1", 2, "high"))
        assert not ranks_after(rank_key("IDEA_1", 2, "high"), label)
        for key in (rank_key("BUG_1", None, None, bug=True), label_key(None, None)):
            assert ranks_after(LAST, key) and not ranks_after(key, LAST)

    def test_the_backlogs_next_is_chosen_by_it(self, line):
        bug = filed(line, "Broken", "bug", priority="critical")
        assert main(["item", "transition", bug, "reproduced", "--reason", "red", "--evidence",
                     "HEAD", "--ruling", "T, 2026-12-27"]) == 0
        low, bare, high = (filed(line, "Low", priority="low", tier=1),
                           filed(line, "Bare", priority="high"),
                           filed(line, "High", priority="high", tier="T3"))
        ready = chain.ready_items(line.items, line.items.list(open_only=True))
        assert [one.id for one in chain.rank(ready)] == [high, bare, bug, low]


# -- the place of what is new -------------------------------------------------------------------


class TestThePlaceOfWhatIsNew:
    def test_before_the_first_that_is_less_important(self, line):
        high, low = (filed(line, "High", priority="high", tier=3),
                     filed(line, "Low", priority="low", tier=1))
        line.mirror()
        bug = filed(line, "Broken", "bug", priority="high")
        medium = filed(line, "Medium", priority="medium", tier=1)
        line.mirror()
        assert refs(line) == [high, bug, medium, low]

    def test_what_is_on_the_line_keeps_its_place(self, line):
        """Written by the order before this one, the tier first."""
        ids = [filed(line, "First", priority="low", tier=1),
               filed(line, "Second", priority="high", tier=2)]
        for item in ids:
            line.add(item)
        written = line.path.read_bytes()
        line.mirror()
        assert refs(line) == ids and line.path.read_bytes() == written

    def test_not_before_one_the_user_moved_up(self, line):
        first, second = (filed(line, "First", priority="low", tier=1),
                         filed(line, "Second", priority="low", tier=2))
        line.mirror()
        line.move("Q2", 1)
        assert line.list().find("Q2").placed == HAND
        new = filed(line, "New", priority="high", tier=1)
        line.mirror()
        assert refs(line) == [second, new, first]

    def test_nor_past_one_further_down_that_the_user_moved_up(self, line):
        """However important it is, and though a task before that one is less important."""
        first, second, third = (filed(line, name, priority="low", tier=1)
                                for name in ("First", "Second", "Third"))
        line.mirror()
        line.move("Q3", 2)
        new = filed(line, "New", priority="high", tier=1)
        line.mirror()
        assert refs(line) == [first, third, new, second]

    def test_one_the_user_put_last_holds_nothing_up(self, line):
        low, other = (filed(line, "Low", priority="low", tier=1),
                      filed(line, "Other", priority="low", tier=2))
        line.mirror()
        line.move("Q1", 2)
        assert line.list().find("Q1").placed is None
        new = filed(line, "New", priority="high", tier=1)
        line.mirror()
        assert refs(line) == [new, other, low]

    def test_one_that_goes_up_and_down_again_stands_as_it_did(self, line):
        line.add("one")
        line.add("follow-up", added_by=SESSION, priority="low", tier=1)
        for to, placed in ((1, HAND), (1, HAND), (2, RANK)):
            line.move("Q2", to)
            assert line.list().find("Q2").placed == placed
        line.move("Q1", 1)
        assert line.list().find("Q1").placed is None

    def test_the_list_says_who_placed_it(self, line, capsys):
        line.add("one")
        line.add("follow-up", added_by=SESSION, priority="low", tier=1)
        line.add("three")
        line.move("Q3", 1)
        capsys.readouterr()
        assert main(["queue", "list"]) == 0
        said = capsys.readouterr().out.splitlines()
        assert ["(by hand)" in row for row in said] == [True, False, False]
        assert ["(by rank)" in row for row in said] == [False, False, True]

    def test_nor_one_a_session_placed_and_the_user_moved(self, line):
        line.add("one")
        assert line.add("follow-up", added_by=SESSION, priority="low", tier=1).placed == RANK
        line.move("Q2", 1)
        new = filed(line, "New", priority="high", tier=1)
        line.mirror()
        assert refs(line) == ["follow-up", "one", new]

    def test_a_move_that_is_refused_marks_nothing(self, line):
        line.add("one")
        with pytest.raises(Exception, match="nothing was moved"):
            line.move("Q1", 1, expect_at=2)
        assert line.list().find("Q1").placed is None

    def test_the_engines_own_moves_are_no_hand(self, line):
        line.add("one")
        line.add("two")
        line.mark("Q2", STARTED, session=SESSION)
        line.requeue("Q2", 1)
        line.add_continuation(SESSION, "goes on", "Go on")
        line.add("three")
        line.add_continuation(SESSION, "goes on", "Go on")
        assert [e.placed for e in line.list().entries] == [None] * 4

    def test_a_sessions_bug_no_other_checkout_has_yet_is_a_bug_too(self, line, project, tmp_path,
                                                                 monkeypatch):
        idea = filed(line, "Bare", priority="high")
        line.mirror()
        git(project, "add", "-A")
        git(project, "commit", "-qm", "items")
        tree = tmp_path / "elsewhere"
        git(project, "worktree", "add", "-q", str(tree), "-b", "side")
        monkeypatch.chdir(tree)
        manifest = Manifest.locate(tree)
        there = QueueDomain(manifest, JsonStore(manifest.state_root))
        bug = filed(there, "Broken", "bug")
        there.add(bug, added_by=SESSION, priority="high", tier=1)
        assert refs(line) == [idea, bug]
        monkeypatch.chdir(project)
        second = filed(line, "Second", priority="high")
        line.mirror()
        assert refs(line) == [idea, second, bug]

    def test_an_entry_of_before_reads_and_writes_the_same(self):
        rows = [{"id": "Q1", "ref": "IDEA_1", "added_by": BACKLOG, "state": QUEUED},
                {"id": "Q2", "ref": "a label", "added_by": SESSION, "state": QUEUED,
                 "placed": RANK, "rank": {"tier": 2, "priority": "high"}, "later": [1]},
                {"id": "Q3", "ref": "IDEA_3", "added_by": BACKLOG, "state": QUEUED,
                 "placed": HAND}]
        body = {"version": 1, "next": 4, "entries": rows}
        assert json.dumps(parse(body).to_dict(), sort_keys=True) == json.dumps(body,
                                                                               sort_keys=True)
        assert isinstance(parse(body), Queue)
