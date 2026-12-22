"""ADR-027 ruling 21 (IDEA_062), as ADR-038 increment 2 left it: the landed window.

Ruling 21's ask (the line typed into a landed window, ``oracle chain
consent``, Close and Leave open) was withdrawn by ADR-038 D7; what stays is
how the step follows a landed window and tells the user's own: the person's
prompt count in the attention record, the teardown's heartbeat, and a window
the user typed in since the landing, which is kept and never closed. A
landed window that does not end itself is kept open for the user
(``test_adr_038_inc2``).

No test types into a terminal or closes a window: the step's hands are
recorders.
"""

from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest
from chain_shape import as_one

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.queue import Queue
from invariant.core.store import JsonStore
from invariant.oracle import chain, chainstep
from invariant.oracle.attention import AttentionStore
from invariant.oracle.chain import ChainSettings
from invariant.oracle.chainstep import ChainHands, ChainStep
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ScanCache

NOON = time.mktime((2026, 11, 20, 12, 0, 0, 0, 0, -1))
MIN = 60.0
KEY = "/state/demo"
NAME = "demo-IDEA_1"
#: When the session's record says it was torn down.
LANDED = NOON - 30


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


# -- the step's world ---------------------------------------------------------------------


class Hands:
    def __init__(self):
        self.calls: list[tuple] = []
        self.nudge_code = ("typed", "")
        self.close_error: Exception | None = None
        #: Run in place of the recorded answer, to meddle while it types or closes.
        self.on_nudge = None
        self.on_close = None

    def start(self, key, label, prompt, entry=None):
        self.calls.append(("start", key, label))
        return {"name": f"demo-{label}", "pid": 4242}

    def begin(self, key, entry, ref):
        self.calls.append(("begin", key, entry, ref))
        return entry or "Q50"

    def mark(self, key, entry, state, session=None, reason=None):
        self.calls.append(("mark", key, entry, state, session, reason))

    def fail(self, key, entry, reason, template, retry):
        self.calls.append(("fail", key, entry, reason))
        return {"failed": entry, "triage": "Q90", "retry": None}

    def nudge(self, tty, text):
        self.calls.append(("nudge", tty, text))
        if self.on_nudge is not None:
            return self.on_nudge(tty, text)
        return self.nudge_code

    def close(self, host):
        self.calls.append(("close", host.get("pid")))
        if self.on_close is not None:
            return self.on_close(host)
        if self.close_error is not None:
            raise self.close_error
        return ["Claude ended, and its Terminal tab closed."]

    def kinds(self):
        return [c[0] for c in self.calls]

    def as_hands(self, closer=True, typer=True):
        return ChainHands(start=self.start, begin=self.begin, mark=self.mark, fail=self.fail,
                          nudge=self.nudge if typer else None,
                          close=self.close if closer else None)


class Inputs:
    def __init__(self, queue=None, settings=None):
        self.queue = queue if queue is not None else Queue()
        self.ready = []
        self.settings = settings or ChainSettings()


def _queue(*refs):
    q = Queue()
    for ref in refs:
        q.add(ref, added_by="user")
    return q


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def _step(home, hands, settings=None, notifier=None, closer=True, typer=True, landed_at=LANDED):
    holder = {"inputs": Inputs(_queue("IDEA_1"), settings), "end": "live"}
    step = ChainStep(home, hands.as_hands(closer=closer, typer=typer),
                     notifier if notifier is not None else RecordingNotifier(),
                     reader=lambda root: holder["inputs"],
                     session_end=lambda root, sid: holder["end"],
                     landed_at=lambda root, sid: landed_at,
                     pid_alive=lambda pid: True, log=lambda message: None)
    return step, holder


def _doc(rows=()):
    return {"projects": [{"project": {"key": KEY, "name": "demo", "root": "/work/demo"},
                          "rows": list(rows)}]}


