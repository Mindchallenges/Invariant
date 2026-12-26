"""A task that changes no file ends the ordinary way (ADR-045 I24B).

"Sort your notes" builds nothing: what it files goes into the backlog of the main checkout, and
its own worktree stays as it was made. The design of the notes rests on such a task going through
the merge and the teardown like any other: its entry is done, and the next one of the line is
chosen. Everything here is a real repository, a real worktree and invariant's own commands; only
the next task's window is stood in for.
"""

from __future__ import annotations

import json
import time
from dataclasses import replace

import pytest
from chain_shape import as_one
from test_adr_046_landing import Project, git

from invariant.cli import main as cli
from invariant.cli.session_next import HandOver, HandOverOrder
from invariant.oracle import chainstep

ENTRY = "Q1"
SID = "sq1"
RULESET = """\
version: 3
topics: [{id: code, title: Code}]
rules:
  - id: code.plain
    topic: code
    title: Plain
    text: Code is plain.
    severity: blocker
    phases: [review]
    applies_to: ["**/*.py"]
    check: {kind: judgement, evidence: citation, scope: diff}
"""


class Line(Project):
    """A project with a line: the task that changes nothing, and one behind it."""

    def __init__(self, root, monkeypatch, **manifest) -> None:
        super().__init__(root, monkeypatch, **{
            "methodology": {"pipeline": "tdd"}, "oracle": {"chain": {"mirror": True}},
            "host": {"kind": "claude_code"}, **manifest})
        self.write(self.root, "docs/queue.json", '{"version": 1, "next": 1, "entries": []}\n')
        self.commit(self.root, "the line")
        self.index = cli._project_index()
        self.index.register(cli.Context(cwd=self.root).manifest, via="manual")
        self.must(self.root, "queue", "add", "Sort your notes")
        self.must(self.root, "queue", "add", "what comes next")
        self.follows()

    @property
    def key(self) -> str:
        return str(self.store.root)

    def follows(self) -> None:
        """The oracle has started the first entry, as its ledger says of every start."""
        cli._queue_of(cli.Context(cwd=self.root).manifest).begin(ENTRY, "Sort your notes")
        start = {"id": "C1", "entry": ENTRY, "ref": "Sort your notes", "session": SID}
        chainstep.HomeStore(self.index.home).write(chainstep.LEDGER_FILE, {
            "version": 1, "next": 2, "notices": [], "projects": {self.key: {
                "current": {**start, "state": "running", "by": "user"},
                "starts": [{**start, "outcome": None}]}}})

    def entries(self) -> dict:
        return {e.ref: e.state for e in cli._queue_of(
            cli.Context(cwd=self.root).manifest).list().entries}

    def begins(self) -> None:
        self.must(self.root, "session", "start", f"sort-notes-{ENTRY}", "--id", SID)
        self.must(self.root, "session", "isolate", "--execute", "--id", SID)
        self.must(self.root, "session", "plan", "add", "sort the notes", "--id", SID)
        cli._queue_of(cli.Context(cwd=self.root).manifest).mark(ENTRY, "started", session=SID)
        self.monkeypatch.setenv("INVARIANT_SESSION_ID", SID)
        self.must(self.root, "pipeline", "start", "--methodology", "none", "--task",
                  "sort the notes")

    def ends(self) -> None:
        """The end of any task, in the words of the first prompt, from the main checkout."""
        self.must(self.root, "session", "plan", "done", "1")
        self.must(self.root, "session", "brief", "met")
        self.must(self.root, "session", "transition", "working")
        self.must(self.root, "session", "transition", "reviewed")
        self.must(self.root, "session", "merge", "--id", SID)
        self.must(self.root, "session", "teardown", "--id", SID)
        self.monkeypatch.delenv("INVARIANT_SESSION_ID")

    def hands_over(self):
        """The hand-over a teardown starts, with a window that is only written down."""
        started = []
        real = cli._real_chain_hands

        def start(key, label, prompt, entry=None):
            started.append(entry)
            self.must(self.root, "session", "start", f"next-{entry}", "--id", "snext")
            return {"name": f"example-{label}", "pid": 7701}

        self.monkeypatch.setattr(cli, "_chain_hands",
                                 lambda index: replace(real(index), start=start))
        self.monkeypatch.setattr(cli, "_hand_over_limits", lambda manifest, sid: {
            "paused": None, "usage": None, "started_today": 0, "machine_live": 0,
            "machine_cap": None})
        order = HandOverOrder(root=str(self.root), session_id=SID, pid=None, host=None,
                              prompts=None, end=True, final=True)
        hands, wait = cli._hand_over_hands(order)
        hands.bound = lambda order, candidate, opened: "snext"
        said = HandOver(order, hands, bind_wait=wait, clock=time.monotonic,
                        sleep=lambda seconds: None).run()
        return started, said


@pytest.fixture(params=["no house rules", "with house rules"])
def line(request, tmp_path, monkeypatch):
    if request.param == "no house rules":
        return Line(tmp_path, monkeypatch)
    ruled = Line(tmp_path, monkeypatch, guidelines={"ruleset": "docs/rules.yaml"})
    ruled.write(ruled.root, "docs/rules.yaml", RULESET)
    ruled.commit(ruled.root, "the rules")
    return ruled


def test_a_task_that_changed_nothing_lands_and_the_next_one_starts(line):
    line.begins()
    before = git(line.root, "rev-parse", "main")
    line.ends()

    assert git(line.root, "rev-parse", "main") == before, "it has nothing to land"
    assert len(line.worktrees()) == 1 and git(line.root, "branch", "--format=%(refname:short)") == "main"
    assert line.session_record(SID).state == "torn_down"

    started, said = line.hands_over()

    assert started == ["Q2"], said.lines
    assert line.entries() == {"Sort your notes": "done", "what comes next": "started"}
    ledger = json.loads((line.index.home / "oracle" / "chain.json").read_text())
    assert as_one(ledger["projects"][line.key])["current"]["entry"] == "Q2"


def test_what_it_filed_in_the_main_checkout_meanwhile_does_not_hold_it(line):
    line.begins()
    line.must(line.root, "item", "new", "idea", "--title", "From a note")
    line.commit(line.root, "Backlog: from a note")
    line.ends()
    started, said = line.hands_over()
    assert started == ["Q2"], said.lines
    assert line.entries()["Sort your notes"] == "done"
