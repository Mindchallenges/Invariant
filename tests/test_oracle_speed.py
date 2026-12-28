"""The budget of the app's speed, kept by what can be counted of it (DEC_ADR_050_D6).

A made-up machine of the size this was measured on, served by the command itself with its
thread reading ahead. What a look costs is counted and not timed, since a count is the same on
a busy Mac: whether it waited for a read, which files it opens, whether it starts a program, how much YAML it reads. The one
time is the *processor's* for the thread that answers, held to three times the budget: other
programs take the clock from it and not that count.

A later increment of ADR-050 lowers its figures here in the change that earns them.
"""

from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
from dataclasses import replace
from types import SimpleNamespace
from urllib.parse import quote

import pytest
import yaml
from test_oracle_scan import (
    FakeProbe,
    iso,
    make_project,
    put_attention,
    put_pipeline,
    put_session,
)
from test_oracle_web import TS4, _get, _paired
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli import main as cli
from invariant.core.questionstore import question_store
from invariant.core.queue import Entry, Queue, queue_path, write_queue
from invariant.oracle import appapi, appfiles, lastlook
from invariant.oracle.devices import DeviceStore
from invariant.oracle.home import oracle_home
from invariant.oracle.reads import Reader
from invariant.oracle.scan import ScanCache
from invariant.oracle.talk import RecordingTalk
from invariant.oracle.watcher import Watcher

PROJECTS, SESSIONS, QUESTIONS, ENTRIES = 6, 60, 60, 25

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
#: How much longer the processor may take where other programs fill its caches.
SLACK = 3
#: What the browser fetches before the first screen can be drawn, in bytes.
FIRST_LOAD = 1_100 * 1024


class Counted:
    """What one thread does while it is looked at. An audit hook stays for good, so there is one."""

    def __init__(self) -> None:
        self.thread: int | None = None
        self.opened: list[str] = []
        self.started: list[object] = []
        self.parsed = 0
        sys.addaudithook(self._hook)

    def _hook(self, event: str, args: tuple) -> None:
        if self.thread != threading.get_ident():
            return
        if event == "open":
            self.opened.append(str(args[0]))
        elif event in ("subprocess.Popen", "os.posix_spawn", "os.fork"):
            self.started.append(args[0] if args else event)

    def during(self, work):
        self.opened, self.started, self.parsed = [], [], 0
        self.thread = threading.get_ident()
        try:
            began = time.thread_time()
            answer = work()
            return answer, (time.thread_time() - began) * 1000
        finally:
            self.thread = None


COUNTED = Counted()


@pytest.fixture
def machine(tmp_path, monkeypatch, capsys):
    """Six projects with sixty tasks each, most of them over, and what a watcher saw of them."""
    monkeypatch.setattr(cli, "_oracle_cache", lambda: ScanCache(probe=FakeProbe()))
    monkeypatch.setattr(cli, "_oracle_talk", lambda: RecordingTalk())
    load = yaml.safe_load

    def counted(text):
        COUNTED.parsed += COUNTED.thread == threading.get_ident()
        return load(text)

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
    monkeypatch.setattr(yaml, "safe_load", counted)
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

    monkeypatch.setattr(cli, "_oracle_ahead", lasting)
    watcher = Watcher(cli._project_index(), None, cache=cli._oracle_cache())
    key = str(projects[0].state_root)
    return SimpleNamespace(watcher=watcher, reads=reads, waited=waited,
                           drop=lambda: made[-1].drop(), names={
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
                test(lambda path: _get(self.app, f"/api/v1{path}", token=token))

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
        assert ask("/lines").status == 200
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
        assert ask("/lines").status == 200
        for path in LOOKS:
            asked = path.format(**machine.names)
            assert ask(asked).status == 200
            with monkeypatch.context() as patched:
                patched.setattr(appapi.AppFront, "answer",
                                lambda *a: (machine.drop(), shown(*a))[1])
                waited[path] = machine.waited(lambda asked=asked: ask(asked))[1]

    served(test)
    assert waited == dict.fromkeys(LOOKS, 1)


def test_an_unchanged_machine_is_not_read_again(machine, served, monkeypatch):
    monkeypatch.setattr(cli, "_oracle_scan_document", lambda *a: pytest.fail("it was scanned twice"))

    def test(ask):
        first = json.loads(ask("/lines").body)
        time.sleep(1.2)                                    # two glances of the thread
        again = json.loads(ask("/lines").body)
        assert again["data"] == first["data"] and again["age"] >= first["age"] + 1

    served(test)
    assert len(machine.reads) == 1


def test_the_first_load_is_no_bigger_than_its_budget():
    page = (appfiles.FOLDER / "index.html").read_text("utf-8")
    files = set(re.findall(r'(?:src|href)="/(_next/[^"]+)"', page))
    assert files
    assert len(page) + sum((appfiles.FOLDER / one).stat().st_size for one in files) <= FIRST_LOAD

