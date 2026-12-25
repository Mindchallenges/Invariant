"""ADR-042 increment 4: a launched window runs in a detached tmux session (D3).

``hosts/tmux``: ``TmuxLauncher``, the second ``Launcher``, runs the plan's own
typed line as the command of ``tmux new-session -d -s invariant-<name>``;
``TmuxPanes`` finds a tty among the panes of invariant's own sessions; and
``TmuxTyper`` and ``TmuxReader`` type into and read such a pane, handing any
other tty to the typer and reader behind them (Terminal's). Every ``tmux``
call goes through an injected runner, so no test starts tmux: each asserts
the argv it would have run.

``host.launch`` (``core/manifest``), ``tmux`` by default, picks the launch
host at the root a window opens in (``cli/main.LAUNCH_HOSTS``); a tmux window
is marked self-closing with nothing armed (``plan_launch``), and
``oracle/closehost`` reads the mark whatever app owns the window. The
oracle's LaunchAgents find ``tmux`` on their ``PATH``.
"""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

import pytest
import yaml
from test_domains import git_project
from test_oracle_start_session import (  # noqa: F401 - fixtures
    _launch_files_here,
    _scan_without_a_probe,
    macos_with_claude,
    project,
    successor,
)

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core.errors import InvariantError, ManifestError
from invariant.core.manifest import Manifest
from invariant.hosts import claude_code_launch as launch
from invariant.hosts import terminal_tabs, tmux
from invariant.hosts.claude_code_talk import ClaudeCodeTalk
from invariant.oracle import closehost, launchd
from invariant.oracle.closehost import HostSeams, end_then_close_tab

TTY = "ttys012"
PANES = (
    "/dev/ttys004\tmy-own\t%1\t0\n"
    f"/dev/{TTY}\tinvariant-demo-1209-0930\t%7\t0\n"
    "/dev/ttys020\tinvariant-gone\t%9\t1\n"
    "garbage line\n"
)


class Runner:
    """``subprocess.run`` for tmux: records each argv and its environment, answers in turn."""

    def __init__(self, *answers, raises=None):
        self.answers = list(answers) or [(0, "", "")]
        self.raises = raises
        self.calls: list[list[str]] = []
        self.envs: list[dict] = []
        self.kwargs: list[dict] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        self.envs.append(kwargs.get("env"))
        self.kwargs.append(kwargs)
        if self.raises is not None:
            raise self.raises
        code, out, err = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        return subprocess.CompletedProcess(argv, code, out, err)


def _tmux(*answers, raises=None, found="/opt/bin/tmux", environ=None):
    run = Runner(*answers, raises=raises)
    return tmux.Tmux(run=run, which=lambda name: found if name == "tmux" else None,
                     environ=environ if environ is not None else {"PATH": "/opt/bin"}), run


def _plan(name="demo-1209-0930", cwd="/work/main"):
    return launch.plan_launch("/opt/bin/claude", name, "hello", Path(cwd), stage=False,
                              self_closing=True)


class Recorder:
    """A typer, reader or closer behind a tmux one: records what reached it."""

    def __init__(self):
        self.calls: list[tuple] = []

    def type(self, tty, line):
        self.calls.append(("type", tty, line))
        return "typed", "terminal"

    def key(self, tty, name):
        self.calls.append(("key", tty, name))
        return "typed", "terminal"

    def keys(self, tty, names, text=""):
        self.calls.append(("keys", tty, list(names), text))
        return "typed", "terminal"

    def read(self, tty):
        self.calls.append(("read", tty))
        return "contents", "terminal text"


# -- the session name ---------------------------------------------------------------


class TestTheSessionName:
    def test_it_is_the_plans_name_behind_the_prefix(self):
        assert tmux.session_name("demo-1209-0930") == "invariant-demo-1209-0930"

    @pytest.mark.parametrize("raw", ["a.b", "a:b", "a b", "a/b", "a·b"])
    def test_a_character_tmux_refuses_becomes_a_dash(self, raw):
        assert tmux.session_name(raw) == "invariant-a-b"

    def test_where_names_the_session_and_how_to_watch_it(self):
        words = tmux.where(_plan())
        assert "invariant-demo-1209-0930" in words
        assert "tmux attach -t invariant-demo-1209-0930" in words