def _session_row(now):
    host = {"host_session_id": "h1", "current": True, "launched_name": NAME, "pid": 4242,
            "alive": True, "tty": "ttys004", "process_start": "x"}
    return {"kind": "session", "session_id": "s9", "name": "work", "state": "working",
            "hosts": [host], "last_activity": now, "signals": []}


def _window(now, quiet=10 * MIN, prompts=4, prompted=LANDED - 600, turn_state="idle",
            alive=True, tty="ttys004", attention=True, kind="host"):
    record = ({"turn": "ended", "prompts": prompts,
               "prompted": _iso(prompted) if prompted is not None else None}
              if attention else None)
    host = {"host_session_id": "h1", "current": True, "launched_name": NAME, "pid": 4242,
            "alive": alive, "tty": tty, "process_start": "x", "attention": record}
    row = {"kind": kind, "hosts": [host], "last_activity": now - quiet,
           "turn_state": turn_state, "signals": []}
    if kind == "session":
        row.update(session_id="s10", name="other", state="working")
    return row


def _ledger(home):
    return json.loads((home / "oracle" / "chain.json").read_text())


def _state(home):
    return as_one(_ledger(home)["projects"][KEY])


#: The final landing's record a scheduled exit leaves (ADR-031 D2).
SCHEDULED = {"exit": "scheduled", "wait": 600, "at": LANDED, "prompts": 4, "outcome": None,
             "outcome_at": None}


def _landed(home, hands, scheduled=True, **kw):
    """A user's chained start that landed at ``NOON``: started, bound, torn down.

    ``scheduled`` gives the session the landing record of an exit its teardown
    scheduled, so the window is followed as ``ending``; without it the window
    did not end itself and is kept open for the user on the tick it lands.
    """
    step, holder = _step(home, hands, **kw)
    step.landing = lambda root, sid: dict(SCHEDULED) if scheduled else None
    step.start_now(KEY, "demo", "/work/demo", chain.Candidate("queue", "IDEA_1", entry="Q1"),
                   ChainSettings(), NOON - 3600)
    holder["inputs"] = Inputs(Queue(), kw.get("settings"))
    step.step(_doc([_session_row(NOON - 3500)]), NOON - 3500)
    holder["end"] = "done"
    actions = step.step(_doc([_window(NOON, quiet=0)]), NOON)
    assert "done" in [a["action"] for a in actions]
    return step, holder


# -- the settings ---------------------------------------------------------------------------


# -- the person's prompts on the attention record (D54) -----------------------------------


class TestThePromptCount:
    def test_a_prompt_counts_and_stamps(self, tmp_path):
        store = AttentionStore(JsonStore(tmp_path), clock=lambda: "2026-11-20T12:00:00+00:00")
        store.prompt("h1")
        store.prompt("h1")
        record = store.read("h1")
        assert record.prompts == 2 and record.prompted == "2026-11-20T12:00:00+00:00"

    def test_a_task_notification_is_not_the_person(self, tmp_path):
        store = AttentionStore(JsonStore(tmp_path), clock=lambda: "2026-11-20T12:00:00+00:00")
        store.background_done("h1", ["t1"])
        record = store.read("h1")
        assert record.prompts is None and record.prompted is None

    def test_an_older_record_counts_from_nothing(self, tmp_path):
        (tmp_path / "attention").mkdir()
        (tmp_path / "attention" / "h1.json").write_text(json.dumps(
            {"host_session_id": "h1", "turn": "ended"}))
        store = AttentionStore(JsonStore(tmp_path), clock=lambda: "t")
        store.prompt("h1")
        assert store.read("h1").prompts == 1


class TestSessionLanded:
    def test_the_heartbeat_of_a_torn_down_session(self, project):
        root = project
        assert chain.session_landed(str(root), "nope") is None
        assert main(["session", "start", "work"]) == 0
        domain = cli_main.Context().sessions
        session = domain.list()[0]
        session.heartbeat = 1234.5
        domain._save(session)
        assert chain.session_landed(str(root), session.id) == 1234.5
        session.heartbeat = None
        domain._save(session)
        assert chain.session_landed(str(root), session.id) is None


