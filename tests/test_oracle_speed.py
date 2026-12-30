"""The budget of the app's speed, kept by what can be counted of it (DEC_ADR_050_D6).

A made-up machine of the size this was measured on, served by the command itself with its
thread reading ahead. What a look costs is counted and not timed, since a count is the same on
a busy Mac: whether it waited for a read, which files it opens, whether it starts a program, how much YAML it reads. The one
time is the *processor's* for the thread that answers, held to three times the budget: other
programs take the clock from it and not that count.

A later increment of ADR-050 lowers its figures here in the change that earns them.
"""

from __future__ import annotations

import gzip
import json
import os
import re
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote

import pytest
import yaml
from test_docs_routes import make
from test_oracle_scan import (
    FakeProbe,
    git,
    iso,
    make_project,
    put_attention,
    put_pipeline,
    put_session,
)
from test_oracle_web import TS4, _get, _paired
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli import main as cli
from invariant.cli import task_wiring
from invariant.core import git as core_git
from invariant.core import home, kept, onelook, yamlread
from invariant.core.kept import Kept
from invariant.core.manifest import Manifest
from invariant.core.questionstore import question_store
from invariant.core.queue import Entry, Queue, queue_path, write_queue
from invariant.core.settings_words import UNCHECKED
from invariant.oracle import appapi, appfiles, lastlook
from invariant.oracle.devices import DeviceStore
from invariant.oracle.documents import index, looked
from invariant.oracle.documents.builds import FOLDER
from invariant.oracle.documents.kept import Shelf
from invariant.oracle.documents.looked import Looked
from invariant.oracle.gates import GateCache
from invariant.oracle.home import oracle_home
from invariant.oracle.reads import Reader
from invariant.oracle.recommend import assess
from invariant.oracle.reviews import OnceALook
from invariant.oracle.scan import ScanCache, scan_all
from invariant.oracle.talk import RecordingTalk
from invariant.oracle.usage import record_usage
from invariant.oracle.watcher import Watcher
from invariant.oracle.web import WebApp

PROJECTS, SESSIONS, QUESTIONS, ENTRIES = 6, 60, 60, 25
#: The Library of one of them: its pages, of which all but the first are not as they were last seen, and the tasks of
#: its line that landed, each on a page of its own. Git has lost the commit of the last few.
PAGES, LANDINGS, LOST = 40, 12, 4

ASKED_FOR = {
    "question": "Which way shall it go?", "about": "The page draws a line of tasks.",
    "why_now": "The line is built next. The rest goes on without it.",
    "choices": [{"title": "Left", "leads_to": "It goes left."},
                {"title": "Right", "leads_to": "It goes right."}],
    "recommends": {"choice": 1, "why": "It is shorter."}}

#: Who is trusted is asked anew at every request, so a removed device is out at once.
TRUSTED = "web/devices.json"
#: What is filed may be answered at any moment, so a task's own screen looks at it.
ASKED = "questions/"
#: Whose settings a waiting task's model is.
REGISTERED = "projects.json"

#: Each look with a read ready: its part of the budget on the Mac, in milliseconds, and the
#: files it may open beside :data:`TRUSTED`.
LOOKS = {
    "/lines": (100, ()),
    "/line?project={project}": (250, ()),
    "/stop?key={stop}": (250, (ASKED, REGISTERED)),
    "/task?key={task}": (250, (ASKED,)),
    "/questions/{question}": (100, (ASKED,)),
    "/conversation?of={conversation}": (400, (ASKED,)),
    "/inspections": (150, ()),
    "/budget": (150, ()),
}
#: And those that look at the projects' own files, which may have changed since: their part of the
#: budget, and how many small programs each may start beside it. None parses a text
#: that says what it said before (DEC_ADR_050_D7).
ANEW = {
    "/settings?project={project}": (250, 2),
    "/adding?project={project}": (250, 0),
    "/conversation/new?project={project}": (250, 0),
    "/rulebook?project={project}": (300, 2 * PROJECTS),
}
#: What was left behind, whose screen asks git of each folder: made with each new read while it is open, so that its next look
#: costs what one of :data:`LOOKS` does, with the folders there are; and the programs its first look may start (DEC_ADR_050_I5).
LEFT_BEHIND, FOLDERS, FIRST_LEFT = (300, ()), 3, 2 + 3 * 3
#: The sheet of an action, on the Mac in milliseconds, and how many programs it may start: git's word on the one project the action
#: is of, once for its rows and once more for its line, however many projects there are beside it (DEC_ADR_050_I5).
SHEET = (250, 4)
SHEETS = ("{project}%7Cs0-1", "{project}%7Cs0-1%7Cattach", "{project}%7Cchain:pause", "{project}%7Cchain:move_down:Q1",
          "{project}%7Cchain:done:Q2&note=By+hand.", "{project}%7Creview:overturn:s0-9:solid.open-closed&note=No.")
