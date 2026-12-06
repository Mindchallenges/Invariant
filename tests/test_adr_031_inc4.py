"""ADR-031 increment 4: the phone's words for a window that ends itself (D13).

The chain read carries a landed window's new states and its landing's
outcome, the project's kept-window count and the two start counts of D12.
The panel words them: Now's two lines for an ``ending`` and an ``ongoing``
window, no Now for a window that ended itself or that the user keeps, the
chain line's kept count, the Window open card's note without its fallback
why, the Leave open sheet, and "N started today (M chained)." under What is
going on. The readings are :need:`DEC_ADR_031_I4`'s.
"""

from __future__ import annotations

import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.errors import InvariantError
from invariant.core.manifest import Manifest
from invariant.core.queue import Queue
from invariant.core.store import JsonStore
from invariant.domains.session import SessionDomain
from invariant.oracle import chainstep, chainview, panel
from invariant.oracle.home import oracle_home
from invariant.oracle.index import HomeStore, ProjectIndex
from invariant.oracle.usage import PlanUsage

NOW = time.mktime((2026, 11, 26, 12, 20, 0, 0, 0, -1))
MIN = 60.0
KEY = "/state/demo"
NAME = "demo-IDEA_1"


def _iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat(timespec="seconds")


@pytest.fixture
def home(tmp_path) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    return path


def _landed(state="ending", outcome=None, why=None):
    exit_ = {"exit": "scheduled", "wait": 600, "at": NOW - 5 * MIN, "prompts": 3,
             "outcome": outcome, "outcome_at": None if outcome is None else _iso(NOW)}
    return {"id": "C1", "entry": "Q1", "ref": "IDEA_7", "session": "s9", "name": NAME,
            "pid": 4242, "landed_epoch": NOW - 5 * MIN, "landed": _iso(NOW - 5 * MIN),
            "state": state, "asks": [], "answers": [], "exit": exit_,
            "notice": ({"why": why, "at": _iso(NOW - MIN), "note": None, "detail": None}
                       if state == "notified" else None)}


def _kept(n):
    return [{"session": f"s{i}", "host": f"h{i}", "name": f"w{i}", "pid": 100 + i,
             "since": _iso(NOW), "why": "users", "gone_since_epoch": None}
            for i in range(n)]


def _write(home, landed=None, kept=(), starts=0, state=None):
    project = {"landed": landed, "kept": list(kept),
               "starts": [{"day": chainstep.local_day(NOW)}] * starts
               + [{"day": chainstep.local_day(NOW - 3 * 86400)}]}
    project.update(state or {})
    HomeStore(home).write(chainstep.LEDGER_FILE, {
        "version": 1, "projects": {KEY: project}, "notices": []})


def _queue(*refs):
    queue = Queue()
    for ref in refs:
        queue.add(ref, added_by="user")
    return queue


def _reader(home, sessions=None, queue=None, **kw):
    kwargs = {"sessions": sessions} if sessions is not None else {}
    return chainview.ChainReader(
        home, usage=lambda: PlanUsage(weekly=10.0, weekly_resets_at=None, five_hour=1.0,
                                      five_hour_resets_at=None, read_at=NOW - 60),
        clock=kw.get("clock", lambda: NOW), queues=lambda root: queue or Queue(),
        titles=lambda root, ref: None, **kwargs)


def _doc():
    return {"now": NOW, "projects": [
        {"project": {"key": KEY, "name": "Heap", "root": "/r"}, "rows": []}]}


def _read(home, **kw):
    return _reader(home, **kw).read(_doc())["projects"][KEY]


def _view(home, acting=True, **kw):
    document = _doc()
    chains = _reader(home, **kw).read(document)
    return panel.view(document, acting=acting, jobs=[], starting=True, chains=chains)


def _screen(home, **kw):
    return _view(home, **kw)["chain"]["projects"][KEY]


def _needs(view):
    group = next((g for g in view["groups"] if g["id"] == "needs"), None)
    return group["cards"] if group else []


# -- the read ---------------------------------------------------------------------------------


