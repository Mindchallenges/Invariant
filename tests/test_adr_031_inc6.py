"""ADR-031 increment 6, D16: a window invariant launched closes itself (IDEA_068 part 2).

The terminal-app port (``hosts/terminal_tabs``): ``TerminalTabs`` with its
two operations, the launch file's arm lines and the close by tty, and
Terminal.app's adapter. The launch file runs the arm helper after ``claude``
returns; the helper names the window whose tab holds its tty, starts a
detached settle, and returns; the settle closes that tab only in that
window, on that tty, with no process left. The closers read
``INVARIANT_TAB`` before the signal and leave a self-closing tab alone.

Every Terminal answer here is a fake: no test runs ``osascript``, opens or
closes a window, starts a detached process or reads a real process's
environment. The launch file is run by a real ``/bin/sh`` against a fake
``claude`` and a fake arm line, as the suite already proves the typed line.
"""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest
from test_idea_035_windows import fake_claude, run_at_a_terminal

from invariant.hosts import claude_code_launch as launch
from invariant.hosts import terminal_tabs
from invariant.hosts.terminal_tabs import (
    SELF_CLOSING,
    TAB_ENV,
    TerminalAppTabs,
    arm,
    self_closing,
    settle,
)
from invariant.oracle import closehost
from invariant.oracle.closehost import HostSeams, end_then_close_tab

TTY = "ttys004"
WINDOW = "8123"


class FakeTabs:
    """Terminal's answers, scripted; what was asked of it."""

    def __init__(self, window=("window", WINDOW), closes=(("closed_tab", ""),),
                 lines=()):
        self.window = window
        self.closes = list(closes)
        self.lines = tuple(lines)
        self.asked: list[tuple] = []

    def arm_lines(self):
        return self.lines

    def close(self, tty):
        self.asked.append(("close", tty))
        return ("closed_tab", "")

    def window_of(self, tty):
        self.asked.append(("window_of", tty))
        return self.window

    def close_in_window(self, tty, window):
        self.asked.append(("close_in_window", tty, window))
        return self.closes.pop(0) if len(self.closes) > 1 else self.closes[0]


#: pid -> (ppid, comm): the launch shell 30 under login 20 under Terminal 10.
UNDER_TERMINAL = {30: (20, "sh"), 20: (10, "login"),
                  10: (1, "/System/Applications/Utilities/Terminal.app/Contents/MacOS/Terminal")}


# -- the arm helper ---------------------------------------------------------------------


class TestArm:
    def run(self, tabs, chain=UNDER_TERMINAL, tty=TTY):
        started = []
        said = arm(tty, 30, tabs, lookup=chain.get,
                   start=lambda t, w: started.append((t, w)))
        return said, started

    def test_it_names_the_window_and_starts_the_settle(self):
        tabs = FakeTabs()
        said, started = self.run(tabs)
        assert said == "armed"
        assert tabs.asked == [("window_of", TTY)]
        assert started == [(TTY, WINDOW)]

    @pytest.mark.parametrize("chain", [
        {30: (20, "sh"), 20: (19, "python3"), 19: (1, "launchd")},
        {30: (20, "sh"), 20: (19, "login"), 19: (1, "iTerm2")},
        {30: (20, "sh")},
        {},
    ], ids=["not-under-login", "login-not-under-terminal", "chain-cut", "no-chain"])
    def test_a_launch_file_terminal_does_not_run_asks_nothing(self, chain):
        tabs = FakeTabs()
        said, started = self.run(tabs, chain=chain)
        assert said == "not_launched"
        assert tabs.asked == [] and started == []

    @pytest.mark.parametrize("tty", [None, "", "console", "/dev/ttys004", "ttys004; x"])
    def test_no_terminal_name_asks_nothing(self, tty):
        tabs = FakeTabs()
        said, started = self.run(tabs, tty=tty)
        assert said == "no_tty"
        assert tabs.asked == [] and started == []

    @pytest.mark.parametrize("answer", [
        ("no_tab", ""), ("not_running", ""), ("not_allowed", "-1743"), ("failed", "x"),
        ("window", "eleven"), ("window", ""),
    ])
    def test_any_other_answer_leaves_the_window(self, answer):
        tabs = FakeTabs(window=answer)
        said, started = self.run(tabs)
        assert said == ("failed" if answer[0] == "window" else answer[0])
        assert started == []

    def test_a_start_that_fails_raises_nothing(self):
        def broken(tty, window):
            raise OSError("no fork")

        said = arm(TTY, 30, FakeTabs(), lookup=UNDER_TERMINAL.get, start=broken)
        assert said == "failed"