#: A read of the whole machine after something was done, and the first since nobody looked: a scan with
#: what it says made of it, on the Mac in milliseconds; and how many programs it may start for each project, with
#: how many beside.
READ_ANEW = (1000, 4, 2)
#: The Library, whose budget is 200 ms, its first opening 3000 ms: how many small programs each may start, and how often each
#: may open the file with the last looks, however many pages and landings there are (DEC_ADR_050_I3). A page asks what the project
#: is on, and of each of the five tasks under way where it lies, what it committed and what it has not.
LIBRARY = {
    "/documents": (200, 0, 0),
    "/documents/page?project={project}&page=p1": (200, 1 + 3 * 5, 0),
    "/documents/tasks?project={project}&page=p1": (200, 1, 0),
    "/documents/search?words=page": (200, 0, 0),
}
#: The same for the first of each since Oracle began, and for the Library after a look was noted.
LIBRARY_FIRST = {
    "/documents": (3000, 0, 1),
    "/documents/tasks?project={project}&page=p1": (1000, 6, 0),
}
#: How much longer the processor may take where other programs fill its caches.
SLACK = 3
#: What the browser fetches before the first screen can be drawn, in bytes.
FIRST_LOAD = 400 * 1024


class Counted:
    """What one thread does while it is looked at. An audit hook stays for good, so there is one."""

    def __init__(self) -> None:
        self.thread: int | None = None
        #: A look at the whole machine has helpers, which count as well.
        self.everybody = False
        self.opened: list[str] = []
        self.started: list[object] = []
        self.parsed = self._told = 0
        sys.addaudithook(self._hook)

    def _hook(self, event: str, args: tuple) -> None:
        if self.thread is None or not self.everybody and self.thread != threading.get_ident():
            return
        if event == "open":
            self.opened.append(str(args[0]))
        elif event == "subprocess.Popen":
            self.started.append(args[0])
            self._told += 1
        elif event in ("os.posix_spawn", "os.fork") and self._told:
            self._told -= 1                            # how the one that was told of is started
        elif event in ("os.posix_spawn", "os.fork"):
            self.started.append(event)

    def during(self, work, everybody=False):
        self.opened, self.started, self.parsed, self.everybody = [], [], 0, everybody
        self.thread = threading.get_ident()
        try:
            began = time.thread_time()
            answer = work()
            return answer, (time.thread_time() - began) * 1000
        finally:
            self.thread = None


COUNTED = Counted()


def until_made(ahead) -> None:
    """The read that something done asked for is there, and what is made beside it."""
    for _ in range(4000):
        kept, beside = ahead._kept, ahead._beside
        if kept is not None and kept.deeds == ahead._deeds and not (beside is not None and beside.is_alive()):
            return
        time.sleep(0.005)
    raise AssertionError("no read came")


