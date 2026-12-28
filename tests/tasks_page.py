"""One Mac with one task and its conversation, asked for the app's task (ADR-045 I14).

What the feature's tests share with what records its answers for the app's own tests
(``tasks_recorded``). The feature is put together by the command line's own wiring, the
sending is the talker's, and the ways are the engine's; the window is a recorder, so
nothing is read of a real one and nothing is typed.
"""

from __future__ import annotations

import dataclasses
import json
from types import SimpleNamespace
from urllib.parse import urlencode

from test_adr_044_routes import SHAPES
from test_oracle_conversations import ADDRESS, HOST, OF, Mac, asking, prompting, said
from test_oracle_reads import BILLING, NOW, billing, entry, iso, row, signal, start

from invariant.cli import task_wiring
from invariant.cli.model_choices import effort_words
from invariant.cli.setting_facts import route_words
from invariant.core.routes import Returns, choices
from invariant.oracle import (
    actionroutes,
    hostcards,
    lineroutes,
    slots,
    tasks,
)
from invariant.oracle.actions import Actions
from invariant.oracle.contract.core import read, to_json
from invariant.oracle.contract.tasks import Task
from invariant.oracle.dashboard import SOURCE_SCAN, Loaded
from invariant.oracle.reads import Reader
from invariant.oracle.web import WebApp
from invariant.oracle.webactions import AuditLog, RemoteActions

KEY = f"{BILLING}|stop:Q1"
BY_SESSION = f"{BILLING}|stop:session:s1"
GATE = "guidelines.blocking_verdicts"
#: What adding a task is lent. No task is added here.
NOTHING_ADDED = lineroutes.Lent(desk=None, runs=None, signers=tuple, sign=None,
                                command=("invariant",), root_of={}.get, fresh=lambda: None)
#: What a new conversation is lent. None is opened here.
NOTHING_OPENED = tasks.OpeningLent(desk=None, runs=None, signers=tuple, sign=None,
                                   command=("invariant",), root_of={}.get, fresh=lambda: None,
                                   most=0, clock=lambda: NOW)
#: Another sign-off's screen, so that what opens one is not left out for want of it.
SIGNING = slots.Contribution("oracle-signing", screens=("signoff",))


def found(shape="the user's rule", returns=Returns.ONCE, **more) -> dict:
    """What stops the work, by the engine's own hand."""
    return choices(dataclasses.replace(SHAPES[shape], returns=returns, **more)).to_dict()


def gates(*stops: dict, stale=False, asked=(GATE,), **more) -> dict:
    """The gate cache's answer as a row carries it."""
    return {"pipeline_state": "reviewing", "stale": stale, "timed_out": False, "error": None,
            "owed": [{"rule_id": GATE, "level": "block", "message": "x", "blocks": True,
                      "to": ["committed"], "fix": ""}] if stops else [],
            "choices": list(stops), "asked": list(asked), **more}


def refused(*rules: str) -> dict:
    """What a hook wrote down of a refusal."""
    return {"blocked": {"rules": list(rules or (GATE,)), "surface": "cli",
                        "since": iso(NOW - 600)}}


def step(*argv: str, kind="run", **more) -> dict:
    return {"kind": kind, "argv": ["invariant", *argv], "env": {}, "masked": [], "cwd": "/",
            "reason": "", "label": "", "detail": "", **more}


#: A task that one of the user's own rules refused at its landing.
STOPPED = {"signals": [signal("gate_blocked")], "record": refused(), "gates": gates(found())}