# -- the landed window: following and asking ----------------------------------------------


class TestTheLanding:
    def test_a_scheduled_exit_is_followed_as_ending(self, home):
        _landed(home, Hands())
        landed = _state(home)["landed"]
        assert (landed["entry"], landed["ref"], landed["session"], landed["name"]) == (
            "Q1", "IDEA_1", "s9", NAME)
        assert landed["state"] == "ending" and landed["landed_epoch"] == LANDED
        assert "limits" not in landed and "asks" not in landed

    def test_no_exit_is_kept_open_at_once_and_never_asked(self, home):
        """ADR-038 D7: ruling 21's ask is withdrawn; the window is the user's to close."""
        hands = Hands()
        _landed(home, hands, scheduled=False, landed_at=None)
        state = _state(home)
        assert state["landed"] is None
        assert state["kept"][-1]["why"] == chainstep.KEPT_OPEN
        assert state["landings"][-1]["landed_epoch"] == NOON
        assert "nudge" not in hands.kinds() and "close" not in hands.kinds()

    def test_hands_without_a_closer_follow_no_window(self, home):
        _landed(home, Hands(), closer=False)
        assert _state(home).get("landed") is None
        assert _state(home)["kept"] == []

    def test_nothing_starts_beside_it(self, home):
        hands = Hands()
        step, holder = _landed(home, hands)
        holder["inputs"] = Inputs(_queue("IDEA_2"))
        step.step(_doc([_window(NOON + 60, quiet=60)]), NOON + 60)
        assert hands.kinds().count("start") == 1


class TestTheUsersWindow:
    def test_a_turn_typed_after_the_teardown_makes_it_the_users(self, home):
        hands, notifier = Hands(), RecordingNotifier()
        step, _ = _landed(home, hands, notifier=notifier)
        actions = step.step(_doc([_window(NOON + 6 * MIN, quiet=6 * MIN, prompts=5,
                                          prompted=LANDED + 10)]), NOON + 6 * MIN)
        assert [a["action"] for a in actions] == ["your window"]
        # ADR-031 D7, D9: the user's window moves to kept and holds nothing
        state = _state(home)
        assert state["landed"] is None and state["kept"][0]["why"] == "users"
        said = [n for n in notifier.sent if n.subtitle == "chain your window"]
        assert len(said) == 1 and "will not close it" in said[0].message
        later = NOON + 3 * 3600
        assert step.step(_doc([_window(later, quiet=3 * 3600, prompts=5,
                                       prompted=LANDED + 10)]), later) == []
        assert "nudge" not in hands.kinds() and "close" not in hands.kinds()

    def test_a_live_session_in_the_window_makes_it_the_users(self, home):
        step, _ = _landed(home, Hands())
        actions = step.step(_doc([_window(NOON + 6 * MIN, quiet=6 * MIN, kind="session")]),
                            NOON + 6 * MIN)
        assert [a["action"] for a in actions] == ["your window"]

    def test_an_unreadable_attention_record_is_kept_open_once_the_wait_is_over(self, home):
        hands = Hands()
        step, _ = _landed(home, hands)
        early = NOON + 6 * MIN
        assert step.step(_doc([_window(early, quiet=6 * MIN, attention=False)]), early) == []
        late = LANDED + 600 + chainstep.ENDING_GRACE_SECONDS
        actions = step.step(_doc([_window(late, quiet=6 * MIN, attention=False)]), late)
        assert [a["action"] for a in actions] == ["kept"]
        assert _state(home)["kept"][-1]["why"] == chainstep.KEPT_OPEN
        assert "nudge" not in hands.kinds()


# -- the commands ------------------------------------------------------------------------------


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture(autouse=True)
def _scan_without_a_probe(monkeypatch):
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())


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
    monkeypatch.delenv("CLAUDE_PID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root