# -- the runner ---------------------------------------------------------------------


class TestTheRunner:
    def test_it_runs_the_found_tmux_without_the_host_markers_or_the_token(self):
        environ = {"PATH": "/opt/bin", "HOME": "/home/u", "CLAUDECODE": "1",
                   "CLAUDE_PID": "42", launch.HANDOFF_ENV: "s:t", "INVARIANT_TAB": "x"}
        runner, run = _tmux((0, "out", "err"), environ=environ)
        ran = runner("list-panes", "-a")
        assert run.calls == [["/opt/bin/tmux", "list-panes", "-a"]]
        assert run.envs[0] == {"PATH": "/opt/bin", "HOME": "/home/u"}
        assert run.kwargs[0]["timeout"] == tmux.TMUX_TIMEOUT_SECONDS
        assert (ran.code, ran.out, ran.err) == (0, "out", "err")

    def test_no_tmux_on_path_cannot_be_run(self):
        runner, run = _tmux(found=None)
        assert runner.path() is None
        with pytest.raises(FileNotFoundError):
            runner("list-panes")
        assert run.calls == []

    def test_a_tmux_that_does_not_answer_is_an_answer_of_its_own(self):
        runner, _ = _tmux(raises=subprocess.TimeoutExpired(["tmux"], 10))
        ran = runner("list-panes")
        assert ran.code != 0
        assert "did not answer" in ran.err

    def test_the_default_environment_is_this_processes(self, monkeypatch):
        monkeypatch.setenv("CLAUDECODE", "1")
        monkeypatch.setenv("SOME_SETTING", "kept")
        run = Runner()
        tmux.Tmux(run=run, which=lambda name: "/opt/bin/tmux")("ls")
        assert "CLAUDECODE" not in run.envs[0]
        assert run.envs[0]["SOME_SETTING"] == "kept"

    def test_the_default_finder_is_path(self, monkeypatch):
        monkeypatch.setattr(tmux.shutil, "which", lambda name: f"/found/{name}")
        assert tmux.Tmux(run=Runner()).path() == "/found/tmux"


# -- finding a pane -------------------------------------------------------------------


class TestFindingAPane:
    def test_a_tty_is_found_among_invariants_own_sessions(self):
        runner, run = _tmux((0, PANES, ""))
        pane = tmux.TmuxPanes(runner).find(TTY)
        assert pane == tmux.Pane(tty=TTY, session="invariant-demo-1209-0930", id="%7",
                                 dead=False)
        assert run.calls == [["/opt/bin/tmux", "list-panes", "-a", "-F", tmux.PANE_FORMAT]]

    def test_a_session_invariant_did_not_name_is_never_found(self):
        runner, _ = _tmux((0, PANES, ""))
        assert tmux.TmuxPanes(runner).find("ttys004") is None

    def test_a_dead_pane_is_found_dead(self):
        runner, _ = _tmux((0, PANES, ""))
        assert tmux.TmuxPanes(runner).find("ttys020").dead is True

    @pytest.mark.parametrize("tty", [None, "", "/dev/ttys012", "ttys012; rm", 12])
    def test_what_is_not_a_tty_asks_tmux_nothing(self, tty):
        runner, run = _tmux((0, PANES, ""))
        assert tmux.TmuxPanes(runner).find(tty) is None
        assert run.calls == []

    def test_no_server_finds_nothing(self):
        runner, _ = _tmux((1, "", "no server running on /tmp/tmux-501/default"))
        assert tmux.TmuxPanes(runner).find(TTY) is None

    def test_no_tmux_finds_nothing(self):
        runner, _ = _tmux(found=None)
        assert tmux.TmuxPanes(runner).find(TTY) is None

    def test_a_tmux_that_cannot_start_finds_nothing(self):
        runner, _ = _tmux(raises=PermissionError("denied"))
        assert tmux.TmuxPanes(runner).find(TTY) is None

    def test_the_default_runner_is_tmux_on_path(self):
        assert isinstance(tmux.TmuxPanes().tmux, tmux.Tmux)


# -- typing ----------------------------------------------------------------------------


def _typer(*answers, fallback=None, raises=None):
    runner, run = _tmux((0, PANES, ""), *answers, raises=raises)
    slept: list[float] = []
    typer = tmux.TmuxTyper(fallback=fallback, panes=tmux.TmuxPanes(runner),
                           sleep=slept.append)
    return typer, run, slept


