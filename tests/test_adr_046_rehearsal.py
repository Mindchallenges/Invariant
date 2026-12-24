"""ADR-046: the rehearsal. One whole batch over a real repository and a real state root, through
invariant's own commands, with a small program in place of each Claude window (``window_program``).

Nine entries of the batch and four from the backlog, with a limit of four. It holds IDEA_098's acceptance
to account: never more than four, no number twice, no write lost, no place lost for saying nothing, each
landing over the tree it was tested on, the others going on while one asks, and one at a time again at the
end. No window opens and no Claude runs; every program goes by itself when the rehearsal is over.
"""

from __future__ import annotations

import collections
import json
import os
import re
import subprocess
import time
from pathlib import Path

import pytest
import window_program
from batch_project import BODY, Batch
from test_adr_046_landing import git

from invariant.core.queue import BACKLOG, DONE, QUEUED, STARTED, queue_path, read_queue
from invariant.core.store import JsonStore

#: The longest the whole batch may take before the rehearsal gives up on it.
SECONDS = 900

#: Each task: what it says when it looks, what it edits, and what happens to it.
TASKS = {
    # two that need one file, and a third that comes to need a file of the second's
    "store": {"edits": ["app/store.py"], "at": 2, "takes": 1},
    "numbers": {"edits": ["app/numbers.py", "app/store.py"], "at": 10, "takes": 1},
    "report": {"edits": ["app/report.py", "app/numbers.py"], "at": 16},
    # one that asks the user and is answered late
    "asks": {"edits": ["app/asks.py"], "asks": True},
    # one that cannot say its files and runs by itself while another asks
    "everything": {"edits": ["app/everything.py"], "then says": ["app/everything.py"]},
    # one that says nothing and stands above some that did
    "silent": {"says": ["app/silent.py"], "edits": ["app/silent.py"], "gate": "silent",
               "files": [["idea", "What silent found"]]},
    "same file": {"edits": ["app/silent.py"], "files": [
        ["bug", "A bug of the same file"], ["idea", "An idea of the same file"]]},
    # one that waits for another, and files an item while another files too
    "after": {"edits": ["app/after.py"], "files": [["bug", "A bug found after"]]},
    # one that dies
    "dies": {"edits": ["app/dies.py"], "dies": True, "gate": "dies"},
    # of the backlog's: one that is kept, one put back that starts later, one that cannot say, and
    # one that is never reached
    "kept": {"says": ["app/kept.py"], "edits": ["app/kept.py"]},
    "put back": {"says": ["app/dies.py"], "edits": ["app/dies.py"]},
    "cannot say": {"says": [], "edits": [], "stays": True},
    "never reached": {"says": [], "edits": [], "stays": True},
}


