"""Repro for BUG_198 -- see the work-item entry (invariant item show BUG_198).

The oracle's health check types its line into a session's window. The entry reports
two symptoms, each with its own test and its own control:

* the line is typed into a window that shows an open question dialog which no filed
  question stands behind, where it is submitted as the user's answer;
* a session whose latest report says it needs the user, or is stuck, and that has
  reported nothing since, is asked again at every interval.

Contract: "The check never types into a window that has an open prompt or question
for the user" and "It does not re-ask a session whose latest report is needs-user or
stuck for the user and has not changed since" (the entry's Expected; ADR-038 D9 gives
the check itself, ADR-045 D21 spares only a session with a filed question).

Everything between Claude Code and tmux is the shipped code: the real hook command
writes the dialog into the attention record, the real report command writes the
report, the watcher's real tick scans both and runs the composition root's own chain
step, whose hands type through the real ``TmuxTyper``. Replaced are only the edges:
the process table (``RecordProbe``, with the ``waiting`` status Claude Code gives
itself while a dialog stands), the clock, and the tmux program, which records what
would have been sent to the pane and shows what the window shows: the screens under
``fixtures/claude_screens``, each captured from Claude Code 2.1.358 in a sealed-off
tmux with a stand-in for the model's API. Beside a dialog it shows the input line,
with what was typed into it and not yet sent.

Asserted (the symptom): the text that reaches the pane. Not asserted: that the check
"fires on elapsed time alone", nor what it does instead of typing. A precondition
raises ``RuntimeError``, so none can pass for the expected failure.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest
from test_oracle_attention import hook
from test_oracle_host_processes import LIVE, Rec, RecordProbe, alive_pids
from test_oracle_scan import HOUR, NOW, make_project, put_session

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.cli.question_desk import dialogs_shown, waiting_counts
from invariant.hosts import claude_code_line, tmux
from invariant.oracle import chain, chainstep
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.recommend import assess
from invariant.oracle.scan import ScanCache, scan_all
from invariant.oracle.watcher import Watcher

HOST = "fb198c4d-1111-2222-3333-444455556666"
SESSION = "s-198"
#: The tty ``RecordProbe`` gives the window's process, as tmux lists its pane.
PANE = "/dev/ttys004\tinvariant-work\t%7\t0\n"
#: What Claude Code 2.1.358 showed, by what stood in its window.
SCREENS = Path(__file__).parent / "fixtures" / "claude_screens"
ASKED = {"tool_name": "AskUserQuestion", "tool_use_id": "toolu_198", "tool_input": {
    "questions": [{"question": "Which layout?", "header": "Layout", "multiSelect": False,
                   "options": [{"label": "Wide", "description": ""},
                               {"label": "Narrow", "description": ""}]}]}}


def screen(name: str) -> str:
    return (SCREENS / f"{name}.txt").read_text(encoding="utf-8")


def _expect(holds: bool, what: str) -> None:
    if not holds:
        raise RuntimeError(f"the repro's precondition does not hold: {what}")


class Window:
    """One session's window, open for five hours by :data:`NOW`, and the oracle's
    watcher over it."""

    def __init__(self, project, monkeypatch) -> None:
        self.base = {"session_id": HOST, "cwd": str(project.root)}
        self.process = Rec(HOST, LIVE, started=NOW - 5 * HOUR, status="busy")
        self.now = NOW
        #: Every text and key tmux was told to send to the pane.
        self.sent: list[str] = []
        #: What stands in the input line and was not sent.
        self.unsent = ""
        #: Whether the window drew something else before the text could go out.
        self.moved = False
        #: What the scan right before the typing answers, where a test says it.
        self.afresh = None
        self.notifier = RecordingNotifier()
        monkeypatch.setattr(cli_main, "_chain_looker", lambda index: self._look)
        monkeypatch.setattr(tmux.Tmux, "__call__", self._tmux)
        monkeypatch.setattr(tmux, "TYPE_PAUSE_SECONDS", 0)
        monkeypatch.setattr(chainstep, "TYPED_SETTLE", 0)
        monkeypatch.setattr(claude_code_line, "LOOK_STEP", 0)
        index = ProjectIndex(oracle_home())
        probe = RecordProbe([self.process], {project.root.name: {HOST: NOW - 30}})
        self.watcher = Watcher(
            index, None, clock=lambda: self.now,
            cache=ScanCache(probe=probe, pid_alive=alive_pids, asked=waiting_counts,
                            dialogs=dialogs_shown),
            chain=cli_main._oracle_chain_step(index, self.notifier))

    def _tmux(self, *args: str) -> tmux.Ran:
        if args[0] == "list-panes":
            return tmux.Ran(0, PANE, "")
        if args[0] == "send-keys":
            _expect(args[1:3] == ("-t", "%7"), f"the pane is the window's: {args}")
            self.sent.append(args[-1])
            self.unsent = "" if args[-1] == "Enter" else self.unsent + args[-1]
            return tmux.Ran(0, "", "")
        if args[:2] == ("set-buffer", "-b"):
            # the text and whether its line still stands there empty, in one call (B198)
            _expect(args[5:10] == (";", "if-shell", "-F", "-t", "%7"), f"one call: {args}")
            if self.moved:
                return tmux.Ran(0, "changed\n", "")
            self.sent.append(args[4])
            self.unsent += args[4]
            return tmux.Ran(0, "drafted\n", "")
        if args[0] == "capture-pane":
            return self.shows()
        return tmux.Ran(1, "", f"no {args[0]} in this test")

    def _look(self, key: str) -> dict | None:
        """The project scanned afresh, as the step's hand does it, over this window's edges."""
        if self.afresh is not None:
            return self.afresh()
        found = scan_all(self.watcher.index, lambda: self.now, self.watcher.cache, select=key)
        return assess(found, self.now)["projects"][0]

    def shows(self) -> tmux.Ran:
        """The window's screen: its dialog, or its input line and what stands in it."""
        if self.process.status == "waiting":
            return tmux.Ran(0, screen("question"), "")
        return tmux.Ran(0, screen("busy").replace("\n❯\xa0\n", f"\n❯\xa0{self.unsent}\n"), "")

    def hook(self, event: str, **body) -> dict:
        code, out = hook(event, {**self.base, **body})
        _expect(code == 0, f"the {event} hook ran")
        return json.loads(out)

    def tick(self, at: float) -> dict:
        """One tick of the watcher at ``at``: the session's row as it was scanned."""
        self.now = at
        rows = [row for project in self.watcher.tick().document["projects"]
                for row in project["rows"] if row.get("session_id") == SESSION]
        _expect(len(rows) == 1 and rows[0]["hosts"][0]["alive"] is True
                and rows[0]["hosts"][0]["tty"] == "ttys004", f"the window is seen: {rows}")
        return rows[0]

    def reports(self, outcome: str) -> None:
        _expect(main(["session", "report", "--id", SESSION, "--outcome", outcome,
                      "--note", "which layout?"]) == 0, "the report was taken")