class TestTyping:
    def test_a_line_is_sent_literally_then_a_return_after_the_pause(self):
        typer, run, slept = _typer()
        assert typer.type(TTY, "-continue; rm -rf ~") == ("typed", "")
        assert run.calls[1:] == [
            ["/opt/bin/tmux", "send-keys", "-t", "%7", "-l", "--", "-continue; rm -rf ~"],
            ["/opt/bin/tmux", "send-keys", "-t", "%7", "Enter"],
        ]
        assert slept == [tmux.TYPE_PAUSE_SECONDS]

    def test_a_line_ending_in_a_semicolon_keeps_it(self):
        # tmux reads a trailing ";" as the end of a command; "\;" is a literal one.
        typer, run, _ = _typer()
        typer.type(TTY, "run it;")
        assert run.calls[1][-1] == "run it\\;"
        assert tmux.literal("no semicolon") == "no semicolon"
        assert tmux.literal(";") == "\\;"

    def test_another_tty_goes_to_the_typer_behind(self):
        behind = Recorder()
        typer, run, _ = _typer(fallback=behind)
        assert typer.type("ttys004", "continue") == ("typed", "terminal")
        assert behind.calls == [("type", "ttys004", "continue")]
        assert len(run.calls) == 1

    def test_with_nothing_behind_another_tty_has_no_tab(self):
        typer, _, _ = _typer()
        assert typer.type("ttys004", "continue") == ("no_tab", "")
        assert typer.key("ttys004", "escape") == ("no_tab", "")
        assert typer.keys("ttys004", ["up"], "x") == ("no_tab", "")

    def test_a_dead_pane_is_not_typed_into(self):
        typer, run, _ = _typer()
        assert typer.type("ttys020", "continue") == ("no_claude", "invariant-gone")
        assert len(run.calls) == 1

    def test_a_send_tmux_refuses_is_failed_and_sends_no_return(self):
        typer, run, slept = _typer((1, "", "can't find pane: %7\n"))
        assert typer.type(TTY, "continue") == ("failed", "can't find pane: %7")
        assert len(run.calls) == 2
        assert slept == []

    def test_a_return_tmux_refuses_is_failed(self):
        typer, _, _ = _typer((0, "", ""), (1, "", ""))
        code, detail = typer.type(TTY, "continue")
        assert code == "failed"
        assert "exited 1" in detail

    def test_a_tmux_gone_between_the_find_and_the_send_is_failed(self):
        runner, _ = _tmux((0, PANES, ""))
        panes = tmux.TmuxPanes(runner)
        panes.find(TTY)
        typer = tmux.TmuxTyper(panes=panes, sleep=lambda s: None)
        runner.which = lambda name: None
        panes.find = lambda tty: tmux.Pane(TTY, "invariant-x", "%7", False)
        code, _ = typer.type(TTY, "continue")
        assert code == "failed"

    def test_escape_is_tmuxs_own_key(self):
        typer, run, _ = _typer()
        assert typer.key(TTY, "escape") == ("typed", "")
        assert run.calls[1:] == [["/opt/bin/tmux", "send-keys", "-t", "%7", "Escape"]]

    def test_a_key_it_does_not_name_runs_nothing(self):
        typer, run, _ = _typer()
        assert typer.key(TTY, "C-c") == ("unknown_key", "C-c")
        assert run.calls == []

    def test_a_key_into_another_tty_goes_behind(self):
        behind = Recorder()
        typer, _, _ = _typer(fallback=behind)
        typer.key("ttys004", "escape")
        assert behind.calls == [("key", "ttys004", "escape")]

    def test_a_key_into_a_dead_pane_is_not_typed(self):
        typer, _, _ = _typer()
        assert typer.key("ttys020", "escape")[0] == "no_claude"

    def test_moves_then_the_text_then_a_return(self):
        typer, run, _ = _typer()
        assert typer.keys(TTY, ["down", "down", "up"], "Other: Up") == ("typed", "")
        assert run.calls[1:] == [
            ["/opt/bin/tmux", "send-keys", "-t", "%7", "Down", "Down", "Up"],
            ["/opt/bin/tmux", "send-keys", "-t", "%7", "-l", "--", "Other: Up"],
            ["/opt/bin/tmux", "send-keys", "-t", "%7", "Enter"],
        ]

    def test_an_answer_ending_in_a_semicolon_keeps_it(self):
        typer, run, _ = _typer()
        typer.keys(TTY, [], "a;")
        assert run.calls[1] == ["/opt/bin/tmux", "send-keys", "-t", "%7", "-l", "--", "a\\;"]

    def test_no_moves_and_no_text_is_a_lone_return(self):
        typer, run, _ = _typer()
        assert typer.keys(TTY, []) == ("typed", "")
        assert run.calls[1:] == [["/opt/bin/tmux", "send-keys", "-t", "%7", "Enter"]]

    def test_a_move_it_does_not_name_runs_nothing(self):
        typer, run, _ = _typer()
        assert typer.keys(TTY, ["up", "left"], "x") == ("unknown_key", "left")
        assert run.calls == []

    def test_moves_into_another_tty_go_behind(self):
        behind = Recorder()
        typer, _, _ = _typer(fallback=behind)
        typer.keys("ttys004", ("up",), "x")
        assert behind.calls == [("keys", "ttys004", ["up"], "x")]

    def test_moves_into_a_dead_pane_are_not_typed(self):
        typer, _, _ = _typer()
        assert typer.keys("ttys020", ["up"])[0] == "no_claude"

    def test_a_move_tmux_refuses_stops_the_step(self):
        typer, run, _ = _typer((1, "", "bad"))
        assert typer.keys(TTY, ["up"], "x") == ("failed", "bad")
        assert len(run.calls) == 2

    def test_the_defaults_are_tmux_on_path_and_a_real_pause(self):
        typer = tmux.TmuxTyper()
        assert isinstance(typer.panes, tmux.TmuxPanes)
        assert typer.sleep is tmux.time.sleep
        assert typer.fallback is None