@pytest.fixture
def machine(tmp_path, monkeypatch, capsys):
    """Six projects with sixty tasks each, most of them over, and what a watcher saw of them."""
    monkeypatch.setattr(cli, "_oracle_cache", lambda: ScanCache(probe=FakeProbe()))
    monkeypatch.setattr(cli, "_oracle_talk", lambda: RecordingTalk())
    def counted(load):
        def parsed(text):
            COUNTED.parsed += COUNTED.thread is not None and (
                COUNTED.everybody or COUNTED.thread == threading.get_ident())
            return load(text)
        return parsed

    now = time.time()
    projects = []
    for p in range(PROJECTS):
        manifest = make_project(tmp_path, f"Project-{p}")
        projects.append(manifest)
        for s in range(SESSIONS):
            sid, live = f"s{p}-{s}", s < 5
            put_session(manifest, id=sid, name=f"task-{s}", state="working" if live else "torn_down",
                        worktree=str(manifest.root), host_session_id=f"h{p}-{s}", heartbeat=now - 60 * s,
                        history=[{"to": "merged"}] if not live else [])
            put_pipeline(manifest, sid, methodology="tdd", state="green" if live else "committed")
            if live:
                put_attention(manifest, f"h{p}-{s}", pid=os.getpid(), turn="ended",
                              **({"waiting": {"kind": "permission", "message": "x", "since": iso(now - 60)}}
                                 if s == 0 else {}))
        path = queue_path(manifest)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_queue(path, Queue(next=ENTRIES + 1, entries=[
            Entry(f"Q{n}", f"Do the work number {n} of the list") for n in range(1, ENTRIES + 1)]))
    monkeypatch.setenv("INVARIANT_SESSION_ID", "s0-1")
    monkeypatch.chdir(projects[0].root)
    ask = tmp_path / "ask.yaml"
    ask.write_text(yaml.safe_dump({"questions": [ASKED_FOR]}))
    assert cli.main(["ask", "file", str(ask)]) == 0
    store = question_store()
    (filed,) = store.shelf().questions
    for n in range(1, QUESTIONS):
        store.create(replace(filed, id=f"{n:012x}"), {})
    capsys.readouterr()                                  # what the commands said of it
    monkeypatch.setattr(yamlread, "_KEPT", Kept(counted(yamlread._said)))
    monkeypatch.setattr(yaml, "safe_load", counted(yaml.safe_load))
    # What was written just now is read each time, since a disk's clock may be coarse.
    monkeypatch.setattr(kept, "SETTLES_SECONDS", 0.0)
    # How old a read may be is tested elsewhere: here a busy Mac shall not make one too old.
    monkeypatch.setattr(lastlook, "USABLE", 1e9)
    reads, made, ahead, read = [], [], cli._oracle_ahead, Reader.read
    monkeypatch.setattr(Reader, "read", lambda *a: reads.append(1) or read(*a))

    def lasting(*args, **more):
        made.append(ahead(*args, **more))
        made[-1]._pace = replace(made[-1]._pace, at_once=1e9, looked=1e9)
        return made[-1]

    def waited(look):
        """What ``look`` gives, and how many reads of the machine were made before it did."""
        before = len(reads)
        return look(), len(reads) - before

    # The page scans once for itself when it has nothing to do, which is no look's doing.
    prepared, prepare = threading.Event(), lastlook.LastLook.prepare
    monkeypatch.setattr(lastlook.LastLook, "prepare", lambda self: (prepare(self), prepared.set()))
    monkeypatch.setattr(cli, "_oracle_ahead", lasting)
    watcher = Watcher(cli._project_index(), None, cache=cli._oracle_cache())
    key = str(projects[0].state_root)
    return SimpleNamespace(watcher=watcher, reads=reads, waited=waited, prepared=prepared,
                           monkeypatch=monkeypatch, drop=lambda: made[-1].drop(),
                           until_made=lambda: until_made(made[-1]), closes_screens=lambda: setattr(
                               made[-1], "_pace", replace(made[-1]._pace, open=-1.0)), names={
        "project": quote(key), "stop": quote(f"{key}|stop:Q1"),
        "task": quote(f"{key}|stop:session:s0-1"), "conversation": quote(f"{key}|s0-1"),
        "question": filed.id})


