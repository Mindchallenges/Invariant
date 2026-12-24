"""ADR-045 increment 17: ``invariant config set`` and ``config show``."""

from __future__ import annotations

import json

import pytest
import yaml
from settings_projects import TEXT, git, make, text_of
from webauthn_fake import Authenticator

from invariant.cli import main as cli
from invariant.cli.setting_wiring import unallowed
from invariant.core.home import user_config_path
from invariant.core.manifest import Manifest
from invariant.core.signing import Assertion
from invariant.core.signingstore import signing_home

ROUTE, PUSH, COVER = "methodology.pipeline", "session.push", "methodology.gates.coverage_min"


@pytest.fixture
def billing(tmp_path, monkeypatch):
    root = make(tmp_path / "billing", "Billing")
    monkeypatch.chdir(root)
    return root


@pytest.fixture
def run(capsys):
    def go(*args):
        code = cli.main(["config", "set", *args])
        out = capsys.readouterr()
        return code, out.out + out.err

    return go


@pytest.fixture
def terminal(monkeypatch):
    asked = []

    def sit_down(answer="y"):
        monkeypatch.setattr(cli, "_stdin_is_terminal", lambda: True)
        monkeypatch.setattr("builtins.input", lambda question: asked.append(question) or answer)
        return asked

    return sit_down


@pytest.fixture
def ada(monkeypatch):
    """A registered signer who signs each request that is asked of them."""
    key, clock = Authenticator(), [1_764_500_000.0]
    path = user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"version": 1, "signing": {"signers": [{
        "name": "Ada", "key_id": key.key_id, "public_key": key.public_key, "rp_id": key.rp_id,
        "added": "2026-01-02"}]}}), encoding="utf-8")
    told = []
    monkeypatch.setattr(cli, "_signing_announce", told.append)
    monkeypatch.setattr(cli, "_signing_clock", lambda: clock[0])

    def sleep(seconds):
        clock[0] += seconds
        desk = signing_home()
        for request in desk.open_requests(int(clock[0])):
            if desk.signature(request.id) is None:
                desk.put_signature(request.id, Assertion.from_dict(key.get(request.challenge())),
                                   at=int(clock[0]))

    monkeypatch.setattr(cli, "_signing_sleep", sleep)
    return told


class TestAtATerminal:
    def test_a_tightening_asks_nobody(self, billing, run):
        code, said = run(COVER, "90")
        assert code == 0 and "Tests must cover, in Billing: 85 % -> 90 %" in said
        assert "from the next task on" in said and git(billing, "status", "--porcelain") == ""

    def test_a_dangerous_one_warns_directly_above_the_question(self, billing, run, terminal):
        asked = terminal()
        code, said = run(ROUTE, "No steps at all", "--by", "Ada", "--reason", "A try.")
        assert code == 0 and asked == ["Change it? [y/N] "]
        lines = said.splitlines()
        assert lines[:2] == ["Usual route, in Billing: A new feature -> No steps at all",
                             "!! WARNING: Nothing checks the work before it lands."]
        kept = Manifest.locate(billing).data["enforcement"]["rulings"][f"setting.{ROUTE}"]
        assert (kept["by"], kept["reason"], kept["value"]) == ("Ada", "A try.", "none")

    def test_no_is_no(self, billing, run, terminal):
        terminal("n")
        code, said = run(PUSH, "on", "--by", "Ada", "--reason", "x")
        assert code == 1 and "Nothing was written" in said and text_of(billing) == TEXT % "Billing"

    def test_who_and_why_are_asked_for(self, billing, run, terminal):
        asked = terminal()
        code, said = run(PUSH, "on", "--by", "Ada")
        assert code == 1 and "--reason" in said and asked == []


class TestWithNobodyThere:
    def test_a_looser_one_needs_a_signer(self, billing, run):
        code, said = run(PUSH, "on", "--by", "Ada", "--reason", "x")
        assert code == 1 and "--to" in said and text_of(billing) == TEXT % "Billing"

    def test_signed_and_kept(self, billing, run, ada):
        code, said = run(PUSH, "on", "--to", "Ada")
        assert code == 0, said
        assert "push: true" in text_of(billing) and "rulings" not in text_of(billing)
        assert len(ada) == 1 and (billing / ".claude" / "signed-rulings.jsonl").is_file()

    def test_a_run_of_the_page_tells_nobody(self, billing, run, ada, monkeypatch):
        monkeypatch.setenv("INVARIANT_SETTING_RUN", "r1")
        assert run(PUSH, "on", "--to", "Ada")[0] == 0 and ada == []