# -- reading -----------------------------------------------------------------------------


class TestReading:
    def test_the_pane_shows_what_capture_pane_prints(self):
        runner, run = _tmux((0, PANES, ""), (0, "╭─\n│ > \n╰─\n", ""))
        reader = tmux.TmuxReader(panes=tmux.TmuxPanes(runner))
        assert reader.read(TTY) == ("contents", "╭─\n│ > \n╰─\n")
        assert run.calls[1] == ["/opt/bin/tmux", "capture-pane", "-p", "-t", "%7"]

    def test_another_tty_goes_to_the_reader_behind(self):
        behind = Recorder()
        runner, _ = _tmux((0, PANES, ""))
        reader = tmux.TmuxReader(fallback=behind, panes=tmux.TmuxPanes(runner))
        assert reader.read("ttys004") == ("contents", "terminal text")
        assert behind.calls == [("read", "ttys004")]

    def test_with_nothing_behind_another_tty_has_no_tab(self):
        runner, _ = _tmux((0, PANES, ""))
        assert tmux.TmuxReader(panes=tmux.TmuxPanes(runner)).read("ttys004") == ("no_tab", "")

    def test_a_dead_pane_is_not_read(self):
        runner, _ = _tmux((0, PANES, ""))
        reader = tmux.TmuxReader(panes=tmux.TmuxPanes(runner))
        assert reader.read("ttys020") == ("no_claude", "invariant-gone")

    def test_a_capture_tmux_refuses_is_failed(self):
        runner, _ = _tmux((0, PANES, ""), (1, "", "no such pane"))
        reader = tmux.TmuxReader(panes=tmux.TmuxPanes(runner))
        assert reader.read(TTY) == ("failed", "no such pane")

    def test_a_tmux_that_cannot_start_is_failed(self):
        runner, _ = _tmux((0, PANES, ""))
        panes = tmux.TmuxPanes(runner)
        panes.find = lambda tty: tmux.Pane(TTY, "invariant-x", "%7", False)
        runner.which = lambda name: None
        assert tmux.TmuxReader(panes=panes).read(TTY)[0] == "failed"

    def test_the_default_finds_panes_through_tmux_on_path(self):
        assert isinstance(tmux.TmuxReader().panes, tmux.TmuxPanes)


# -- the launcher -------------------------------------------------------------------------