@pytest.fixture
def window(tmp_path, monkeypatch) -> Window:
    project = make_project(tmp_path, "alpha")
    put_session(project, id=SESSION, name="long-work", state="working",
                origin=str(project.root), host_session_id=HOST, heartbeat=NOW - HOUR)
    monkeypatch.chdir(project.root)
    monkeypatch.setenv("CLAUDE_PID", str(LIVE))
    shown = Window(project, monkeypatch)
    shown.hook("user-prompt-submit", prompt="Go on.")
    return shown


# -- a dialog stands in the window -----------------------------------------------------


def _opens_a_dialog(window: Window) -> None:
    said = window.hook("pre-tool-use", **ASKED).get("hookSpecificOutput", {})
    _expect(said.get("permissionDecision") != "deny", f"the dialog opened: {said}")
    window.process.status = "waiting"


def test_BUG_198_nothing_is_typed_into_a_window_that_shows_an_open_question(window):
    _opens_a_dialog(window)

    row = window.tick(NOW)

    waiting = (row["hosts"][0]["attention"] or {}).get("waiting") or {}
    _expect(waiting.get("kind") == "question" and not waiting.get("filed")
            and row["turn_state"] == "waiting" and not row.get("asks"),
            f"the scan shows an open question that nobody filed: {row}")
    assert window.sent == [], (
        "the window shows an open question for the user, and the oracle typed into it: "
        f"{window.sent}")


def test_control_the_same_window_is_asked_once_its_question_was_answered(window):
    _opens_a_dialog(window)
    window.hook("post-tool-use", **ASKED, tool_response={"answers": {"Which layout?": "Wide"}})
    window.process.status = "busy"

    window.tick(NOW)

    assert window.sent == [chain.HEALTH_LINE, "Enter"]


# -- the session already said that it waits --------------------------------------------


def _asked_again_after(window: Window, outcome: str) -> list[str]:
    """What is typed in the twelve hours after the session answered the check with
    ``outcome`` and reported nothing more."""
    window.tick(NOW)
    _expect(window.sent == [chain.HEALTH_LINE, "Enter"], f"the check asked: {window.sent}")
    window.hook("user-prompt-submit", prompt=chain.HEALTH_LINE)
    window.reports(outcome)
    window.hook("stop")
    window.process.status = "idle"
    window.sent.clear()
    answered = time.time() + 1
    said = window.tick(answered)["report"]
    _expect(said["outcome"] == outcome and window.sent == [], f"the answer was read: {said}")
    for hours in range(1, 13):
        row = window.tick(answered + hours * HOUR)
        _expect(row["report"] == said, "the report is unchanged")
    return window.sent


@pytest.mark.parametrize("outcome", ["needs-user", "stuck"])
def test_BUG_198_a_session_that_said_it_waits_on_the_user_is_not_asked_again(window, outcome):
    typed = _asked_again_after(window, outcome)

    assert typed == [], (
        f"the session's latest report says {outcome} and has not changed since, and it was "
        f"asked again {typed.count(chain.HEALTH_LINE)} times in twelve hours")


def test_control_a_session_that_said_it_is_working_is_asked_at_each_interval(window):
    typed = _asked_again_after(window, "working")

    assert typed.count(chain.HEALTH_LINE) >= 2