class TestSettle:
    def clock(self):
        state = {"now": 0.0, "slept": []}

        def sleep(seconds):
            state["slept"].append(seconds)
            state["now"] += seconds

        return state, sleep, (lambda: state["now"])

    def test_a_busy_tab_is_asked_again_until_it_closes(self):
        state, sleep, now = self.clock()
        tabs = FakeTabs(closes=[("busy", "sh"), ("busy", ""), ("closed_window", "")])
        assert settle(TTY, WINDOW, tabs, sleep=sleep, monotonic=now) == "closed_window"
        assert state["slept"] == [terminal_tabs.TAB_POLL_SECONDS] * 2
        assert tabs.asked[0] == ("close_in_window", TTY, WINDOW)

    def test_it_gives_up_at_the_bound(self):
        state, sleep, now = self.clock()
        tabs = FakeTabs(closes=[("busy", "login")])
        assert settle(TTY, WINDOW, tabs, sleep=sleep, monotonic=now) == "busy"
        assert sum(state["slept"]) >= terminal_tabs.TAB_SETTLE_SECONDS

    @pytest.mark.parametrize("code", ["no_window", "no_tab", "not_running", "not_allowed",
                                      "failed", "tab_not_closable", "closed_tab"])
    def test_every_other_answer_is_final(self, code):
        state, sleep, now = self.clock()
        assert settle(TTY, WINDOW, FakeTabs(closes=[(code, "")]), sleep=sleep,
                      monotonic=now) == code
        assert state["slept"] == []

    def test_a_close_that_raises_ends_it_quietly(self):
        class Broken(FakeTabs):
            def close_in_window(self, tty, window):
                raise OSError("gone")

        assert settle(TTY, WINDOW, Broken(), sleep=lambda s: None,
                      monotonic=lambda: 0.0) == "failed"


class TestTheDetachedSettle:
    def test_it_starts_this_module_in_a_session_of_its_own_with_no_streams(self, monkeypatch):
        started = []

        class Popen:
            def __init__(self, argv, **kwargs):
                started.append((argv, kwargs))

        monkeypatch.setattr(terminal_tabs.subprocess, "Popen", Popen)
        terminal_tabs.start_settle(TTY, WINDOW)
        argv, kwargs = started[0]
        assert argv == [sys.executable, "-m", "invariant.hosts.terminal_tabs", "settle",
                        TTY, WINDOW]
        assert kwargs["start_new_session"] is True
        for stream in ("stdin", "stdout", "stderr"):
            assert kwargs[stream] is subprocess.DEVNULL
        assert kwargs["cwd"] == "/"


class TestMain:
    def test_arm_reads_its_own_tty_and_its_parent(self, monkeypatch, capsys):
        seen = []
        monkeypatch.setattr(terminal_tabs, "own_tty", lambda: TTY)
        monkeypatch.setattr(terminal_tabs, "arm",
                            lambda tty, shell, tabs: seen.append((tty, shell, tabs)) or "armed")
        tabs = FakeTabs()
        assert terminal_tabs.main(["arm"], tabs=tabs) == 0
        assert seen == [(TTY, os.getppid(), tabs)]
        assert capsys.readouterr().out.strip() == "armed"

    def test_settle_takes_the_tty_and_window(self, monkeypatch, capsys):
        seen = []
        monkeypatch.setattr(terminal_tabs, "settle",
                            lambda tty, window, tabs: seen.append((tty, window)) or "closed_tab")
        assert terminal_tabs.main(["settle", TTY, WINDOW], tabs=FakeTabs()) == 0
        assert seen == [(TTY, WINDOW)]
        assert "closed_tab" in capsys.readouterr().out

    @pytest.mark.parametrize("argv", [[], ["nope"], ["arm", "x"], ["settle", TTY],
                                      ["settle", TTY, "x1"], ["settle", TTY, WINDOW, "y"]])
    def test_anything_else_is_refused(self, argv, capsys):
        assert terminal_tabs.main(argv, tabs=FakeTabs()) == 2
        assert "usage" in capsys.readouterr().err

    def test_the_real_adapter_is_terminal_apps(self, monkeypatch):
        made = []
        monkeypatch.setattr(terminal_tabs, "settle",
                            lambda tty, window, tabs: made.append(tabs) or "no_window")
        assert terminal_tabs.main(["settle", TTY, WINDOW]) == 0
        assert isinstance(made[0], TerminalAppTabs)

    def test_own_tty_is_the_name_of_standard_input(self, monkeypatch):
        monkeypatch.setattr(terminal_tabs.os, "ttyname", lambda fd: f"/dev/{TTY}")
        assert terminal_tabs.own_tty() == TTY

        def not_a_tty(fd):
            raise OSError("not a tty")

        monkeypatch.setattr(terminal_tabs.os, "ttyname", not_a_tty)
        assert terminal_tabs.own_tty() is None