class Rehearsal(Batch):
    """The project, the oracle's step over it, and what is seen while the batch runs."""

    def __init__(self, tmp_path, monkeypatch) -> None:
        super().__init__(tmp_path, monkeypatch, on=False)
        for name in ("store", "numbers", "report", "asks", "everything", "silent", "after", "dies",
                     "kept"):
            self.write(self.root, f"app/{name}.py", BODY)
        self.write(self.root, ".claude/invariant.yaml", (
            self.root / ".claude/invariant.yaml").read_text() + (
            "oracle: {chain: {mirror: false, bind_wait: 60}}\nhost: {kind: claude_code}\n"))
        self.commit(self.root, "the project")
        folder = tmp_path / "outside"
        folder.mkdir()
        (folder / "tasks.json").write_text(json.dumps({**TASKS, "root": str(self.root)}))
        self.outside = window_program.Outside(folder)
        self.keep_what_is_replaced(monkeypatch)
        self.cli = window_program.installed(self.outside)
        self.index = self.cli._project_index()
        self.index.register(self.ctx.manifest, via="manual")
        self.key = str(self.store.root)
        self.most = 0

    @staticmethod
    def keep_what_is_replaced(monkeypatch) -> None:
        """Put back afterwards what ``window_program.installed`` replaces in this process."""
        from invariant.cli import host_close, session_next
        from invariant.cli import main as cli
        from invariant.hosts import claude_code_launch as launch
        from invariant.oracle import batchstep, chainstep

        for where, names in (
            (cli, ("_chain_hands", "_oracle_host_seams", "_handoff_closer", "_oracle_notifier",
                   "_hand_over_probe", "_oracle_names_in_use", "_oracle_cache", "_chain_typer",
                   "_machine_reading", "_oracle_plan_usage", "_attention_process_lookup")),
            (batchstep, ("START_GAP_SECONDS", "READ_SECONDS")),
            (chainstep, ("GONE_SECONDS", "REOPEN_DELAYS", "ENDING_GRACE_SECONDS")),
            (launch, ("ClaudeCodeProbe",)), (host_close, ("claude_code_seams",)),
        ):
            for name in names:
                monkeypatch.setattr(where, name, getattr(where, name))
        monkeypatch.setattr(session_next.HandOver.__init__, "__defaults__",
                            session_next.HandOver.__init__.__defaults__)

    # -- the queue ---------------------------------------------------------------------------

    def queued(self, ref: str, *argv: str) -> str:
        return self.must(self.root, "queue", "add", ref, *argv, "--json").json["entry"]["id"]

    def from_the_backlog(self, ref: str, *parts: str) -> str:
        with self.cli._queue_of(self.ctx.manifest)._editing("mirror") as queue:
            return queue.add(ref, added_by=BACKLOG, parts=list(parts) or None).id

    @property
    def queue(self):
        return read_queue(queue_path(self.ctx.manifest))

    @property
    def state(self) -> dict:
        path = Path(os.environ["INVARIANT_HOME"]) / "oracle" / "chain.json"
        return json.loads(path.read_text())["projects"][self.key]

    # -- the oracle -----------------------------------------------------------------------------

    def tick(self) -> None:
        from invariant.oracle.recommend import assess
        from invariant.oracle.scan import ScanCache, scan_all

        for child in window_program.STARTED:
            child.poll()  # a child nobody waited for would look alive
        now = time.time()
        document = assess(scan_all(self.index, cache=ScanCache()), now)
        self.cli._oracle_chain_step(self.index, self.cli._oracle_notifier()).step(document, now)
        broken = self.outside.notes("broken")
        assert not broken, (broken, (self.outside.folder / "output.log").read_text()[-3000:])
        self.most = max(self.most, len(self.state["current"]))

    def until(self, what: str, holds, deadline: float) -> None:
        while not holds():
            assert time.monotonic() < deadline, (
                f"{what} did not happen", self.state.get("batch"), self.state["current"],
                self.outside.notes("commands")[-12:],
                (self.outside.folder / "output.log").read_text()[-2000:])
            self.tick()
            time.sleep(0.1)

    def landed(self) -> list[str]:
        return [row["ref"] for row in self.outside.notes("landed")]

    def leaves_nothing_running(self) -> None:
        """The rehearsal is over: every program still there goes by itself, and each number that was
        written down is looked at until it is gone."""
        self.outside.open_gate("over")
        pids = [w["window"] for w in self.outside.notes("windows")]
        pids += [h["started"] for h in self.outside.notes("handovers")]
        deadline = time.monotonic() + 60
        while self._running(pids):
            assert time.monotonic() < deadline, ("still running", self._running(pids))
            time.sleep(0.2)
        window_program.STARTED.clear()

    def _running(self, pids: list[int]) -> list[int]:
        """Those of ``pids`` that are still this program over this folder."""
        for child in window_program.STARTED:
            child.poll()
        said = subprocess.run(["ps", "-o", "pid=,command=", "-p", ",".join(map(str, pids))],
                              capture_output=True, text=True, check=False).stdout if pids else ""
        return [int(line.split()[0]) for line in said.splitlines()
                if "window_program.py" in line and str(self.outside.folder) in line]


@pytest.fixture
def rehearsal(tmp_path, monkeypatch):
    found = Rehearsal(tmp_path, monkeypatch)
    yield found
    found.leaves_nothing_running()