class TestTheLauncher:
    def test_the_typed_line_is_a_detached_sessions_command(self):
        runner, run = _tmux((0, "", ""))
        plan = _plan()
        tmux.TmuxLauncher(runner).launch(plan)
        assert run.calls == [[
            "/opt/bin/tmux", "new-session", "-d", "-s", "invariant-demo-1209-0930",
            "-x", str(tmux.COLUMNS), "-y", str(tmux.ROWS), "-c", "/work/main",
            plan.shell_line,
        ]]

    def test_the_line_is_the_plans_own_marked_self_closing(self):
        plan = _plan()
        words = shlex.split(plan.shell_line)
        assert words[0] == "exec"
        assert f"{launch.TAB_ENV}={launch.SELF_CLOSING}" in words
        assert words[-2:] == [launch.LAUNCH_SHELL, plan.launch_file]

    def test_no_tmux_is_refused_naming_the_fix_and_runs_nothing(self):
        runner, run = _tmux(found=None)
        plan = _plan()
        with pytest.raises(InvariantError) as caught:
            tmux.TmuxLauncher(runner).launch(plan)
        said = str(caught.value)
        assert "brew install tmux" in said
        assert "host.launch: terminal" in said
        assert "invariant oracle install" in said
        assert plan.by_hand in said
        assert run.calls == []

    def test_a_session_tmux_will_not_start_is_refused_with_its_reason(self):
        runner, _ = _tmux((1, "", "duplicate session: invariant-demo-1209-0930\n"))
        plan = _plan()
        with pytest.raises(InvariantError) as caught:
            tmux.TmuxLauncher(runner).launch(plan)
        assert "duplicate session: invariant-demo-1209-0930" in str(caught.value)
        assert plan.by_hand in str(caught.value)

    def test_a_refusal_with_no_words_still_says_so(self):
        runner, _ = _tmux((1, "", ""))
        with pytest.raises(InvariantError, match="exited 1"):
            tmux.TmuxLauncher(runner).launch(_plan())

    def test_a_tmux_that_cannot_start_is_refused(self):
        runner, _ = _tmux(raises=PermissionError("denied"))
        with pytest.raises(InvariantError, match="denied"):
            tmux.TmuxLauncher(runner).launch(_plan())

    def test_the_default_runner_is_tmux_on_path(self):
        assert isinstance(tmux.TmuxLauncher().tmux, tmux.Tmux)


# -- the plan: a window that closes itself with nothing armed ------------------------------


class TestTheSelfClosingPlan:
    def test_self_closing_marks_the_line_and_arms_nothing(self):
        plan = launch.plan_launch("/opt/bin/claude", "x", None, Path("/w"), stage=False,
                                  self_closing=True)
        assert f"{launch.TAB_ENV}={launch.SELF_CLOSING}" in shlex.split(plan.shell_line)
        assert plan.script.splitlines()[-2] == "fi"

    def test_without_it_and_without_a_port_nothing_is_marked(self):
        plan = launch.plan_launch("/opt/bin/claude", "x", None, Path("/w"), stage=False)
        assert launch.TAB_ENV + "=" not in plan.shell_line


# -- host.launch -----------------------------------------------------------------------------


def _manifest(tmp_path, host: dict) -> Manifest:
    return git_project(tmp_path / "p", {
        "version": 1, "project": {"name": "demo"},
        "host": {"kind": "claude_code", **host},
    })


def _configure(root: Path, **host) -> None:
    path = root / ".claude" / "invariant.yaml"
    body = yaml.safe_load(path.read_text(encoding="utf-8"))
    body.setdefault("host", {}).update(host)
    path.write_text(yaml.safe_dump(body), encoding="utf-8")


class TestTheSetting:
    def test_tmux_is_the_default(self, tmp_path):
        assert _manifest(tmp_path, {}).get("host.launch") == "tmux"

    def test_terminal_loads(self, tmp_path):
        assert _manifest(tmp_path, {"launch": "terminal"}).get("host.launch") == "terminal"

    def test_what_a_value_says_is_not_judged_at_load(self, tmp_path):
        assert _manifest(tmp_path, {"launch": "screen"}).get("host.launch") == "screen"

    @pytest.mark.parametrize("value", [None, "", "a\nb", 3, ["tmux"]])
    def test_a_value_that_is_not_one_line_is_refused(self, tmp_path, value):
        with pytest.raises(ManifestError, match="host.launch"):
            _manifest(tmp_path, {"launch": value})


