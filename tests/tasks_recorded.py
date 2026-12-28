"""Records answers of the app's tasks and conversations (ADR-045 I14, I15), and of what
stayed behind (I26B, ruling 47).

They are the engine's, over the ways it really offers, so what the app is shown can be held
to what the engine says:

    PYTHONPATH=src:tests python -m tasks_recorded

writes them. ``test_oracle_tasks_recorded`` records again and compares. What differs from run
to run, a job's number, stands in as a made-up one of the same form.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import test_oracle_leftovers as behind
from tasks_page import HOST, SIGNING, STOPPED, TaskMac, found, gates, refused, step
from test_oracle_conversations import (
    BECAME,
    OF,
    Broken,
    Said,
    Talked,
    Wanting,
    asking,
    prompting,
)
from test_oracle_reads import BILLING, DAY, NOW, entry, offer, signal
from test_oracle_talk import HUE, T0, TOPPINGS, Asked

from invariant.core.home import HOME_ENV
from invariant.core.routes import Returns
from invariant.oracle import slots, talk
from invariant.oracle.contract.core import to_json
from invariant.oracle.contract.shared import Action, Opens
from invariant.oracle.contract.tasks import Step
from invariant.oracle.taskwords import at

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/sessions/tests/recorded.json"

#: The noon they are written at. The machine they are of stands at noon where the test
#: runs, so each time is moved by as much as the two differ, and every Mac writes the same.
_NOON = 1797422400.0
_JOB = re.compile(r'"job": "[\w-]+"')
#: What stands for one use alone, or for one run of the Mac: it differs each time.
_ONCE = re.compile(r'"(turn|boot|id)": "(?!0123456789ab")[\w-]{12,}"')

_FAILING = {
    "signals": [signal("error", "tests")], "plan_done": 5, "plan_total": 7,
    "pipeline": {"methodology": "tdd", "state": "reviewing", "last_test": {"failed": 3}},
    "recommendation": step("pipeline", "test", "--id", "s1", "--selector", "tests/test_sums.py"),
    "chain": {"offered": [offer("pause")]}}


def record(folder: Path) -> dict[str, Any]:
    """Every answer, by its name."""
    def mac(name: str, **fields: Any) -> TaskMac:
        made = TaskMac(folder / name, **fields)
        made.talked()
        return made

    failing = mac("failing", **_FAILING, branch="session/s1", worktree="/work/billing-s1")
    failing.row["hosts"][0]["attach"] = "invariant-round-the-sums"
    failing.row["plan_touched"] = NOW - 7200
    failing.ends = (1, "Three sums are wrong.")
    _, asked = failing.ask_app("/confirm", key=failing.look().step.action.confirm)
    failing.ask_app("/act", {"key": asked["key"], "nonce": asked["nonce"]})

    other = found("a layer's rule", title="The core stands alone", returns=Returns.FILE)
    other["case"]["rule"] = "layers.core"
    waits = mac("signoff", **STOPPED)
    waits.asked = [{"id": "0123456789ab", "session": "s1"}]
    whole = {
        "at_work": mac("at_work", turn="running", turn_state="busy", entries=[
            entry("Q1", session="s1", state="started")]),
        "tests_fail": failing,
        "stopped": mac("stopped", **STOPPED),
        "stopped_twice": mac("twice", **{**STOPPED, "gates": gates(found(), other)}),
        "stopped_unread": mac("unread", **{**STOPPED, "record": refused("test.all_pass"),
                                           "gates": None}),
        "cannot_tell": mac("cannot", **STOPPED, host={"tty": None}),
        "signoff": waits,
        "asks": mac("asks", signals=[signal("waiting", "permission")], waiting="permission"),
        "asks_while_stopped": mac("asks_stopped", **{
            **STOPPED, "signals": [signal("waiting", "permission")]}, waiting="permission"),
        "reported": mac("reported", signals=[signal("stuck", "reported")],
                        report={"outcome": "stuck", "note": "No key for the bank.", "at": None},
                        recommendation=step("context", "--id", "s1")),
        "stopped_closed": mac("stopped_closed", **STOPPED, host={"alive": False}, current=[],
                              recommendation=step("session", "resume", "--id", "s1", "--force",
                                                  kind="terminal")),
        "not_known": mac("not_known", host={"alive": None}, current=[]),
        "reopens": mac("reopens", host={"alive": False}, signals=[signal("host_gone")]),
        "closed": mac("closed", host={"alive": False}, current=[], signals=[signal("host_gone")],
                      recommendation=step("session", "resume", "--id", "s1", "--force",
                                          kind="terminal")),
        "can_land": mac("can_land", signals=[signal("finished", "reviewed")],
                        recommendation=step("session", "merge", "--id", "s1")),
        "waits_for_documents": mac(
            "waits_for_documents", signals=[{**signal("docs_queued"), "alert": False}],
            docs_lock={"held": [{"unit": "policy/docs", "since": NOW - 7200, "held_seconds": 7200,
                                 "queue": ["s2"], "stale": None, "new": False}],
                       "waiting": {"unit": "policy/words", "position": 1, "holder": "s4"}},
            step_debts=[{"step": "install", "count": 2, "since": "4f1c2ab9e0d1"}]),
        "at_a_usage_limit": mac("at_a_usage_limit", signals=[signal("stalled", "limit")],
                                recommendation=step("context", "--id", "s1")),
    }
    return {"tasks": _without_chance({name: _told(one) for name, one in whole.items()}),
            **_conversations(folder / "talks"), "leftovers": _leftovers()}


def _leftovers() -> dict[str, Any]:
    """What is left over in each state of its screen."""
    site, hour = behind.WEBSITE, behind.HOUR
    full = behind.Mac(
        behind.talk("h-1"), behind.talk("h-2", BILLING, quiet=5 * hour, name="mend-the-header"),
        behind.talk("h-3", quiet=6 * DAY, rooted_here=None), behind.talk("h-4", BILLING, quiet=600),
        behind.talk("h-5", quiet=2 * hour, alive=False), behind.folder(),
        behind.folder("/work/website-old", site), behind.folder("/work/billing-torn"),
        behind.folder("/work/billing-new", branch="session/new"))
    full.said = {f"{site}|host:h-1": "The contact form is live. All of it is tested.",
                 f"{BILLING}|host:h-2": "Shall I change the footer too?"}
    full.unlanded = {"/work/billing-old": 0, "/work/website-old": 1, "/work/billing-new": 3}
    could_be_it = behind.talk("h-0", BILLING, quiet=9 * DAY, owned=False)
    could_be_it.adoptable = ["s4"]
    kinds = [behind.talk(f"h-{n}", quiet=(8 * 24 - n) * hour, **more)
             for n, (more, _) in enumerate(behind.WHY.values(), 1) if more]
    reasons = behind.Mac(could_be_it, *kinds, behind.talk("h-gone", quiet=8.5 * DAY, alive=False),
                         behind.talk("h-untold", alive=None, pid=None, pid_source=None))
    held = behind.held()
    # The tasks nothing else leads to, each as it can stand (ruling 47).
    stayed = behind.Mac(
        behind.task(plan_done=3, plan_total=5),
        behind.task("s2", BILLING, "mend-the-monthly-report", closed=None, quiet=5 * hour),
        behind.task("s3", name="look-at-the-form", alive=None, quiet=3 * hour),
        behind.task("s4", name=None, hosts=[], closed=None, quiet=None),
        behind.landed("s5"), behind.landed("s6", site, "print-the-letters", alive=None, stranded=True),
        behind.folder(), behind.talk("h-1"), landings={f"{BILLING}|s5": NOW - DAY})
    return {name: to_json(one.look()) for name, one in {
        "full": full, "tasks": stayed, "reasons": reasons, "nothing": behind.Mac(),
        "held": behind.Mac(behind.talk(), chain=held),
        "asks": behind.Mac(behind.asking(), chain=held),
        "one_unread": behind.Mac(behind.talk(), unread=[BILLING]),
        "none_read": behind.Mac(unread=[BILLING, site])}.items()}


#: Everything an agent may ask for, in the prompt's own words and in what they do.
_ASKS = Wanting(asks="npm install date-tools")
_QUESTION = Step("Answer its question", "Which date counts for an invoice?", Action(
    "question", "Open the question", None, Opens("screen", "question", {"id": "0123456789ab"}),
    None))


def _conversations(folder: Path) -> dict[str, Any]:
    """The conversations in each state the app draws, what became of a sending, and the sheet
    of each choice."""
    def mac(name: str, **fields: Any) -> TaskMac:
        made = TaskMac(folder / name, **fields)
        made.talk.conversations[HOST] = Talked((
            Said("user", "Yes, the dates first.", "k1", NOW - 400),
            Said("tool", "Read sums.py", "k2", NOW - 300), Said("tool", "Ran npm test", "k3", NOW - 200),
            Said("assistant", "The dates are **right** now.\n\n- one\n- two", "k4", NOW - 100)))
        made.talk.listed = (("/clear", "Start the conversation anew"),
                            ("/compact", "Make the conversation shorter"))
        return made

    at_work = {"turn": "running", "turn_state": "busy"}
    waits = {"turn": "running", "turn_state": "waiting"}
    asks = {**waits, "waiting": "permission", "signals": [signal("waiting", "permission")]}
    by_hand = {"entries": [entry("Q9")], "current": []}
    under_way = mac("under_way", **at_work)
    under_way.talk.conversations[HOST] = Talked((
        Said("user", "Yes, the dates first.", "k1", NOW - 400),
        Said("tool", "Read sums.py", "k2", NOW - 300),
        Said("tool", "Ran npm test", "k3", NOW - 200, open=True)))
    permission = prompting(mac("permission", **asks), _ASKS)
    both = prompting(mac("both", **asks), _ASKS)
    both.asked = [{"id": "0123456789ab", "session": "s1"}]
    questions = asking(mac("questions", **{**waits, "waiting": "question", "signals": [
        signal("waiting", "question")]}), Asked("q1", (HUE, TOPPINGS)))
    unread = mac("unread", **asks)
    unread.talk.permissions[HOST] = Broken()
    sign_off = mac("sign_off", **at_work)
    sign_off.asked = [{"id": "0123456789ab", "session": "s1"}]
    filed = mac("filed", **at_work, signals=[signal("waiting", "filed")])
    filed.features[-1:] = [SIGNING, slots.Contribution(
        "oracle-questions", screens=("question",), steps=lambda *_: (_QUESTION,))]
    left = mac("left")
    left.sender._mark(talk.fingerprint(left.row), talk.WHY_NO_CLAUDE)
    alone = mac("alone")
    alone.rows[0] = {**alone.row, "kind": "host", "session_id": None}
    alone.rows[0]["hosts"][0]["launched_name"] = "look-at-the-slow-report"
    long = mac("long")
    long.talk.conversations[HOST] = Talked(tuple(
        Said("assistant" if n % 2 else "user", f"Line {n}", f"k{n}", NOW - 900 + n)
        for n in range(44)), before="k0", whole=False)
    whole = {
        "idle": mac("idle"), "under_way": under_way,
        "calls": mac("calls", signals=[signal("stuck", "reported")]),
        "calls_elsewhere": mac("calls_elsewhere", signals=[signal("stuck", "reported")],
                               host={"tty": None}),
        "permission": permission, "permission_and_sign_off": both, "questions": questions,
        "permission_read_only": prompting(mac("read_only", **asks, host={"tty": None}), _ASKS),
        "asks_unread": unread, "sign_off": sign_off, "filed_question": filed,
        "no_way_to_it": mac("no_way", host={"tty": None}), "no_agent": left,
        "closed": mac("closed", host={"alive": False}, **by_hand),
        "closed_reopens": mac("closed_reopens", host={"alive": False}),
        "closed_task_calls": mac("closed_calls", host={"alive": False}, current=[]),
        "not_known": mac("not_known", host={"alive": None}, **by_hand),
        "not_known_yet": mac("not_known_yet", host={"alive": None}),
        "task_calls": mac("task_calls", signals=[signal("finished", "reviewed")],
                          recommendation=step("session", "merge", "--id", "s1")),
        "nothing_happens": mac("nothing_happens", **at_work, signals=[signal("stuck")]),
        "something_wrong": mac("wrong", signals=[signal("error", "degraded")]), "no_task": alone, "long": long,
    }
    told = {name: one.read(of=f"{OF.partition('|')[0]}|host:{HOST}" if name == "no_task" else OF)
            for name, one in whole.items()}
    sends = {state: _at_noon(made(mac(f"sent_{state}"))) for state, (made, *_) in BECAME.items()}
    again = mac("stopped", **at_work)
    sends["stopping"] = _at_noon(again.post("stop", of=OF, turn=again.read()["turn"])[1])
    sheets = {str(n): _at_noon(permission.get("/choice", choice=n)[1]) for n in (1, 2, 3, 4)}
    return {name: json.loads(_ONCE.sub(r'"\1": "made-up"', json.dumps(one, ensure_ascii=False)))
            for name, one in {"conversations": {name: _at_noon(one) for name, one in told.items()},
                              "sends": sends, "sheets": sheets}.items()}


def _at_noon(told: dict[str, Any]) -> dict[str, Any]:
    """The same with every time counted from the noon they are written at."""
    moved = json.loads(json.dumps(told))
    for one in (*moved.get("turns", ()), *moved.get("sends", ()), moved):
        for name in ("at", "until", "expires"):
            if isinstance(one.get(name), (int, float)):
                one[name] = round(one[name] + _NOON - (NOW if name == "at" else T0), 3)
    return moved


def _told(mac: TaskMac) -> dict[str, Any]:
    told = to_json(mac.look())
    for one in (*told["last"], *told["recent"]):
        if abs(one["at"] - NOW) < DAY:
            one["at"] += _NOON - NOW
    for one in told["technical"]:
        if one["name"] == "Last active":
            one["value"] = at(datetime.fromisoformat(one["value"]).timestamp() + _NOON - NOW)
    return told


def _without_chance(whole: dict[str, Any]) -> dict[str, Any]:
    return json.loads(_JOB.sub('"job": "j1"', json.dumps(whole, ensure_ascii=False)))


def text_of(whole: dict[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()