@pytest.fixture
def served(machine, oracle_web, monkeypatch):
    """``serve(test)`` runs ``test(ask)`` while the page is served, its thread reading ahead."""
    def serve(test):
        class Server(SimpleNamespace):
            def start(self):
                return ["x"]

            def serve(self):
                token = _paired(DeviceStore(oracle_home()))
                def ask(path):
                    return _get(self.app, f"/api/v1{path}", token=token)

                ask.page = lambda path: _get(self.app, path, token=token)      # today's page beside it
                test(ask)

            def close(self):
                pass

        oracle_web.addresses = [TS4]
        oracle_web.factory = lambda app, *_args, **_more: Server(app=app)
        machine.watcher.tick()
        assert cli.main(["oracle", "web"]) == 0

    return serve


def test_a_look_that_finds_a_read_ready_costs_what_its_row_says(machine, served):
    said = {}

    def test(ask):
        # The first opening makes the screen; from then on it is made with each read.
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        for path, (budget, may) in LOOKS.items():
            asked = path.format(**machine.names)
            assert ask(asked).status == 200, asked
            (answer, took), waited = machine.waited(
                lambda asked=asked: COUNTED.during(lambda: ask(asked)))
            assert json.loads(answer.body)["data"], path
            home = str(oracle_home())
            beyond = [one for one in COUNTED.opened
                      if not one.removeprefix(home).lstrip("/").startswith((TRUSTED, *may))]
            said[path] = (waited, beyond, COUNTED.started, COUNTED.parsed, took <= SLACK * budget or took)

    served(test)
    assert said == {path: (0, [], [], 0, True) for path in LOOKS}


def test_a_look_that_waits_for_a_read_is_seen_though_it_does_nothing_itself(machine, served, monkeypatch):
    """The read is the thread's work and not the answering one's, so only the number of reads tells."""
    shown = appapi.AppFront.answer
    waited = {}

    def test(ask):
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        for path in LOOKS:
            asked = path.format(**machine.names)
            assert ask(asked).status == 200
            with monkeypatch.context() as patched:
                patched.setattr(appapi.AppFront, "answer",
                                lambda *a: (machine.drop(), shown(*a))[1])
                waited[path] = machine.waited(lambda asked=asked: ask(asked))[1]

    served(test)
    assert waited == dict.fromkeys(LOOKS, 1)


def test_a_screen_that_looks_at_the_projects_files_parses_none_again(machine, served):
    said = {}

    def test(ask):
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        for path, (budget, programs) in ANEW.items():
            asked = path.format(**machine.names)
            assert ask(asked).status == 200, asked
            (answer, took), waited = machine.waited(
                lambda asked=asked: COUNTED.during(lambda: ask(asked), everybody=True))
            assert json.loads(answer.body)["data"], path
            records = [one for one in COUNTED.opened if "/sessions/" in one or "/pipelines/" in one]
            said[path] = (waited, records, COUNTED.parsed,
                          len(COUNTED.started) <= programs or len(COUNTED.started),
                          took <= SLACK * budget or took)

    served(test)
    assert said == {path: (0, [], 0, True, True) for path in ANEW}


def test_what_was_left_behind_is_there_before_an_open_screen_asks_again(machine, served):
    """And git is not asked about it once nobody has it open (DEC_ADR_050_I5)."""
    root = Path(cli._project_index().list()[0].root)
    for n in range(FOLDERS):
        git(root, "worktree", "add", "-q", "-b", f"old-{n}", str(root.parent / f"old-{n}"))
    (root.parent / "old-0" / "new.txt").write_text("x")
    asked, never = [], task_wiring.never_landed
    machine.monkeypatch.setattr(task_wiring, "never_landed", lambda path: asked.append(path) or never(path))

    def test(ask):
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        assert asked == []                                 # the app is open, and that screen is not
        first, _ = COUNTED.during(lambda: ask("/leftovers"), everybody=True)
        assert len(COUNTED.started) <= FIRST_LEFT
        folders = json.loads(first.body)["data"]["folders"]
        assert [one["says"] for one in folders] == [
            "No task uses it. 1 change in it never landed.", *["No task uses it. Everything in it has landed."] * 2]
        machine.drop()
        machine.until_made()
        (again, took), waited = machine.waited(lambda: COUNTED.during(lambda: ask("/leftovers")))
        beyond = [one for one in COUNTED.opened if TRUSTED not in one]
        assert (waited, beyond, COUNTED.started, COUNTED.parsed) == (0, [], [], 0)
        assert json.loads(again.body)["data"] == json.loads(first.body)["data"]
        assert took <= SLACK * LEFT_BEHIND[0]
        asked.clear()
        machine.closes_screens()
        machine.drop()
        assert ask("/lines").status == 200                 # of the new read, by which it would have been begun
        machine.until_made()
        assert asked == []

    served(test)