class TestTheLaunchHosts:
    def test_the_registry_names_tmux_and_terminal(self):
        assert set(cli_main.LAUNCH_HOSTS) == {"tmux", "terminal"}

    def test_a_root_with_no_setting_launches_in_tmux(self, tmp_path):
        host = cli_main._launch_host(_manifest(tmp_path, {}).root)
        assert host.launcher is tmux.TmuxLauncher
        assert host.tabs() is None
        assert host.self_closing is True
        assert host.plan_options() == {"tabs": None, "self_closing": True}
        assert host.where(_plan()) == tmux.where(_plan())

    def test_terminal_is_the_terminal_window_and_its_port(self, tmp_path):
        host = cli_main._launch_host(_manifest(tmp_path, {"launch": "terminal"}).root)
        assert host.launcher is launch.TerminalLauncher
        assert isinstance(host.tabs(), terminal_tabs.TerminalAppTabs)
        assert host.self_closing is False
        assert host.where(_plan()) == "a new Terminal window"

    def test_another_name_is_refused_naming_the_ones_there_are(self, tmp_path):
        root = _manifest(tmp_path, {"launch": "screen"}).root
        with pytest.raises(InvariantError) as caught:
            cli_main._launch_host(root)
        assert "'screen'" in str(caught.value)
        assert "tmux" in str(caught.value) and "terminal" in str(caught.value)

    def test_a_root_whose_configuration_does_not_load_takes_the_default(self, tmp_path):
        root = tmp_path / "broken"
        (root / ".claude").mkdir(parents=True)
        (root / ".claude" / "invariant.yaml").write_text("host: [", encoding="utf-8")
        assert cli_main._launch_host(root).launcher is tmux.TmuxLauncher

    def test_the_real_launcher_launches_with_the_roots_launcher(self, tmp_path, monkeypatch):
        launched: list[tuple] = []

        class Fake:
            def __init__(self, name):
                self.name = name

            def launch(self, plan):
                launched.append((self.name, plan.cwd))

        root = _manifest(tmp_path, {"launch": "terminal"}).root
        monkeypatch.setitem(cli_main.LAUNCH_HOSTS, "terminal", lambda: cli_main.LaunchHost(
            launcher=lambda: Fake("terminal"), tabs=lambda: None, self_closing=False,
            where=lambda plan: "w"))
        assert isinstance(cli_main._real_handoff_launcher(), cli_main.ConfiguredLauncher)
        plan = launch.plan_launch("/opt/bin/claude", "x", None, root, stage=False)
        cli_main.ConfiguredLauncher().launch(plan)
        assert launched == [("terminal", str(root))]


# -- the CLI's launches -------------------------------------------------------------------------