# -- Terminal.app's adapter ---------------------------------------------------------------


class FakeOsascript:
    def __init__(self, out="", code=0, err=""):
        self.out, self.code, self.err = out, code, err
        self.calls: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        return subprocess.CompletedProcess(argv, self.code, self.out, self.err)


class TestTerminalAppTabs:
    def test_arm_lines_run_the_helper_with_this_interpreter_at_a_terminal(self):
        tabs = TerminalAppTabs(interpreter="/opt/py dir/python3")
        (line,) = tabs.arm_lines()
        assert line == ("if [ -t 0 ]; then '/opt/py dir/python3' -m "
                        "invariant.hosts.terminal_tabs arm >/dev/null 2>&1; fi")

    def test_the_default_interpreter_is_this_one(self):
        assert shlex.quote(sys.executable) in TerminalAppTabs().arm_lines()[0]

    def test_window_of_passes_the_tty_as_an_argument(self):
        run = FakeOsascript(out="window 8123\n")
        assert TerminalAppTabs(run=run).window_of(TTY) == ("window", "8123")
        (argv,) = run.calls
        assert argv[:2] == ["osascript", "-e"]
        assert argv[2] == terminal_tabs.TERMINAL_WINDOW_SCRIPT
        assert argv[3:] == [f"/dev/{TTY}"]

    def test_close_in_window_passes_the_tty_and_the_window_as_arguments(self):
        run = FakeOsascript(out="closed_window\n")
        assert TerminalAppTabs(run=run).close_in_window(TTY, WINDOW) == ("closed_window", "")
        (argv,) = run.calls
        assert argv[2] == terminal_tabs.TERMINAL_WINDOW_TAB_SCRIPT
        assert argv[3:] == [f"/dev/{TTY}", WINDOW]

    def test_a_window_that_is_not_a_number_is_never_asked(self):
        run = FakeOsascript(out="closed_window\n")
        assert TerminalAppTabs(run=run).close_in_window(TTY, "1 or 2") == ("no_window", "")
        assert run.calls == []

    def test_close_by_tty_is_the_tab_closer(self):
        run = FakeOsascript(out="closed_tab\n")
        assert TerminalAppTabs(run=run).close(TTY) == ("closed_tab", "")
        assert run.calls[0][2] == launch.TERMINAL_TAB_SCRIPT

    def test_the_scripts_close_only_an_empty_tab_of_that_window(self):
        script = terminal_tabs.TERMINAL_WINDOW_TAB_SCRIPT
        assert "window id wanted" in script
        assert "if busy of t" in script
        assert "count of procs" in script
        assert 'is not running then return "not_running"' in script
        assert 'is not running then return "not_running"' in terminal_tabs.TERMINAL_WINDOW_SCRIPT


# -- the marker on the process -----------------------------------------------------------


ARGV = "/opt/bin/claude --name p1 --remote-control p1 INVARIANT_TAB=self_closing note"


class FakePs:
    def __init__(self, env, argv=ARGV, code=0):
        self.env, self.argv, self.code = env, argv, code

    def __call__(self, argv, **kwargs):
        out = self.argv + (self.env if "-E" in argv else "")
        return subprocess.CompletedProcess(argv, self.code, out + "\n", "")


class TestSelfClosing:
    def test_the_marker_in_the_environment(self):
        assert self_closing(4242, run=FakePs(f" PATH=/bin {TAB_ENV}={SELF_CLOSING}")) is True

    @pytest.mark.parametrize("env", ["", " PATH=/bin", f" {TAB_ENV}=other",
                                     f" {TAB_ENV}="])
    def test_anything_else_is_not(self, env):
        assert self_closing(4242, run=FakePs(env)) is False

    def test_the_argv_is_never_read_as_environment(self):
        assert self_closing(4242, run=FakePs(" PATH=/bin")) is False

    def test_a_ps_that_fails_is_not(self):
        assert self_closing(4242, run=FakePs(f" {TAB_ENV}={SELF_CLOSING}", code=1)) is False