class TestTheArguments:
    @pytest.mark.parametrize("args, said", [
        ((PUSH,), "give a value"), ((PUSH, "on", "--unset"), "give a value"),
        ((PUSH, "maybe"), "Give one of these: Off, On"), (("no.such", "1"), "not a setting"),
        (("chain.machine_cap", "3", "--project", "Billing"), "belongs to this Mac"),
        (("chain.machine_cap", "3", "--level", "repo"), "on this Mac alone"),
        ((PUSH, "off", "--level", "elsewhere"), "no level"),
        ((PUSH, "on", "--level", "user", "--all-projects"), "names none"),
        ((PUSH, "on", "--project", "Shop"), "no registered project"),
        (("paths.docs", "x", "--files-moved"), "person at a terminal"),
        ((COVER, "90", "--if-plan", "0"), "not the one that was shown"),
        ((PUSH, "on", "--all-projects"), "no project is registered"),
    ])
    def test_what_does_not_go_together(self, billing, run, args, said):
        code, text = run(*args)
        assert code != 0 and said in text and text_of(billing) == TEXT % "Billing"

    def test_a_dry_run_and_the_plan_it_names(self, billing, run, capsys):
        assert cli.main(["--json", "config", "set", COVER, "90", "--dry-run"]) == 0
        planned = json.loads(capsys.readouterr().out)
        assert planned["written"] is False and planned["becomes"] == "90 %"
        assert text_of(billing) == TEXT % "Billing"
        assert run(COVER, "90", "--if-plan", planned["plan"])[0] == 0

    def test_it_stands_like_this_already(self, billing, run):
        code, said = run(COVER, "85")
        assert code == 1 and "It stands like this already." in said

    def test_a_project_is_not_the_mac_whatever_it_is_called(self, tmp_path, monkeypatch, run):
        root = make(tmp_path / "on-call", "On Call")
        monkeypatch.chdir(root)
        code, said = run(COVER, "90")
        assert code == 0 and "Tests must cover, in On Call: 85 % -> 90 %" in said
        cli.main(["oracle", "projects", "add", str(root)])
        (root / ".claude" / "invariant.yaml").write_text(text_of(root) + "# mine\n")
        code, said = run(COVER, "95", "--project", "On Call")
        assert code == 1 and "Tests must cover, in On Call: 90 %. Its settings file has" in said


class TestSeveralProjects:
    def test_all_of_them_and_the_one_that_cannot(self, billing, run, tmp_path, capsys):
        website = make(tmp_path / "website", "Website")
        for root in (billing, website):
            cli.main(["oracle", "projects", "add", str(root)])
        broken = make(tmp_path / "shop", "Shop")
        cli.main(["oracle", "projects", "add", str(broken)])
        (broken / ".claude" / "invariant.yaml").write_text("version: [")
        (website / ".claude" / "invariant.yaml").write_text((TEXT % "Website") + "# mine\n")
        capsys.readouterr()
        code, said = run(COVER, "90", "--all-projects")
        assert code == 0 and "in Billing: 85 % -> 90 %" in said
        assert "in Website: not changed. Its settings file has changes" in said
        assert "Shop could not be read" in said
        assert run(COVER, "95", "--project", "billing")[0] == 0
        assert "95" in text_of(billing)


class TestTheMacAndItsDefaults:
    def test_what_stands_there_and_nobody_allowed_is_signed_as_it_stands(
            self, billing, run, ada, capsys):
        path = user_config_path()
        path.write_text(path.read_text() + "chain:\n  machine_cap: 3\n")
        assert unallowed() == []
        path.write_text(path.read_text().replace("cap: 3", "cap: 9"))
        stood = path.read_bytes()
        code, said = run("chain.machine_cap", "9", "--to", "Ada")
        assert code == 0 and "Tasks at once on this Mac, on this Mac: 3 -> 9" in said
        assert path.read_bytes() == stood and unallowed() == []
        code, said = run("chain.machine_cap", "9", "--to", "Ada")
        assert code == 1 and "It stands like this already." in said

    def test_both(self, billing, run, terminal):
        terminal()
        code, said = run("chain.machine_cap", "3")
        assert code == 0 and "Tasks at once on this Mac, on this Mac: No limit -> 3" in said
        code, said = run(PUSH, "on", "--level", "user", "--by", "Ada", "--reason", "x")
        assert code == 0 and "every project without a value of its own" in said
        held = yaml.safe_load(user_config_path().read_text())
        assert held["chain"] == {"machine_cap": 3} and held["defaults"]["session"]["push"] is True
        accepted = json.loads((user_config_path().parent / "accepted.json").read_text())
        assert accepted["accepted"][PUSH]["by"] == "Ada"


class TestShow:
    def test_each_line_keeps_the_key_and_says_the_words(self, billing, capsys):
        assert cli.main(["config", "show"]) == 0
        said = capsys.readouterr().out
        assert "  session.push = False   # Send work to the internet by itself: Off\n" in said

    def test_one_setting_whole(self, billing, run, ada, capsys):
        run(PUSH, "on", "--to", "Ada")
        capsys.readouterr()
        assert cli.main(["config", "show", PUSH]) == 0
        said = capsys.readouterr().out.splitlines()
        assert said[0] == "Send work to the internet by itself: On"
        assert said[2] == "Set in this project." and said[3].startswith("Signed by Ada on 30 Nov")
        assert cli.main(["config", "show", "no.such"]) != 0

    def test_json_has_the_words_too(self, billing, capsys):
        cli.main(["--json", "config", "show"])
        rows = {row["key"]: row for row in json.loads(capsys.readouterr().out)["settings"]}
        assert rows["host.window_model"]["value"] == "Opus, the usual one"
        assert rows["enforcement.rules.test.all_pass"]["name"] == "Tests pass"
