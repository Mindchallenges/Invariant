"""What a feature is told of the backlog and of a task's work (ADR-045 I24B): an item's title,
how it stands and what it says decides it, out of one read of the backlog; and of a task the item
it serves, the increments it carries and the commit it landed as.
"""

from __future__ import annotations

import pytest
from test_oracle_reads import BILLING, Machine, entry, state

from invariant.cli.main import main
from invariant.core.queue import Queue
from invariant.oracle.chainview import _entry
from invariant.oracle.reads import (
    CLOSED,
    DELIVERED,
    OPEN_ITEM,
    Item,
    backlog,
    item_titles,
)


def reads_of(machine, **more):
    (project,) = machine.read(**more).projects
    return project


class TestATasksWork:
    def test_what_it_serves_and_carries(self):
        project = reads_of(Machine(state([
            entry("Q1", serves="IDEA_2", increment="DEC_X#24"),
            entry("Q2", increment="DEC_X#2-3"), entry("Q3")])))
        assert [(t.serves, t.increments) for t in project.tasks] == [
            ("IDEA_2", ("DEC_X#24",)), (None, ("DEC_X#2", "DEC_X#3")), (None, ())]

    def test_who_put_it_on_the_line_and_whether_the_line_goes_past_it(self):
        """One the chain suggests stands in the way all the same; only its own mode has it passed."""
        project = reads_of(Machine(state([
            entry("Q1"), entry("Q2", added_by="backlog"), entry("Q3", mode="propose")],
            proposals=[{"source": "queue", "entry": "Q1", "ref": "BUG_1", "since": None}])))
        assert [(t.mirrored, t.aside, t.offered) for t in project.tasks] == [
            (False, False, True), (True, False, False), (False, True, True)]

    def test_the_commit_it_landed_as(self):
        landed = {f"{BILLING}|s1": "a" * 40, f"{BILLING}|s2": None}
        project = reads_of(Machine(state([
            entry("Q1", state="done", session="s1"), entry("Q2", state="done", session="s2"),
            entry("Q3")]), landings=landed))
        assert [(t.landing, t.commit) for t in project.tasks] == [
            (f"{BILLING}|s1", "a" * 40), (f"{BILLING}|s2", None), (None, None)]

    def test_the_chain_reads_the_increment(self):
        queue = Queue()
        queue.add("a label", added_by="user", increment="DEC_X#24")
        assert _entry(queue.entries[0], 1)["increment"] == "DEC_X#24"


class TestTheBacklog:
    def test_its_items_and_their_titles_are_one_read(self):
        machine = Machine(state([entry("Q1", ref="IDEA_2")]))
        asked = []

        def items(root):
            asked.append(root)
            return {"IDEA_2": Item("Send the reminders", OPEN_ITEM, ("DEC_X",))}

        reader = machine.reader(items=items, titles=None)
        for _ in range(4):
            (project,) = reader.read().projects
            machine.at += 14
        assert project.items["IDEA_2"].designs == ("DEC_X",)
        assert project.task("Q1").title == "Send the reminders"
        assert asked == ["/work/billing"] * 4               # once for each read, the titles with it

    def test_a_reader_told_the_titles_alone_knows_no_item(self):
        assert reads_of(Machine(state([entry("Q1")]))).items == {}

    def test_how_each_item_stands(self, tmp_path, monkeypatch, capsys):
        import subprocess

        root = tmp_path / "shop"
        root.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=root, check=True)
        monkeypatch.chdir(root)
        (root / ".claude").mkdir()
        (root / ".claude/invariant.yaml").write_text(
            "version: 1\nproject: {name: shop, ecosystems: [generic]}\n"
            "items: {backend: json, path: docs/backlog.json}\n")
        for argv in (("idea", "--title", "Send the reminders", "--field",
                      "decided_by=DEC_ONE, DEC_TWO"),
                     ("idea", "--title", "Print the letters"),
                     ("bug", "--title", "Round the sums")):
            assert main(["item", "new", *argv]) == 0, capsys.readouterr()
        assert main(["item", "transition", "IDEA_002", "dropped", "--force", "--reason",
                     "a test"]) == 0, capsys.readouterr()
        found = backlog(str(root))
        assert found["IDEA_001"] == Item("Send the reminders", OPEN_ITEM, ("DEC_ONE", "DEC_TWO"))
        assert found["IDEA_002"].stands == CLOSED and found["BUG_001"].stands == OPEN_ITEM
        assert item_titles(str(root)) == {key: one.title for key, one in found.items()}
        assert DELIVERED == "delivered"

    @pytest.mark.parametrize("ask, nothing", [(backlog, {}), (item_titles, {})])
    def test_one_that_cannot_be_read(self, tmp_path, ask, nothing):
        assert ask(str(tmp_path / "nowhere")) == nothing