def test_a_sheet_asks_of_its_own_project_alone(machine, served):
    said = {}
    # What a scan has the checkpoints asked for in the background is no sheet's.
    machine.monkeypatch.setattr(cli, "_oracle_gates", lambda: GateCache(evaluate=lambda row: ()))

    def test(ask):
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        for key in SHEETS:
            asked = f"/confirm?key={key.format(**machine.names)}"
            assert ask(asked).status == 200, asked
            (answer, took), waited = machine.waited(
                lambda asked=asked: COUNTED.during(lambda: ask(asked), everybody=True))
            assert json.loads(answer.body)["data"]["title"], key
            records = [one for one in COUNTED.opened if re.search(r"/(sessions|pipelines|attention)/", one)]
            said[key] = (waited, records, COUNTED.parsed, len(COUNTED.started) <= SHEET[1] or COUNTED.started,
                         took <= SLACK * SHEET[0] or took)

    served(test)
    assert said == {key: (0, [], 0, True, True) for key in SHEETS}


@pytest.fixture
def library(machine, monkeypatch):
    """The first project has documents that landed, a user who saw all pages before they changed, and
    tasks that landed on them."""
    entry = cli._project_index().list()[0]
    root, home = Path(entry.root), oracle_home()
    (root / "docs/architecture").mkdir(parents=True)
    (root / "docs/conf.py").write_text("project = 'x'\n")
    (root / "docs/.gitignore").write_text(".venv\n")
    python = root / "docs/.venv/bin/python"
    python.parent.mkdir(parents=True)
    python.touch()
    commits = []
    for n in range(LANDINGS):
        (root / f"docs/p{n}.rst").write_text("x")
        git(root, "add", "-A")
        git(root, "commit", "-qm", f"page {n}")
        commits.append(core_git.resolve_commit(root, "HEAD"))
    commits[-LOST:] = [f"{n:040x}" for n in range(LOST)]
    manifest = Manifest.locate(root)
    path = queue_path(manifest)
    for n, commit in enumerate(commits):
        put_session(manifest, id=f"d-{n}", name=f"landed-{n}", state="torn_down", worktree=str(root),
                    heartbeat=time.time() - 60, history=[{"to": "merged"}], landing={"repo": commit})
    line = [Entry(f"Q{n}", f"Do the work number {n} of the list") for n in range(1, ENTRIES + 1)]
    write_queue(path, Queue(next=ENTRIES + LANDINGS + 1, entries=line + [
        Entry(f"Q{ENTRIES + n + 1}", f"Write page {n}", state="done", session=f"d-{n}") for n in range(LANDINGS)]))

    def built(words):
        folder = Path(entry.root).parent / f"built-{words}"
        shelf.put(make(folder, needs=[], pages={f"p{n}": (f"Page {n}", (
            f"<section id='s'><h1>Page {n}</h1><p>{words if n else 'the same'} {n}</p></section>"), None)
            for n in range(PAGES)}), words, time.time())
        return shelf.edition()

    shelf = Shelf(home / FOLDER, entry.key)
    Looked(home, entry.key).meet(built("then"), 1.0)
    index.Index(home / FOLDER / index.FILE).fill(entry.key, "now", built("now"))
    # A file written just now is read each time, as in the machine around it.
    monkeypatch.setattr(looked, "SETTLES_SECONDS", 0.0)
    core_git.forget()
    return entry.key