# -- the closers leave a self-closing tab alone -------------------------------------------


class Ending:
    def __init__(self, *, closes_itself, app=True, raises=False):
        self.closes_itself = closes_itself
        self.app = app
        self.raises = raises
        self.order: list[str] = []
        self.alive = True

    def self_closing(self, pid):
        self.order.append("read")
        if self.raises:
            raise OSError("ps failed")
        return self.closes_itself

    def terminate(self, pid):
        self.order.append("signal")
        self.alive = False

    def close_tab(self, tty):
        self.order.append("close_tab")
        return ("closed_tab", "")

    def seams(self):
        return HostSeams(records=list, facts=lambda pid: None, alive=lambda pid: self.alive,
                         terminate=self.terminate, in_terminal=lambda pid: self.app,
                         close_tab=self.close_tab, sleep=lambda s: None,
                         monotonic=lambda: 0.0, self_closing=self.self_closing)


class TestTheClosersFallback:
    def test_a_self_closing_window_gets_no_tab_close(self):
        ending = Ending(closes_itself=True)
        lines = end_then_close_tab(4242, TTY, ending.seams())
        assert ending.order == ["read", "signal"]
        assert lines[-1] == closehost.OUTCOMES["self_closing"]
        assert closehost.outcome_word(lines[-1]) == "self_closing"

    def test_any_other_window_keeps_todays_tab_close(self):
        ending = Ending(closes_itself=False)
        lines = end_then_close_tab(4242, TTY, ending.seams())
        assert ending.order == ["read", "signal", "close_tab"]
        assert closehost.outcome_word(lines[-1]) == "closed_tab"

    def test_an_environment_that_cannot_be_read_is_the_fallback(self):
        ending = Ending(closes_itself=True, raises=True)
        lines = end_then_close_tab(4242, TTY, ending.seams())
        assert ending.order == ["read", "signal", "close_tab"]
        assert closehost.outcome_word(lines[-1]) == "closed_tab"

    def test_only_a_window_on_a_tty_is_asked(self):
        # Since ADR-042 increment 4 the mark is read whatever owns the window:
        # a tmux session's closes itself outside Terminal (DEC_ADR_042_I4).
        ending = Ending(closes_itself=False, app=False)
        lines = end_then_close_tab(4242, TTY, ending.seams())
        assert ending.order == ["read", "signal"]
        assert closehost.outcome_word(lines[-1]) == "not_terminal"
        ending = Ending(closes_itself=True)
        end_then_close_tab(4242, None, ending.seams())
        assert ending.order == ["signal"]

    def test_a_seam_set_without_the_reader_behaves_as_before(self):
        seams = Ending(closes_itself=True).seams()
        plain = HostSeams(records=seams.records, facts=seams.facts, alive=lambda pid: False,
                          terminate=lambda pid: None, in_terminal=lambda pid: True,
                          close_tab=lambda tty: ("closed_window", ""), sleep=lambda s: None,
                          monotonic=lambda: 0.0)
        assert closehost.outcome_word(end_then_close_tab(4242, TTY, plain)[-1]) \
            == "closed_window"


# -- the launch file and the typed line ---------------------------------------------------


def plan(tabs=None, note="hello", cwd="/work/a dir", claude="/opt/bin/claude"):
    return launch.plan_launch(claude, "p1-idea", note, Path(cwd), stage=False, tabs=tabs)