class TestTheRead:
    def test_the_landed_states_and_outcome(self, home):
        _write(home, _landed("ending", outcome="ended"))
        landed = _read(home)["landed"]
        assert landed["state"] == "ending" and landed["outcome"] == "ended"
        _write(home, _landed("ongoing"))
        landed = _read(home)["landed"]
        assert landed["state"] == "ongoing" and landed["outcome"] is None

    def test_a_landing_with_no_exit_record_has_no_outcome(self, home):
        landed = _landed("watching")
        landed["exit"] = None
        _write(home, landed)
        assert _read(home)["landed"]["outcome"] is None

    def test_the_kept_count(self, home):
        _write(home, kept=_kept(2))
        assert _read(home)["kept"] == 2
        _write(home)
        assert _read(home)["kept"] == 0

    def test_the_two_start_counts(self, home):
        _write(home, starts=2)
        seen = []

        def sessions(root, now):
            seen.append((root, now))
            return 5

        project = _read(home, sessions=sessions)
        assert project["chained_today"] == 2 and project["sessions_today"] == 5
        assert seen == [("/r", NOW)]

    def test_no_session_reader_counts_null(self, home):
        _write(home, starts=1)
        project = _read(home)
        assert project["sessions_today"] is None and project["chained_today"] == 1

    @pytest.mark.parametrize("error", [InvariantError("no manifest"), OSError("gone")])
    def test_a_count_that_raises_is_null(self, home, error):
        _write(home)

        def sessions(root, now):
            raise error

        assert _read(home, sessions=sessions)["sessions_today"] is None

    def test_the_count_is_read_again_once_a_minute(self, home):
        _write(home)
        clock = {"now": NOW}
        calls = []

        def sessions(root, now):
            calls.append(now)
            return len(calls)

        reader = _reader(home, sessions=sessions, clock=lambda: clock["now"])
        assert reader.read(_doc())["projects"][KEY]["sessions_today"] == 1
        clock["now"] = NOW + 30
        assert reader.read(_doc())["projects"][KEY]["sessions_today"] == 1
        clock["now"] = NOW + chainview.PATH_SECONDS
        assert reader.read(_doc())["projects"][KEY]["sessions_today"] == 2

    def test_an_unreadable_ledger_counts_nothing_chained(self, home):
        HomeStore(home).write(chainstep.LEDGER_FILE, {"version": 99, "projects": {}})
        project = _read(home, sessions=lambda root, now: 3)
        assert project["status"] == "unread"
        assert project["kept"] == 0 and project["chained_today"] is None
        assert project["sessions_today"] == 3

    def test_started_today_is_the_steps_own_count(self):
        state = {"starts": [{"day": chainstep.local_day(NOW)}, "junk",
                            {"day": chainstep.local_day(NOW - 86400)}]}
        assert chainstep.started_today(state, NOW) == 1


# -- Now --------------------------------------------------------------------------------------


class TestNow:
    @pytest.mark.parametrize("state, outcome, line", [
        ("ending", None, "Landed · ending its own window"),
        ("ending", "users", "Landed · ending its own window"),
        ("ongoing", None,
         "Landed · work is still running in its window; the chain waits until it finishes"),
    ])
    def test_the_two_new_lines(self, home, state, outcome, line):
        _write(home, _landed(state, outcome=outcome))
        now = _screen(home)["now"]
        assert now["title"] == "Q1 · IDEA_7" and now["line"] == line
        assert now["actions"] == []

    def test_a_window_that_ended_itself_is_not_shown(self, home):
        _write(home, _landed("ending", outcome="ended"))
        assert _screen(home)["now"] is None
        _write(home, None)
        assert _screen(home)["now"] is None

    @pytest.mark.parametrize("state", ["users", "left_open"])
    def test_a_kept_window_is_not_shown(self, home, state):
        _write(home, _landed(state), kept=_kept(1))
        assert _screen(home)["now"] is None

    def test_the_fallback_lines_are_unchanged(self, home):
        _write(home, _landed("watching"))
        assert _screen(home)["now"]["line"] == (
            "Landed · its window is asked to close once it is quiet")