def test_a_whole_batch(rehearsal):
    r = rehearsal
    ids = {
        "store": r.queued("store", "--parts", "app/store.py"),
        "numbers": r.queued("numbers", "--parts", "app/numbers.py"),
        "report": r.queued("report", "--parts", "app/report.py"),
        "asks": r.queued("asks", "--parts", "app/asks.py"),
        "everything": r.queued("everything", "--unknown", "--why", "it changes everything"),
        "silent": r.queued("silent"),
        "same file": r.queued("same file", "--parts", "app/silent.py"),
        "after": r.queued("after", "--parts", "app/after.py", "--waits-on", "Q6"),
        "dies": r.queued("dies", "--parts", "app/dies.py"),
        "kept": r.from_the_backlog("kept"),
        "put back": r.from_the_backlog("put back"),
        "cannot say": r.from_the_backlog("cannot say"),
        "never reached": r.from_the_backlog("never reached", "app/asks.py"),
    }
    r.commit(r.root, "the queue")
    r.monkeypatch.setattr(r.cli, "_stdin_is_terminal", lambda: True)
    r.monkeypatch.setattr("builtins.input", lambda question: "y")
    r.must(r.root, "oracle", "chain", "parallel", "example")
    assert r.state["batch"]["entries"] == [ids[ref] for ref in list(TASKS)[:9]]

    deadline = time.monotonic() + SECONDS
    r.until("the entry that cannot say its files", lambda: "everything" in r.landed(), deadline)
    assert set(r.landed()) == {"store", "numbers", "report", "everything"}
    assert ids["asks"] in {s["entry"] for s in r.state["current"]}, "it keeps its place"
    r.until("one of the backlog's put back", lambda: any(
        look["entry"] == ids["cannot say"] for look in r.outside.notes("looks")), deadline)
    r.until("the one put back to be back on the queue", lambda: all(
        r.queue.find(ids[ref]).state == QUEUED for ref in ("put back", "cannot say")), deadline)
    r.outside.open_gate("dies")
    r.until("the one that was put back", lambda: "put back" in r.landed(), deadline)
    r.outside.open_gate("silent")
    r.until("all but the one that asks", lambda: len(r.landed()) == 10, deadline)
    r.outside.open_gate("answer")
    r.until("the end of the batch", lambda: "batch" not in r.state, deadline)
    r.until("one at a time again", lambda: any(
        w["entry"] == ids["cannot say"] and not w["looks"] for w in r.outside.notes("windows")),
        deadline)
    for _ in range(10):
        r.tick()

    # -- never more than four, and one at a time again -------------------------------------------
    [batch] = r.state["batches"]
    assert batch["limit"] == 4 and r.most == batch["most"] == 4
    assert [s["entry"] for s in r.state["current"]] == [ids["cannot say"]]
    assert ids["never reached"] not in {w["entry"] for w in r.outside.notes("windows")}
    assert batch["failed"] == [] and set(batch["landed"]) == {
        ids[ref] for ref in TASKS if ref not in ("cannot say", "never reached")}

    # -- no write lost: every task's line is on the main branch, once ----------------------------
    states = {ref: r.queue.find(e).state for ref, e in ids.items()}
    assert {ref for ref, state in states.items() if state == DONE} == set(TASKS) - {
        "cannot say", "never reached"}
    assert states["cannot say"] == STARTED and states["never reached"] == QUEUED
    for ref, task in TASKS.items():
        for name in task["edits"]:
            assert (r.root / name).read_text().count(f"by {ref}\n") == 1, (ref, name)
    # what two tasks needed landed once, in the commit of the one that had the file
    for name, first in (("app/store.py", "store"), ("app/numbers.py", "numbers")):
        changed = git(r.root, "log", "--format=%s", "--", name).splitlines()
        assert changed[0] == f"the work of {first}", (name, changed)

    # -- no number twice ------------------------------------------------------------------------------
    listed = r.must(r.root, "item", "list", "--json").json["items"]
    assert sorted(i["title"] for i in listed) == sorted(
        title for task in TASKS.values() for _, title in task.get("files", ()))
    assert len({i["id"] for i in listed}) == len(listed) == 4

    # -- no place lost for saying nothing, and who waits ---------------------------------------------------
    begun = {}
    for window in r.outside.notes("windows"):
        begun.setdefault(window["ref"], window["at"])
    landed = {row["ref"]: row["at"] for row in r.outside.notes("landed")}
    assert begun["silent"] < landed["silent"] < begun["same file"]
    assert landed["silent"] < begun["after"]
    assert max(landed[ref] for ref in ("store", "numbers", "report")) < begun["everything"]
    assert begun["everything"] < min(begun[ref] for ref in ("silent", "dies", "kept")), (
        "nothing below it was started before it had run or said its files")
    assert begun["everything"] < landed["asks"], "it did not wait for the one that asks"

    # -- each looked where it had not said, and one window died and was opened again -------------------------
    looks = [(w["ref"], w["looks"]) for w in r.outside.notes("windows")]
    assert collections.Counter(looks) == {
        **{(ref, False): 1 for ref in ("store", "numbers", "report", "asks", "everything",
                                       "same file", "after", "put back", "cannot say")},
        ("dies", False): 2, **{(ref, True): 1 for ref in ("silent", "kept", "put back",
                                                          "cannot say")}}

    # -- each landing over the tree it was tested on: no gate was passed by force ----------------------------
    argv = [row["argv"] for row in r.outside.notes("commands")]
    assert not any("--force" in words for words in argv)
    merges = [row for row in r.outside.notes("commands") if row["argv"][:2] == ["session", "merge"]]
    assert len(merges) == 11 and all(row["code"] == 0 for row in merges), "none was refused"
    subjects = git(r.root, "log", "--format=%s").splitlines()
    assert all(subjects.count(f"the work of {ref}") == 1 for ref in landed)

    # -- what the user was told ----------------------------------------------------------------------------------
    said = [n["text"] for n in r.outside.notes("notices")]
    [over] = [text for text in said if text.startswith("The batch is over")]
    assert over.startswith("The batch is over: 11 tasks landed. ")
    assert over.endswith("example runs one task at a time again")
    assert re.search(r"app/(silent|dies)\.py made 1 task wait", over)
    assert not JsonStore(r.store.root).exists("sharing.json")