class TaskMac(Mac):
    """The Mac of the conversations' tests, with the task's feature in front of it."""

    def __init__(self, tmp_path, *, entries=None, current=None, turn="ended", waiting=None,
                 host=None, record=None, chain=None,
                 never_landed=lambda path: None, **fields) -> None:
        super().__init__(tmp_path, turn=turn, waiting=waiting, **(host or {}))
        {"permission": prompting, "question": asking}.get(waiting, lambda _: None)(self)
        self.row.update({"turn_state": "idle", **fields})
        self.row["hosts"][0]["attention"].update(record or {})
        self.asked: list[dict] = []          # the sign-offs that wait
        self.ran: list[tuple[str, ...]] = []
        self.ends = (0, "all good")
        self.remote = RemoteActions(
            Actions(self._run, dict, dict, terminal=lambda _step: "opened",
                    preview=lambda _step: "x"),
            self.document, AuditLog(tmp_path / "home"), clock=lambda: self.wall,
            timer=lambda: self.now, spawn=lambda work: work())
        self.chains = billing(
            entries or [entry("Q1", session="s1", state="started", model="large",
                              effort="xhigh")],
            [start()] if current is None else current, self.rows, **(chain or {})).chains
        self.reader = Reader(self.document, lambda _: self.chains, ended=lambda _: {},
                             clock=lambda: self.wall, titles=lambda _: {},
                             effort_words=effort_words, route_words=route_words,
                             **task_wiring.reads_more(self.talk, self.sender, self._desk()))
        self.features: list[slots.Contribution] = []
        #: Whether Oracle keeps watch, and how the alerts stand while they reach no device.
        self.watched, self.unheard = lambda: True, hostcards.Unheard
        self.made = task_wiring.task_page(
            tasks, document=self.document, last=self.document, reads=self.reader.read,
            talk=self.talk, sender=self.sender, remote=self.remote,
            features=lambda: self.features, opening=NOTHING_OPENED, unlanded=never_landed)
        self.features += [lineroutes.contribution(
                              self.reader.read, lambda: self.features, NOTHING_ADDED),
                          self.made, hostcards.HostCards(
                              self.document, watched=lambda: self.watched(),
                              unheard=lambda: self.unheard()).contribution(), SIGNING]
        self.app = WebApp(
            self.store, lambda: Loaded(self.document(), SOURCE_SCAN, 60.0), [ADDRESS],
            clock=lambda: self.wall, talk=self.talk, sender=self.sender, remote=self.remote,
            groups=(*(f.routes for f in self.features if f.routes),
                    actionroutes.group(self.remote, reads=self.reader.read)))

    def _run(self, argv, _cwd, _env):
        self.ran.append(tuple(argv))
        return self.ends

    def _desk(self):
        def request(asked):
            return next(SimpleNamespace(plan={"payload": one}) for one in self.asked
                        if one["id"] == asked)
        return SimpleNamespace(
            view=lambda _rp: {"requests": [{"id": one["id"]} for one in self.asked]},
            desk=SimpleNamespace(request=request))

    # -- the app's door ------------------------------------------------------------

    def ask_app(self, route: str, body=None, **query):
        path = f"/api/v1{route}" + (f"?{urlencode(query)}" if query else "")
        response = self.ask("GET" if body is None else "POST", path, body)
        answer = json.loads(response.body)
        return response.status, answer.get("data", answer.get("error"))

    def look(self, key: str = KEY) -> Task:
        self.reader.drop()
        status, data = self.ask_app("/task", key=key)
        assert status == 200, data
        value = read(Task, data)
        assert to_json(value) == data
        return value

    def choose(self, rule: str, way: str, text: str = ""):
        """A tap on "Tell the agent to do this"."""
        return self.send(text, about={"rule": rule, "way": way, "note": None})

    def cards(self):
        self.reader.drop()
        return slots.waiting(self.features, self.reader.read())

    def talked(self) -> None:
        self.talk.conversations[HOST] = said(
            ("user", "Yes, the dates first."), ("tool", "Ran ls"),
            ("assistant", "The dates are right now."))


__all__ = ["BY_SESSION", "GATE", "HOST", "KEY", "OF", "STOPPED", "TaskMac", "found", "gates",
           "refused", "row", "signal", "step"]