def test_the_library_asks_and_reads_once_however_many_pages_there_are(machine, library, served):
    said, first = {}, {}

    def cost(ask, asked, budget):
        (answer, took), waited = machine.waited(lambda: COUNTED.during(lambda: ask(asked), everybody=True))
        body = json.loads(answer.body)
        assert answer.status == 200 and body["data"], asked
        looks = sum("/web/looked/" in one for one in COUNTED.opened)
        return body["data"], (waited, len(COUNTED.started), looks, COUNTED.parsed, took <= SLACK * budget or took)

    def test(ask):
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        for path, (budget, *_) in LIBRARY_FIRST.items():
            shown, first[path] = cost(ask, path.format(**machine.names), budget)
            if path == "/documents":
                assert len(shown["fresh"]) == 20 and shown["more"] == f"and {PAGES - 21} more pages"
            else:
                assert [one["title"] for one in shown["tasks"]] == ["Write page 1"]
        for path, (budget, *_) in LIBRARY.items():
            assert ask(path.format(**machine.names)).status == 200, path
            shown, said[path] = cost(ask, path.format(**machine.names), budget)
        # What another device looked at is in the next answer, and nothing else is read again for it.
        home = oracle_home()
        edition = Shelf(home / FOLDER, library).edition()
        Looked(home, library).saw(edition, "p1", time.time())
        shown, after = cost(ask, "/documents", LIBRARY["/documents"][0])
        assert shown["more"] == f"and {PAGES - 22} more pages" and after[1:4] == (0, 1, 0) and after[4] is True

    served(test)

    def held(said, table):
        return {path: (0, one[1] <= table[path][1] or one[1], one[2], 0, one[4])
                for path, one in said.items()}

    assert held(first, LIBRARY_FIRST) == {
        path: (0, True, looks, 0, True) for path, (_, _, looks) in LIBRARY_FIRST.items()}
    assert held(said, LIBRARY) == {path: (0, True, looks, 0, True) for path, (_, _, looks) in LIBRARY.items()}


def test_a_whole_read_opens_no_record_and_parses_no_text_that_is_as_it_was(machine):
    """What decides how long the first look after a pause takes, and the first after something was done:
    nothing in it is kept by a clock, so it is always the same work (DEC_ADR_050_D7)."""
    budget, programs, beside = READ_ANEW
    index, cache, gates = cli._project_index(), cli._oracle_cache(), None
    reader = cli._oracle_reader(index, OnceALook(cli._oracle_review_reader(index)))

    def read():
        document = assess(scan_all(index, cache=cache), time.time(), gates=gates)
        return reader.read(document, time.time())

    first = read()
    again, took = COUNTED.during(read, everybody=True)
    assert [one.key for one in again.projects] == [one.key for one in first.projects]
    assert COUNTED.parsed == 0
    assert [one for one in COUNTED.opened if re.search(r"/(sessions|pipelines|attention)/", one)] == []
    assert len(COUNTED.started) <= programs * PROJECTS + beside
    assert took <= SLACK * budget


def test_the_weeks_limit_is_the_one_that_stands_in_the_users_file_now(machine, served):
    """In the app and on the old page: what one screen changes, the others say (DEC_ADR_050_D3)."""
    config = home.user_config_path()
    config.parent.mkdir(parents=True, exist_ok=True)
    before = config.read_text() if config.exists() else ""
    assert record_usage(oracle_home(), {"weekly": 50.0, "read_at": time.time()}, time.time())
    said, told = [], []

    def test(ask):
        for written in (before, f"{before}\nchain:\n  weekly_usage_max: 40\n", "chain: [", before):
            config.write_text(written)
            machine.drop()
            app = json.loads(ask("/budget").body)["data"]
            old = re.findall(r"at or over the cap of (\d+)%", ask.page("/api/state").body.decode("utf-8"))
            said.append((app["stands"], app["stops"], set(old)))
            told.append((app["says"], ask.page("/api/state").body.decode("utf-8").count(UNCHECKED)))

    served(test)
    # The third time the file cannot be read, so nobody knows the limit, and both pages say what follows.
    assert said == [("normal", "95 %", set()), ("reached", "40 %", {"40"}), ("unread", "Not known", set()),
                    ("normal", "95 %", set())]
    assert [(says == UNCHECKED, old) for says, old in told] == [
        (False, 0), (False, 0), (True, PROJECTS), (False, 0)]