# -- the chain line ---------------------------------------------------------------------------


class TestTheChainLine:
    def _line(self, home, kept, queue=None):
        _write(home, kept=_kept(kept))
        return panel.chain_line(_read(home, queue=queue))

    def test_one_window_kept(self, home):
        assert self._line(home, 1) == "Chain: idle · 1 window kept open"

    def test_more_windows_kept_follow_the_other_counts(self, home):
        assert self._line(home, 2, _queue("IDEA_1", "IDEA_2")) == (
            "Chain: waiting · 2 queued · 2 windows kept open")

    def test_none_kept_adds_nothing(self, home):
        assert self._line(home, 0) == "Chain: idle"

    def test_on_the_projects_row(self, home):
        _write(home, kept=_kept(3))
        document = _doc()
        chains = _reader(home).read(document)
        state = chains["projects"][KEY]
        assert panel.chain_line(state).endswith(" · 3 windows kept open")


# -- the card and the sheet -------------------------------------------------------------------


class TestTheCardAndTheSheet:
    def _card(self, home, why):
        _write(home, _landed("notified", why=why))
        return next(c for c in _needs(_view(home)) if c["row"].endswith("chain:card:landed"))

    def test_the_note_says_the_chain_goes_on(self, home):
        card = self._card(home, "no_answer")
        assert card["note"] == (
            "It landed, but did not answer when asked whether its window may close. "
            "Close ends it; Leave open keeps it, and the chain goes on beside it.")
        assert "chain waits" not in card["note"]

    def test_an_unknown_why_shows_the_note_alone(self, home):
        card = self._card(home, "something_new")
        assert card["note"] == "Close ends it; Leave open keeps it, and the chain goes on beside it."
        assert "still holds the project" not in card["note"]

    def test_the_leave_open_sheet(self, home):
        _write(home, _landed("notified", why="no_answer"))
        document = _doc()
        read = _reader(home).read(document)
        derived = chainview.derive(read, document, f"{KEY}|chain:leave-open", home)
        words = panel.chain_confirm_words(derived.action, derived.name, derived.facts,
                                          derived.argv, derived.cwd, now=NOW)
        assert words["sentence"] == ("Keeps the window where IDEA_7 landed open. The oracle "
                                     "does not ask it again. The chain goes on beside it.")


# -- what is going on -------------------------------------------------------------------------


class TestTheStartCounts:
    def test_both_counts(self, home):
        _write(home, starts=1)
        going = _screen(home, sessions=lambda root, now: 4)["going_on"]
        assert going[-1] == "4 started today (1 chained)."
        assert going[0] == "Nothing is queued in Heap."

    def test_no_session_count(self, home):
        _write(home, starts=2)
        assert _screen(home)["going_on"][-1] == (
            "2 chained started today; the others cannot be counted.")

    def test_an_unread_chain_shows_no_count(self, home):
        HomeStore(home).write(chainstep.LEDGER_FILE, {"version": 99, "projects": {}})
        going = _screen(home, sessions=lambda root, now: 4)["going_on"]
        assert going == ["invariant cannot read this project's chain now."]


# -- the CLI injects the count ----------------------------------------------------------------


def _git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    root.mkdir()
    _git(root, "init", "-q", "-b", "master")
    _git(root, "config", "user.email", "t@example.invalid")
    _git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    assert main(["init", "--home", "repo", "--name", "demo"]) == 0
    _git(root, "add", "-A")
    _git(root, "commit", "-qm", "manifest")
    return root


def test_the_cli_reader_counts_the_projects_sessions(repo):
    manifest = Manifest.locate(repo)
    index = ProjectIndex(oracle_home())
    index.register(manifest, via="manual")
    now = time.time()
    SessionDomain(manifest, JsonStore(manifest.state_root), clock=lambda: now).start("one")
    reader = cli_main._oracle_chain_reader(index)
    assert reader.sessions(str(repo), now) == 1
