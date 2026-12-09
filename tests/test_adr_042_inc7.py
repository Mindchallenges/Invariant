"""ADR-042 increment 7: tmux in ``doctor`` and ``init`` (D6, ruling 2).

Where ``host.launch`` is ``tmux``, ``doctor`` has a ``tmux`` row: found with
its version, or missing with the fix line ``brew install tmux``; and ``init``
asks "Install tmux with Homebrew now?" and runs ``brew install tmux`` only on
yes, printing the manual step where there is no Homebrew.

What a launch host needs is data, ``LaunchHost.program`` (``cli/main``);
``hosts/tmux.TmuxProgram`` is tmux's, over increment 4's ``Tmux`` runner and
``hosts/homebrew.Homebrew``; ``cli/onboarding`` owns the roles ``doctor`` and
``init`` ask through and the offer itself. No test runs tmux or brew: the
suite replaces ``_launch_program`` with a program already found, and each test
here injects its own program, runner or ``which``.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli import onboarding
from invariant.cli.main import main
from invariant.core.errors import InvariantError
from invariant.core.home import user_config_path
from invariant.hosts import homebrew, tmux


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


class Runner:
    """``subprocess.run``: records each argv and its keywords, answers in turn."""

    def __init__(self, *answers, raises=None):
        self.answers = list(answers) or [(0, "", "")]
        self.raises = raises
        self.calls: list[list[str]] = []
        self.kwargs: list[dict] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(list(argv))
        self.kwargs.append(kwargs)
        if self.raises is not None:
            raise self.raises
        code, out, err = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        return subprocess.CompletedProcess(argv, code, out, err)


def _which(**found):
    return lambda name: found.get(name)


class Program:
    """A launch host's program: found or not, installable or not, and what an
    install answers. Records each install, and whether the project's
    configuration was written when it ran."""

    name = "tmux"
    fix = "brew install tmux"
    question = "Install tmux with Homebrew now?"
    manual = "install tmux by hand"

    def __init__(self, found=False, installable=True, code=0, found_after=True,
                 watch: Path | None = None):
        self.found = found
        self.can = installable
        self.code = code
        self.found_after = found_after
        self.watch = watch
        self.installs: list[bool] = []

    def probe(self):
        return onboarding.Found("/opt/bin/tmux", "tmux 3.4") if self.found else None

    def installable(self):
        return self.can

    def install(self):
        self.installs.append(self.watch.exists() if self.watch is not None else True)
        self.found = self.found_after
        return self.code


class Prompter:
    def __init__(self, answer=""):
        self.answer = answer
        self.asked: list[tuple[str, list, str]] = []

    def say(self, text):
        pass

    def choose(self, question, options, default):
        self.asked.append((question, [k for k, _ in options], default))
        return self.answer or default

    def ask(self, question, default=""):
        return default


# -- hosts/homebrew ---------------------------------------------------------


class TestHomebrew:
    def test_path_is_brew_on_path(self):
        brew = homebrew.Homebrew(run=Runner(), which=_which(brew="/opt/homebrew/bin/brew"))
        assert brew.path() == "/opt/homebrew/bin/brew"
        assert homebrew.Homebrew(run=Runner(), which=_which()).path() is None

    def test_install_runs_brew_install_with_the_terminals_own_output(self):
        run = Runner((0, None, None))
        brew = homebrew.Homebrew(run=run, which=_which(brew="/opt/homebrew/bin/brew"))
        assert brew.install("tmux") == 0
        assert run.calls == [["/opt/homebrew/bin/brew", "install", "tmux"]]
        # Uncaptured and unbounded: the person watches an install that may take minutes.
        assert run.kwargs[0] == {"check": False}

    def test_install_answers_brews_exit_code(self):
        brew = homebrew.Homebrew(run=Runner((1, None, None)), which=_which(brew="/b/brew"))
        assert brew.install("tmux") == 1

    def test_install_with_no_brew_runs_nothing(self):
        run = Runner()
        assert homebrew.Homebrew(run=run, which=_which()).install("tmux") == homebrew.NOT_RUN
        assert run.calls == []

    def test_install_that_cannot_run_brew_answers_not_run(self):
        brew = homebrew.Homebrew(run=Runner(raises=OSError("gone")), which=_which(brew="/b/brew"))
        assert brew.install("tmux") == homebrew.NOT_RUN

    def test_defaults_are_this_processs_own(self):
        brew = homebrew.Homebrew()
        assert brew.run is subprocess.run
        assert callable(brew.which)


# -- hosts/tmux ---------------------------------------------------------------


def _tmux(*answers, raises=None, found="/opt/bin/tmux"):
    run = Runner(*answers, raises=raises)
    return tmux.Tmux(run=run, which=_which(tmux=found) if found else _which(),
                     environ={"PATH": "/opt/bin"}), run


class TestTmuxVersion:
    def test_version_is_tmux_dash_capital_v(self):
        runner, run = _tmux((0, "tmux 3.4\n", ""))
        assert runner.version() == "tmux 3.4"
        assert run.calls == [["/opt/bin/tmux", "-V"]]

    def test_no_tmux_has_no_version(self):
        runner, run = _tmux(found=None)
        assert runner.version() is None
        assert run.calls == []

    def test_a_refused_or_empty_answer_has_no_version(self):
        assert _tmux((1, "", "boom"))[0].version() is None
        assert _tmux((0, "  \n", ""))[0].version() is None

    def test_a_tmux_that_cannot_run_has_no_version(self):
        assert _tmux(raises=OSError("gone"))[0].version() is None


class TestTmuxProgram:
    def _program(self, tmux_found="/opt/bin/tmux", version=(0, "tmux 3.4\n", ""),
                 brew_found="/opt/homebrew/bin/brew", brew_code=0):
        runner, _ = _tmux(version, found=tmux_found)
        brew_run = Runner((brew_code, None, None))
        brew = homebrew.Homebrew(run=brew_run, which=_which(brew=brew_found) if brew_found
                                 else _which())
        return tmux.TmuxProgram(brew, tmux=runner), brew_run

    def test_its_words_are_the_fix_line_and_the_question(self):
        program, _ = self._program()
        assert program.name == "tmux"
        assert program.fix == "brew install tmux" == tmux.INSTALL_FIX
        assert program.question == "Install tmux with Homebrew now?"
        assert "brew install tmux" in program.manual
        assert "https://brew.sh" in program.manual

    def test_probe_finds_tmux_and_its_version(self):
        program, _ = self._program()
        assert program.probe() == onboarding.Found("/opt/bin/tmux", "tmux 3.4")

    def test_probe_finds_tmux_whose_version_is_unread(self):
        program, _ = self._program(version=(1, "", "no"))
        assert program.probe() == onboarding.Found("/opt/bin/tmux", None)

    def test_probe_answers_none_with_no_tmux(self):
        program, _ = self._program(tmux_found=None)
        assert program.probe() is None

    def test_installable_is_homebrew_on_path(self):
        assert self._program()[0].installable() is True
        assert self._program(brew_found=None)[0].installable() is False

    def test_install_is_brew_install_tmux(self):
        program, brew_run = self._program(brew_code=0)
        assert program.install() == 0
        assert brew_run.calls == [["/opt/homebrew/bin/brew", "install", "tmux"]]

    def test_default_runner_is_a_tmux(self):
        program = tmux.TmuxProgram(homebrew.Homebrew(run=Runner(), which=_which()))
        assert isinstance(program.tmux, tmux.Tmux)


# -- cli/onboarding: the offer --------------------------------------------------


class TestOffer:
    def test_no_program_offers_nothing(self):
        assert onboarding.offer_program(None, "terminal", Prompter()) is None

    def test_a_found_program_is_said_nothing_about(self):
        prompter = Prompter("yes")
        offer = onboarding.offer_program(Program(found=True), "tmux", prompter)
        assert offer == onboarding.ProgramOffer(program="tmux", launch="tmux", found=True)
        assert offer.line is None
        assert prompter.asked == []

    def test_a_run_that_may_not_ask_names_the_fix(self):
        offer = onboarding.offer_program(Program(), "tmux", None)
        assert not offer.found and not offer.asked and not offer.yes
        assert offer.line == (
            "tmux is not on PATH, and host.launch is tmux, so a window invariant "
            "opens is refused until it is: brew install tmux"
        )

    def test_no_installer_prints_the_manual_step_and_asks_nothing(self):
        prompter = Prompter("yes")
        offer = onboarding.offer_program(Program(installable=False), "tmux", prompter)
        assert prompter.asked == []
        assert not offer.asked
        assert offer.line.endswith("refused until it is: install tmux by hand")

    @pytest.mark.parametrize("answer", ["no", ""])
    def test_asked_with_default_no(self, answer):
        prompter = Prompter(answer)
        offer = onboarding.offer_program(Program(), "tmux", prompter)
        assert prompter.asked == [("Install tmux with Homebrew now?", ["no", "yes"], "no")]
        assert offer.asked and not offer.yes
        assert offer.line == (
            "tmux not installed (you were asked, default no); host.launch is tmux, "
            "so a window invariant opens is refused until: brew install tmux"
        )

    def test_yes_is_recorded_and_installs_nothing_yet(self):
        program = Program()
        offer = onboarding.offer_program(program, "tmux", Prompter("yes"))
        assert offer.asked and offer.yes and offer.line is None
        assert program.installs == []

    def test_install_offered_installs_on_yes(self):
        program = Program()
        offer = onboarding.install_offered(
            program, onboarding.offer_program(program, "tmux", Prompter("yes")))
        assert program.installs == [True]
        assert offer.installed
        assert offer.line == "installed tmux with brew install tmux"

    def test_a_failed_install_is_said_with_the_line_to_run(self):
        program = Program(code=1, found_after=False)
        offer = onboarding.install_offered(
            program, onboarding.offer_program(program, "tmux", Prompter("yes")))
        assert not offer.installed
        assert offer.line == (
            "brew install tmux exited 1; tmux was not installed. Run it by hand: "
            "brew install tmux"
        )

    def test_an_install_that_leaves_the_program_unfound_is_said(self):
        program = Program(code=0, found_after=False)
        offer = onboarding.install_offered(
            program, onboarding.offer_program(program, "tmux", Prompter("yes")))
        assert not offer.installed
        assert offer.line == (
            "brew install tmux finished, but tmux is still not on PATH. Run it by "
            "hand: brew install tmux"
        )

    @pytest.mark.parametrize("answer", ["no", None])
    def test_install_offered_without_a_yes_installs_nothing(self, answer):
        program = Program()
        prompter = Prompter(answer) if answer else None
        offer = onboarding.offer_program(program, "tmux", prompter)
        assert onboarding.install_offered(program, offer) is offer
        assert program.installs == []

    def test_install_offered_with_no_offer_is_none(self):
        assert onboarding.install_offered(None, None) is None

    def test_payload(self):
        offer = onboarding.offer_program(Program(), "tmux", None)
        assert offer.payload() == {
            "program": "tmux", "launch": "tmux", "found": False, "asked": False,
            "installed": False, "next": offer.line,
        }


# -- cli/main: the launch host's program ----------------------------------------


class TestLaunchProgram:
    def test_tmux_needs_tmux_installed_with_homebrew(self):
        program = cli_main._real_launch_program("tmux")
        assert isinstance(program, tmux.TmuxProgram)
        assert isinstance(program.brew, homebrew.Homebrew)

    def test_terminal_needs_nothing(self):
        assert cli_main.LAUNCH_HOSTS["terminal"]().program is None
        assert cli_main._real_launch_program("terminal") is None

    def test_an_unknown_name_is_refused_in_the_launchs_words(self):
        with pytest.raises(InvariantError, match="host.launch is 'screen'.*tmux or terminal"):
            cli_main._real_launch_program("screen")

    def test_the_launch_host_lookup_is_shared(self, tmp_path):
        assert cli_main._launch_host(tmp_path).program is not None
        assert cli_main._launch_host_named("terminal").program is None


# -- doctor -------------------------------------------------------------------


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "widgets"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    (root / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "init")
    monkeypatch.chdir(root)
    return root


def _manifest(root: Path, launch: str | None = None) -> None:
    (root / ".claude").mkdir(exist_ok=True)
    host = f"host:\n  launch: {launch}\n" if launch else ""
    (root / ".claude" / "invariant.yaml").write_text(
        f"version: 1\nproject:\n  name: widgets\n  ecosystems: [python]\n{host}",
        encoding="utf-8")


def _doctor(capsys) -> dict[str, dict]:
    capsys.readouterr()
    main(["doctor", "--json"])
    payload = json.loads(capsys.readouterr().out)
    return {row["check"]: row for row in payload["checks"]}


def _given(monkeypatch, program) -> list[str]:
    """The suite's ``_launch_program`` replaced by one answering ``program``
    for a launch host that needs one; the names it was asked for."""
    asked: list[str] = []

    def launch_program(name):
        asked.append(name)
        return program if cli_main._launch_host_named(name).program is not None else None

    monkeypatch.setattr(cli_main, "_launch_program", launch_program)
    return asked


class TestDoctor:
    def test_a_found_tmux_passes_naming_its_version(self, project, capsys, monkeypatch):
        _manifest(project)
        asked = _given(monkeypatch, Program(found=True))
        row = _doctor(capsys)["tmux"]
        assert asked == ["tmux"]
        assert row["ok"] is True and row["warn"] is False
        assert row["detail"] == "tmux 3.4 (/opt/bin/tmux); host.launch is tmux"

    def test_a_version_unread_is_said(self, project, capsys, monkeypatch):
        _manifest(project)
        program = Program(found=True)
        program.probe = lambda: onboarding.Found("/opt/bin/tmux", None)
        _given(monkeypatch, program)
        assert _doctor(capsys)["tmux"]["detail"] == (
            "/opt/bin/tmux, its version unread; host.launch is tmux")

    def test_a_missing_tmux_warns_with_the_fix_line(self, project, capsys, monkeypatch):
        _manifest(project, "tmux")
        _given(monkeypatch, Program())
        capsys.readouterr()
        code = main(["doctor", "--json"])
        rows = {r["check"]: r for r in json.loads(capsys.readouterr().out)["checks"]}
        row = rows["tmux"]
        assert row["ok"] is True and row["warn"] is True
        assert row["detail"] == (
            "MISSING: not on PATH, and host.launch is tmux, so a window invariant "
            "opens is refused; install it: brew install tmux"
        )
        assert code == (1 if any(not r["ok"] for r in rows.values()) else 0)

    def test_terminal_has_no_tmux_row(self, project, capsys, monkeypatch):
        _manifest(project, "terminal")
        _given(monkeypatch, Program())
        rows = _doctor(capsys)
        assert "tmux" not in rows
        assert "host.launch" not in rows

    def test_an_unknown_launch_host_fails_a_row(self, project, capsys, monkeypatch):
        _manifest(project, "screen")
        _given(monkeypatch, Program())
        row = _doctor(capsys)["host.launch"]
        assert row["ok"] is False
        assert "host.launch is 'screen'" in row["detail"]

    def test_the_suite_default_is_a_found_tmux(self, project, capsys):
        _manifest(project)
        row = _doctor(capsys)["tmux"]
        assert row["ok"] is True and row["warn"] is False


# -- init ---------------------------------------------------------------------


def _init(capsys, *argv) -> tuple[int, str]:
    capsys.readouterr()
    code = main(["init", "--home", "repo", "--ecosystem", "python", *argv])
    captured = capsys.readouterr()
    return code, captured.out + captured.err


class TestInit:
    def test_yes_installs_after_every_write(self, project, capsys, monkeypatch):
        program = Program(watch=project / ".claude" / "invariant.yaml")
        _given(monkeypatch, program)
        prompter = Prompter("yes")
        monkeypatch.setattr(cli_main, "_program_install_prompter", lambda args: prompter)
        code, text = _init(capsys)
        assert code == 0, text
        assert prompter.asked == [("Install tmux with Homebrew now?", ["no", "yes"], "no")]
        assert program.installs == [True]
        assert "  - installed tmux with brew install tmux" in text

    def test_no_installs_nothing_and_says_the_fix(self, project, capsys, monkeypatch):
        program = Program()
        _given(monkeypatch, program)
        monkeypatch.setattr(cli_main, "_program_install_prompter", lambda args: Prompter("no"))
        code, text = _init(capsys)
        assert code == 0, text
        assert program.installs == []
        assert "tmux not installed (you were asked, default no)" in text

    def test_a_failed_install_is_not_a_failed_init(self, project, capsys, monkeypatch):
        _given(monkeypatch, Program(code=1, found_after=False))
        monkeypatch.setattr(cli_main, "_program_install_prompter", lambda args: Prompter("yes"))
        code, text = _init(capsys)
        assert code == 0, text
        assert "brew install tmux exited 1" in text

    def test_no_homebrew_prints_the_manual_step(self, project, capsys, monkeypatch):
        _given(monkeypatch, Program(installable=False))
        prompter = Prompter("yes")
        monkeypatch.setattr(cli_main, "_program_install_prompter", lambda args: prompter)
        code, text = _init(capsys)
        assert code == 0, text
        assert prompter.asked == []
        assert "refused until it is: install tmux by hand" in text

    def test_yes_flag_asks_nothing_and_installs_nothing(self, project, capsys, monkeypatch):
        program = Program()
        _given(monkeypatch, program)
        prompter = Prompter("yes")
        monkeypatch.setattr(cli_main, "_program_install_prompter", lambda args: prompter)
        code, text = _init(capsys, "--yes")
        assert code == 0, text
        assert prompter.asked == [] and program.installs == []
        assert "refused until it is: brew install tmux" in text

    def test_a_run_that_may_not_ask_names_the_fix_in_json(self, project, capsys, monkeypatch):
        program = Program()
        _given(monkeypatch, program)
        code, text = _init(capsys, "--json")
        assert code == 0, text
        payload = json.loads(text)
        assert payload["launch_program"] == {
            "program": "tmux", "launch": "tmux", "found": False, "asked": False,
            "installed": False,
            "next": "tmux is not on PATH, and host.launch is tmux, so a window "
                    "invariant opens is refused until it is: brew install tmux",
        }
        assert program.installs == []

    def test_dry_run_installs_nothing_and_names_the_fix(self, project, capsys, monkeypatch):
        program = Program()
        _given(monkeypatch, program)
        code, text = _init(capsys, "--dry-run")
        assert code == 0, text
        assert program.installs == []
        assert "refused until it is: brew install tmux" in text
        assert not (project / ".claude" / "invariant.yaml").exists()

    def test_dry_run_json_carries_the_offer(self, project, capsys, monkeypatch):
        _given(monkeypatch, Program(found=True))
        code, text = _init(capsys, "--dry-run", "--json")
        assert code == 0, text
        assert json.loads(text)["launch_program"]["found"] is True

    def test_a_found_tmux_is_said_nothing_about(self, project, capsys):
        code, text = _init(capsys)
        assert code == 0, text
        assert "tmux" not in text

    def test_terminal_at_the_user_level_offers_nothing(self, project, capsys, monkeypatch):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("defaults:\n  host:\n    launch: terminal\n", encoding="utf-8")
        asked = _given(monkeypatch, Program())
        code, text = _init(capsys, "--json")
        assert code == 0, text
        assert asked == ["terminal"]
        assert json.loads(text)["launch_program"] is None

    def test_an_unknown_launch_host_offers_nothing(self, project, capsys, monkeypatch):
        path = user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("defaults:\n  host:\n    launch: screen\n", encoding="utf-8")
        _given(monkeypatch, Program())
        code, text = _init(capsys, "--json")
        assert code == 0, text
        assert json.loads(text)["launch_program"] is None

    def test_the_prompter_seam_answers_by_interactive(self, monkeypatch):
        import argparse

        args = argparse.Namespace(dry_run=True, json=False)
        assert cli_main._program_install_prompter(args) is None