def test_a_page_that_begins_with_a_file_nobody_can_read_names_no_shipped_limit(machine, served):
    config = home.user_config_path()
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("chain: [")

    def test(ask):
        found = json.loads(ask("/budget").body)
        assert (found["data"]["stops"], found["data"]["says"]) == ("Not known", UNCHECKED)

    served(test)


def test_a_file_cut_inside_a_letter_is_said_as_any_nobody_can_read(machine, served):
    config = home.user_config_path()
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text("")

    def test(ask):
        assert ask("/lines").status == 200 and machine.prepared.wait(60)
        config.write_bytes(b"chain:\n  weekly_usage_max: 4\xff")
        machine.drop()
        shown = [ask(path) for path in ("/lines", "/budget", f"/settings?project={machine.names['project']}")]
        assert [one.status for one in shown] == [200] * 3
        assert "cannot be checked" in shown[0].body.decode("utf-8")
        assert json.loads(shown[1].body)["data"]["says"] == UNCHECKED

    served(test)


def test_what_several_readers_of_a_look_are_given_none_of_them_changes(machine, monkeypatch):
    """Within one look they are given the same settings and the same backlog (DEC_ADR_050_D9)."""
    index, cache = cli._project_index(), cli._oracle_cache()
    reader = cli._oracle_reader(index, OnceALook(cli._oracle_review_reader(index)))
    given, once = [], onelook.once

    def seen(key, ask):
        found = once(key, ask)
        if key[0] in ("settings", "backlog", "queue") and all(found is not one for one, _ in given):
            given.append((found, repr(vars(found) if hasattr(found, "__dict__") else found)))
        return found

    monkeypatch.setattr(onelook, "once", seen)
    reader.read(assess(scan_all(index, cache=cache), time.time(), gates=None), time.time())
    assert len(given) >= 3 * PROJECTS
    assert [one for one, was in given if repr(vars(one) if hasattr(one, "__dict__") else one) != was] == []


def test_an_unchanged_machine_is_not_read_again(machine, served, monkeypatch):
    scans, scan = [], cli._oracle_scan_document
    monkeypatch.setattr(cli, "_oracle_scan_document", lambda *a: scans.append(1) or scan(*a))

    def test(ask):
        first = json.loads(ask("/lines").body)
        time.sleep(1.2)                                    # two glances of the thread
        again = json.loads(ask("/lines").body)
        assert machine.prepared.wait(60)
        assert again["data"] == first["data"] and again["age"] >= first["age"] + 1

    served(test)
    assert len(machine.reads) == 1
    assert len(scans) == 1                                 # once, so that the first after a deed is quick


def test_the_first_load_is_no_bigger_than_its_budget(tmp_path):
    """Counted as it goes out to a browser: the page, what it names and the typeface its styles name, each with its headers."""
    store = DeviceStore(tmp_path)
    app = WebApp(store, lambda: pytest.fail("a file reads no project"), [TS4], app=appfiles.AppFiles.read(appfiles.FOLDER))
    token, sent = _paired(store), {}

    def fetch(path):
        answer = _get(app, path, token=token, headers={"accept-encoding": "gzip, deflate, br, zstd"})
        assert answer.status == 200, path
        sent[path] = len(answer.body) + sum(len(f"{name}: {value}\r\n") for name, value in answer.headers)
        body = gzip.decompress(answer.body) if answer.header("content-encoding") == "gzip" else answer.body
        return body.decode("utf-8", "replace")

    named = set(re.findall(r'(?:src|href)="(/_next/[^"]+)"', fetch("/")))
    styles = [fetch(one) for one in sorted(named)]
    for one in {f"/_next/static/{one}" for text in styles for one in re.findall(r"url\(\.\./(media/[^)]+)\)", text)}:
        fetch(one)
    assert {one.rpartition(".")[2] for one in sent} == {"/", "js", "css", "woff2"}
    assert sum(sent.values()) <= FIRST_LOAD, sent