class TestThePlan:
    def test_a_plan_with_the_port_marks_the_typed_line_and_ends_with_its_lines(self):
        tabs = FakeTabs(lines=("echo arm-1", "echo arm-2"))
        made = plan(tabs)
        words = shlex.split(made.shell_line)
        assert f"{TAB_ENV}={SELF_CLOSING}" in words
        assert words.index(f"{TAB_ENV}={SELF_CLOSING}") > words.index(TAB_ENV)
        lines = made.script.splitlines()
        assert lines[-3:] == ["echo arm-1", "echo arm-2", "exit 0"]
        pause = next(i for i, line in enumerate(lines) if line == "fi")
        assert pause < lines.index("echo arm-1")

    def test_a_plan_without_the_port_is_as_before(self):
        made = plan()
        assert f"{TAB_ENV}={SELF_CLOSING}" not in shlex.split(made.shell_line)
        assert made.script.splitlines()[-2:] == ["fi", "exit 0"]

    def test_a_port_with_no_lines_marks_nothing(self):
        made = plan(FakeTabs(lines=()))
        assert f"{TAB_ENV}={SELF_CLOSING}" not in shlex.split(made.shell_line)

    def test_the_marker_is_a_host_marker_so_no_other_window_inherits_it(self):
        assert TAB_ENV in launch.HOST_MARKERS
        assert TAB_ENV not in launch.without_host_markers({TAB_ENV: SELF_CLOSING})
        words = shlex.split(plan(FakeTabs(lines=("true",))).shell_line)
        assert words[words.index(TAB_ENV) - 1] == "-u"

    def test_the_length_check_counts_the_marker(self, monkeypatch):
        tabs = FakeTabs(lines=("true",))
        typed = len((plan(tabs).shell_line + "\n").encode())
        monkeypatch.setattr(launch, "MAX_CANON", typed - 1)
        with pytest.raises(launch.InvariantError, match="would be"):
            plan(tabs)


class TestARealShellRunsTheArmLines:
    def run(self, tmp_path, body, tabs, stdin=subprocess.DEVNULL):
        fake = fake_claude(tmp_path, body)
        staged = launch.plan_launch(str(fake), "p1-idea", "a note", tmp_path, tabs=tabs)
        return subprocess.run(["/bin/sh", "-c", staged.shell_line], capture_output=True,
                              text=True, stdin=stdin, timeout=30, check=False)

    def test_they_run_after_claude_whatever_it_returned(self, tmp_path):
        mark = tmp_path / "armed"
        order = tmp_path / "order"
        for status in (0, 3, 143):
            mark.unlink(missing_ok=True)
            tabs = FakeTabs(lines=(f"echo armed >> {shlex.quote(str(order))}",
                                   f": > {shlex.quote(str(mark))}"))
            body = (f"open({str(order)!r}, 'a').write('claude\\n'); "
                    f"sys.exit({status})")
            proc = self.run(tmp_path, body, tabs)
            assert proc.returncode == 0
            assert mark.exists()
        assert order.read_text().split() == ["claude", "armed"] * 3

    def test_the_marker_reaches_claude(self, tmp_path):
        captured = tmp_path / "env"
        body = f"open({str(captured)!r}, 'w').write(os.environ.get('{TAB_ENV}', ''))"
        assert self.run(tmp_path, body, FakeTabs(lines=("true",))).returncode == 0
        assert captured.read_text() == SELF_CLOSING

    def test_a_checkout_that_cannot_be_entered_arms_nothing(self, tmp_path):
        mark = tmp_path / "armed"
        fake = fake_claude(tmp_path, "sys.exit(0)")
        staged = launch.plan_launch(str(fake), "p1-idea", None, tmp_path / "gone",
                                    tabs=FakeTabs(lines=(f": > {shlex.quote(str(mark))}",)))
        proc = subprocess.run(["/bin/sh", "-c", staged.shell_line], capture_output=True,
                              text=True, stdin=subprocess.DEVNULL, timeout=30, check=False)
        assert proc.returncode == 1
        assert not mark.exists()

    def test_the_real_arm_line_is_quiet_and_asks_nothing_outside_a_terminal_tab(
            self, tmp_path):
        """Run from a test's shell the helper finds no login under Terminal: no osascript."""
        tabs = TerminalAppTabs()
        proc = self.run(tmp_path, "sys.exit(0)", tabs)
        assert proc.returncode == 0
        assert proc.stdout == "" and proc.stderr == ""


class TestThePause:
    def test_a_failure_after_the_start_up_window_does_not_pause(self, tmp_path, monkeypatch):
        monkeypatch.setattr(launch, "LAUNCH_PAUSE_SECONDS", 0)
        code, said = run_at_a_terminal(
            tmp_path, "import time; time.sleep(1.2); sys.exit(2)", answer=b"\n")
        assert "Press Return" not in said
        assert code == 0

    def test_a_failed_start_still_pauses(self, tmp_path):
        code, said = run_at_a_terminal(tmp_path, "sys.exit(2)", answer=b"\n")
        assert "claude exited with status 2. Press Return to close this window." in said
        assert code == 0