class TestTheWindowsInvariantOpens:
    def test_a_start_runs_in_tmux_marked_self_closing_with_nothing_armed(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        assert main(["oracle", "start-session", "demo"]) == 0
        (plan,) = _no_real_terminal_launch.plans
        assert f"{launch.TAB_ENV}={launch.SELF_CLOSING}" in shlex.split(plan.shell_line)
        assert "terminal_tabs" not in plan.script
        out = capsys.readouterr().out
        assert f"opened {tmux.where(plan)} in {plan.cwd}:" in out

    def test_terminal_keeps_the_window_and_its_armed_tab(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        _configure(project, launch="terminal")
        assert main(["oracle", "start-session", "demo"]) == 0
        (plan,) = _no_real_terminal_launch.plans
        assert plan.script.splitlines()[-2] == terminal_tabs.TerminalAppTabs().arm_lines()[0]
        assert "opened a new Terminal window in" in capsys.readouterr().out

    def test_an_unknown_launch_host_launches_nothing(
        self, project, capsys, _no_real_terminal_launch, macos_with_claude, successor  # noqa: F811
    ):
        _configure(project, launch="screen")
        assert main(["oracle", "start-session", "demo"]) == 1
        assert _no_real_terminal_launch.plans == []
        assert "host.launch" in capsys.readouterr().err

    def test_off_macos_the_refusal_names_a_window_not_terminal(
        self, project, capsys, monkeypatch  # noqa: F811
    ):
        monkeypatch.setattr(launch, "host_platform", lambda: "linux")
        with pytest.raises(InvariantError, match="opening a Claude window needs macOS"):
            cli_main._open_claude_window("x", None, project)

    def test_the_dashboards_terminal_step_says_where_it_opened(self, project, monkeypatch):  # noqa: F811
        from invariant.oracle.actions import Step

        monkeypatch.setattr(cli_main, "_open_claude_window",
                            lambda name, note, cwd: (_plan(name, cwd), 4242))
        step = Step(label="resume", kind="terminal", argv=("invariant", "session", "resume"),
                    cwd=str(project), session_name="demo-1209-0930")
        said = cli_main._oracle_terminal(step)
        assert said.startswith("opened a detached tmux session, invariant-")
        assert "pid 4242" in said

    def test_a_handoff_dry_run_previews_its_hosts_plan(
        self, project, capsys, monkeypatch, macos_with_claude  # noqa: F811
    ):
        seen: list[dict] = []
        real = launch.plan_launch

        def spy(*args, **kwargs):
            seen.append(kwargs)
            return real(*args, **kwargs)

        monkeypatch.setattr(launch, "plan_launch", spy)
        monkeypatch.chdir(project)
        main(["session", "start", "dry-run-task"])
        main(["session", "handoff", "--note", "next: tmux preview", "--dry-run"])
        assert seen and seen[0]["self_closing"] is True
        assert seen[0]["tabs"] is None


class TestTheTypedLinesReachATmuxWindow:
    def test_the_chains_typer_is_tmux_before_terminal(self):
        typer = cli_main._real_chain_typer().__self__.typer    # behind its look (BUG_198)
        assert isinstance(typer, tmux.TmuxTyper)
        assert isinstance(typer.fallback, launch.TerminalTyper)

    def test_the_talk_path_types_and_reads_tmux_before_terminal(self):
        talk = cli_main._real_oracle_talk()
        assert isinstance(talk, ClaudeCodeTalk)
        assert isinstance(talk._typer, tmux.TmuxTyper)
        assert isinstance(talk._typer.fallback, launch.TerminalTyper)
        assert isinstance(talk._reader, tmux.TmuxReader)
        assert isinstance(talk._reader.fallback, launch.TerminalReader)


# -- the closers: a window outside Terminal that closes itself --------------------------------


class Ending:
    def __init__(self, *, closes_itself, app):
        self.closes_itself = closes_itself
        self.app = app
        self.order: list[str] = []
        self.alive = True

    def seams(self):
        def self_closing(pid):
            self.order.append("read")
            return self.closes_itself

        def terminate(pid):
            self.order.append("signal")
            self.alive = False

        def close_tab(tty):
            self.order.append("close_tab")
            return "closed_tab", ""

        return HostSeams(records=list, facts=lambda pid: None, alive=lambda pid: self.alive,
                         terminate=terminate, in_terminal=lambda pid: self.app,
                         close_tab=close_tab, sleep=lambda s: None, monotonic=lambda: 0.0,
                         self_closing=self_closing)


class TestTheClosers:
    def test_a_tmux_window_closes_itself_and_terminal_is_asked_nothing(self):
        ending = Ending(closes_itself=True, app=False)
        lines = end_then_close_tab(4242, TTY, ending.seams())
        assert ending.order == ["read", "signal"]
        assert lines[-1] == closehost.OUTCOMES["self_closing"]
        assert "Terminal" not in lines[-1]
        assert closehost.outcome_word(lines[-1]) == "self_closing"

    def test_a_window_outside_terminal_that_does_not_close_itself_is_left(self):
        ending = Ending(closes_itself=False, app=False)
        lines = end_then_close_tab(4242, TTY, ending.seams())
        assert ending.order == ["read", "signal"]
        assert closehost.outcome_word(lines[-1]) == "not_terminal"

    def test_a_window_with_no_tty_reads_nothing(self):
        ending = Ending(closes_itself=True, app=True)
        end_then_close_tab(4242, None, ending.seams())
        assert ending.order == ["signal"]


# -- the oracle's agents ------------------------------------------------------------------------


class TestTheAgentsFindTmux:
    def test_both_agents_path_finds_tmux(self):
        assert "tmux" in launchd.NEEDED_PROGRAMS
        assert "tmux" in launchd.WEB_PROGRAMS
