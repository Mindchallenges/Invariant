"""ADR-045 I26D: what the app begins ``oracle start-session`` with: the first message in a
file, the name that was shown, and the passkey. Over a real project; the window, the watch for
its program and the passkey are recorders, so nothing opens."""

from __future__ import annotations

import json
import os
import shlex

import pytest
import yaml
from test_idea_087_signed_model_entries import NOW, Phone, _config, _signer
from test_oracle_start_session import (  # noqa: F401 - fixtures
    _launch_files_here,
    _scan_without_a_probe,
    macos_with_claude,
    project,
    successor,
)
from webauthn_fake import Authenticator

from invariant.cli import main as cli
from invariant.cli import signed_start
from invariant.cli.setting_wiring import RUN_ENV, standing_of
from invariant.core import home
from invariant.core.errors import InvariantError, StateError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.settings_signed import signed_for
from invariant.core.signing import SignedRecord, verify_record
from invariant.core.signingstore import LOG_NAME, RulingLog, signing_home
from invariant.hosts import claude_code_launch as launch
from invariant.oracle import startsession, webactions

#: Three lines, with what the quoting of a shell must survive.
WORDS = "Look at the slow report: it's \"late\" & $HOME `tick`.\n\n  Then say why."
#: Not a person's: the domain is one nobody can have.
PRIVATE = "Write to somebody@example.com today."
NAME = "demo-slow-report"
RUN = "0a1b2c3d"


class Mac:
    """One project, what was opened there, and with which environment."""

    def __init__(self, root, launched, watch, capsys, tmp_path, monkeypatch) -> None:
        self.root, self.launched, self.watch, self.capsys = root, launched, watch, capsys
        self.file, self.monkeypatch = tmp_path / "words.txt", monkeypatch
        self.err, self.environments = "", []
        launch = launched.launch

        def seen(plan):
            self.environments.append(dict(os.environ))
            launch(plan)

        monkeypatch.setattr(launched, "launch", seen)

    @property
    def opened(self) -> list:
        return self.launched.plans

    def says(self, words: str | bytes = WORDS) -> str:
        self.file.write_bytes(words if isinstance(words, bytes) else words.encode())
        return str(self.file)

    def run(self, *argv: str, as_json: bool = True) -> tuple[int, dict]:
        self.capsys.readouterr()
        code = cli.main(["oracle", "start-session", "demo", "--name", "Slow report", *argv,
                         *(["--json"] if as_json else [])])
        said, self.err = self.capsys.readouterr()
        return code, json.loads(said) if as_json and said.strip() else {"text": said}

    def taken(self, *names: str) -> None:
        self.monkeypatch.setattr(cli, "_oracle_names_in_use", lambda: set(names))

    @property
    def log(self) -> list[dict]:
        kept = RulingLog(home.invariant_home() / LOG_NAME).records().by_id
        return [raw for lines in kept.values() for raw in lines]


@pytest.fixture
def mac(project, _no_real_terminal_launch, macos_with_claude, successor, capsys,  # noqa: F811
        tmp_path, monkeypatch):
    monkeypatch.delenv(RUN_ENV, raising=False)
    return Mac(project, _no_real_terminal_launch, successor, capsys, tmp_path, monkeypatch)


class Hand(Phone):
    """The user's passkey, and what happens on the Mac before it answers."""

    before = staticmethod(lambda: None)

    def sleep(self, seconds: float) -> None:
        self.before()
        super().sleep(seconds)


@pytest.fixture
def hand(monkeypatch):
    key = Authenticator()
    _config([_signer(key)])
    return Hand(key, monkeypatch)


def requests() -> list:
    return signing_home().open_requests(int(NOW))


def kept_requests() -> list:
    desk = signing_home()
    return [desk.request(path.stem) for path in sorted((desk.root / "requests").glob("*.json"))]


# -- the file ----------------------------------------------------------------------------------


class TestTheFileOfTheFirstMessage:
    def test_it_is_the_first_prompt_as_it_was_typed(self, mac):
        code, said = mac.run("--prompt-file", mac.says())
        assert code == 0 and said["prompt"] == WORDS and said["name"] == NAME
        assert [plan.argv[-1] for plan in mac.opened] == [WORDS]

    @pytest.mark.parametrize(("words", "code", "why"), [
        ("", 2, "cannot be empty"), (" \n ", 2, "cannot be empty"),
        ("x" * 4001, 2, "4001 characters against a bound of 4000"),
        (b"\xff\xfe", 2, "it is no text"), ("a\0b", 2, "a character that is none"),
        (PRIVATE, 1, "nothing was launched"), ("--model fable", 1, "read it as a flag")])
    def test_what_cannot_be_one_opens_nothing(self, mac, words, code, why):
        assert mac.run("--prompt-file", mac.says(words)) == (code, {"text": ""})
        assert why in mac.err and mac.opened == []
        assert "somebody@example.com" not in mac.err

    def test_the_longest_one(self, mac):
        assert mac.run("--prompt-file", mac.says("x" * startsession.MAX_PROMPT))[0] == 0

    def test_no_such_file(self, mac):
        assert mac.run("--prompt-file", str(mac.file))[0] == 2
        assert "No such file" in mac.err and mac.opened == []

    def test_both_flags(self, mac):
        assert mac.run("--prompt-file", mac.says(), "--prompt", "Go.")[0] == 2
        assert "not both" in mac.err and mac.opened == []

    def test_a_project_nobody_knows(self, mac):
        assert cli.main(["oracle", "start-session", "nope", "--prompt-file", mac.says()]) == 2
        assert mac.opened == []

    def test_an_error_names_the_file_and_never_the_words(self, mac):
        """The line to run by hand holds a prompt that was typed with the command."""
        mac.watch.pid = None
        assert mac.run("--prompt-file", mac.says())[0] == 1
        assert "Run it by hand" in mac.err and f'"$(cat {mac.file})"' in mac.err
        assert "slow report:" not in mac.err and "say why" not in mac.err
        assert mac.run("--prompt", "Say why.")[0] == 1 and "Say why." in mac.err

    @pytest.mark.parametrize("words", ["a", "it", "by", "hand:", "demo-slow-report", "high"])
    def test_a_short_message_breaks_no_word_of_an_error(self, mac, words):
        """It stands in for the message alone, at the end of the line to run by hand."""
        mac.watch.pid = None
        assert mac.run("--prompt", "\N{SNOWMAN}")[0] == 1
        whole = mac.err
        assert mac.run("--prompt-file", mac.says(words))[0] == 1
        assert mac.err == whole.replace(shlex.quote("\N{SNOWMAN}"), f'"$(cat {mac.file})"')

    def test_nor_of_one_without_that_line(self, mac, monkeypatch):
        monkeypatch.setattr(launch, "resolve_claude", lambda: None)
        assert mac.run("--prompt-file", mac.says("found"))[0] == 1
        assert mac.err.rstrip().endswith("was not found") and "$(cat" not in mac.err

    def test_no_error_with_that_line_holds_a_word(self, mac, monkeypatch):
        """Each that has it: another system, a launcher that fails, and a start elsewhere."""
        def fails(plan):
            raise InvariantError(f"no window:\n  Run it by hand:\n    {plan.by_hand}")

        def elsewhere(*_, **__):
            raise launch.SuccessorNotPlaced(4242, "/elsewhere", "/here")

        for where, name, broken in ((launch, "host_platform", lambda: "linux"),
                                    (mac.launched, "launch", fails),
                                    (mac.watch, "wait_for", elsewhere),
                                    (launch, "MAX_CANON", 10)):
            with monkeypatch.context() as patched:
                patched.setattr(where, name, broken)
                assert mac.run("--prompt-file", mac.says())[0] == 1
            assert mac.err.rstrip().endswith(f'"$(cat {mac.file})"'), name
            assert not any(piece in mac.err for piece in ("slow report:", "$HOME", "say why")), name

    def test_todays_page_is_held_to_the_same_length(self):
        assert webactions.MAX_PROMPT is startsession.MAX_PROMPT


# -- the name ----------------------------------------------------------------------------------


class TestTheNameThatWasShown:
    def test_it_opens_under_that_name(self, mac):
        assert mac.run("--if-named", NAME)[0] == 0
        assert [plan.name for plan in mac.opened] == [NAME]

    def test_and_under_no_other(self, mac):
        mac.taken(NAME)
        assert mac.run("--if-named", NAME)[0] == 1
        assert f"named {NAME}-2, not {NAME}" in mac.err and mac.opened == []
        assert mac.run()[1]["name"] == f"{NAME}-2"

    def test_one_that_is_taken_asks_for_no_signature(self, mac, hand):
        mac.taken(NAME)
        assert mac.run("--if-named", NAME, "--sign")[0] == 1
        assert kept_requests() == [] and mac.opened == []


# -- the signature -----------------------------------------------------------------------------


class TestTheSignature:
    def signs(self, mac, *more):
        return mac.run("--prompt-file", mac.says(), "--if-named", NAME, "--model", "fable",
                       "--sign", *more)

    def test_signed_it_opens_and_is_in_the_macs_log_once(self, mac, hand):
        code, said = self.signs(mac, "--by", "owner")
        assert (code, said["written"], len(mac.opened)) == (0, True, 1)
        (kept,) = mac.log
        record = SignedRecord.from_dict(kept)
        verify_record(record, home.signers_of(home.load_user_config()))
        assert record.id == said["signed"] and record.plan["command"] == "oracle start-session"
        assert record.plan["payload"] == {
            "name": NAME, "model": "fable", "effort": "high", "words": WORDS}
        assert record.plan["project"] and record.plan["files"] == []

    def test_all_that_is_signed_is_shown(self, mac, hand):
        self.signs(mac)
        shown = mac.log[0]["plan"]["shown"]
        assert shown == [
            f"open a new conversation: {NAME}", "  model: fable", "  effort: high",
            "  its first message:", *(f"    {line}" for line in WORDS.split("\n"))]

    def test_without_a_first_message_none_is_named(self, mac, hand):
        assert mac.run("--sign")[0] == 0
        plan = mac.log[0]["plan"]
        assert plan["payload"] == {"name": NAME, "model": "opus", "effort": "high"}
        assert len(plan["shown"]) == 3

    def test_the_file_may_go_while_it_waits(self, mac, hand):
        hand.before = lambda: mac.file.unlink(missing_ok=True)
        assert self.signs(mac)[0] == 0
        assert not mac.file.exists() and mac.opened[0].argv[-1] == WORDS

    def test_a_name_taken_meanwhile_leaves_it_unspent(self, mac, hand):
        hand.before = lambda: mac.taken(NAME)
        code, said = self.signs(mac)
        assert (code, said["written"], said["signed"]) == (1, False, None)
        assert f"took the name {NAME}" in said["refused"] and mac.opened == []
        (asked,) = kept_requests()
        assert asked.id == said["request"] and asked.spent is None and mac.log == []
        # The same conversation again, once its name is free: what was signed is for it.
        mac.taken()
        hand.before, hand.sign = lambda: None, False
        assert self.signs(mac)[0] == 0 and len(kept_requests()) == 1

    def test_one_kept_is_good_for_no_other(self, mac, hand):
        hand.before = lambda: mac.taken(NAME)
        self.signs(mac)
        mac.taken()
        hand.before, hand.sign = lambda: None, False
        for other in (("--effort", "low"), ("--model", "opus"), ("--name", "Another")):
            assert mac.run("--prompt-file", mac.says(), "--model", "fable", "--sign",
                           *other)[1]["refused"] == "not signed yet"
        assert mac.run("--prompt-file", mac.says("Else."), "--model", "fable", "--sign")[0] == 1
        assert mac.opened == []

    def test_declined(self, mac, hand):
        def no():
            for one in requests():
                signing_home().decline(one.id, None, at=int(NOW))

        hand.before = no
        code, said = self.signs(mac)
        assert (code, said["refused"], said["written"]) == (1, "declined", False)
        assert mac.opened == [] and mac.log == []

    def test_going_back_answers_for_one_run_of_the_page(self, mac, hand, monkeypatch):
        """The same conversation asked for again is asked about again."""
        hand.before = lambda: [signing_home().decline(one.id, None, at=int(NOW))
                               for one in requests()]
        monkeypatch.setenv(RUN_ENV, RUN)
        assert self.signs(mac)[1]["refused"] == "declined"
        hand.before = lambda: None
        monkeypatch.setenv(RUN_ENV, "another")
        assert self.signs(mac)[0] == 0
        assert {one.run for one in kept_requests()} == {RUN, "another"}

    def test_not_in_time(self, mac, hand):
        hand.sign = False
        code, said = self.signs(mac)
        assert (code, said["refused"]) == (1, "not signed yet") and said["request"]
        assert mac.opened == [] and mac.log == []

    def test_nobody_who_can_sign(self, mac):
        _config([])
        code, said = self.signs(mac)
        assert code == 1 and "no signer is registered" in said["refused"] and mac.opened == []

    def test_a_signer_nobody_knows(self, mac, hand):
        code, said = self.signs(mac, "--by", "Ada")
        assert code == 1 and "--by 'Ada' names no registered signer" in said["refused"]
        assert mac.opened == []

    def test_a_passkey_that_was_revoked_since(self, mac, hand):
        """It signed, the name was taken, and then it was revoked."""
        hand.before = lambda: mac.taken(NAME)
        self.signs(mac)
        mac.taken()
        _config([_signer(Authenticator())])
        code, said = self.signs(mac)
        assert code == 1 and "not one of owner's keys" in said["refused"] and mac.opened == []

    def test_a_log_that_cannot_be_written_opens_nothing(self, mac, hand, monkeypatch):
        def full(_self, _record):
            raise StateError("cannot append")

        monkeypatch.setattr(signed_start.RulingLog, "append", full)
        assert self.signs(mac)[0] == StateError.exit_code
        assert mac.opened == [] and "say why" not in mac.err.split("waiting for")[-1]

    def test_no_refusal_holds_the_message(self, mac, hand):
        hand.sign = False
        assert WORDS not in json.dumps(self.signs(mac)[1], ensure_ascii=False)

    def test_who_signs_goes_with_the_signature_alone(self, mac, hand):
        assert mac.run("--by", "owner")[0] == 2
        assert "goes with --sign" in mac.err and mac.opened == []

    def test_a_dry_run_asks_nothing(self, mac, hand):
        code, said = self.signs(mac, "--dry-run")
        assert code == 0 and said["dry_run"] and kept_requests() == [] and mac.opened == []
        assert "written" not in said and "signed" not in said

    def test_the_settings_read_as_before(self, mac, hand):
        """The Mac's log is what allows a value of a setting too."""
        def reads():
            standing = standing_of(Manifest.locate(mac.root))
            return [signed_for(standing.mac_records, standing.signers, standing.identity, key,
                               value)
                    for key, value in (("host.window_model", "fable"), ("model", "fable"),
                                       ("host.window_effort", "high"), ("name", NAME))]

        before = reads()
        assert self.signs(mac)[0] == 0 and len(mac.log) == 1
        assert reads() == before == [(None, None)] * 4


# -- the run of the page, and the Mac as it was --------------------------------------------------


class TestTheRunOfThePage:
    def test_its_number_is_on_the_request_and_not_in_the_conversation(
            self, mac, hand, monkeypatch):
        monkeypatch.setenv(RUN_ENV, RUN)
        assert mac.run("--sign")[0] == 0
        assert [one.run for one in kept_requests()] == [RUN]
        assert len(mac.environments) == 1 and RUN_ENV not in mac.environments[0]

    def test_nor_where_nothing_is_signed(self, mac, monkeypatch):
        monkeypatch.setenv(RUN_ENV, RUN)
        assert mac.run()[0] == 0
        assert RUN_ENV not in mac.environments[0]


class TestAtTheMacNothingChanges:
    def test_a_bigger_model_opens_unasked(self, mac, hand):
        code, said = mac.run("--model", "fable")
        assert code == 0 and said["model"] == "fable" and kept_requests() == []
        assert said["written"] is True and said["signed"] is None

    def test_the_answer_has_every_key_it_had(self, mac):
        said = mac.run()[1]
        assert {"project", "name", "label", "model", "effort", "cwd", "argv", "prompt",
                "by_hand", "facts", "dry_run", "successor"} | {"written", "signed"} == set(said)

    def test_a_window_that_never_came_is_not_written(self, mac):
        mac.watch.pid = None
        assert mac.run() == (1, {"text": ""})

    def test_as_text(self, mac):
        code, said = mac.run(as_json=False)
        assert code == 0 and f"start {NAME} in demo" in said["text"]


def test_whether_the_command_starts_what_a_projects_agents_work_in(project):  # noqa: F811
    assert cli._can_start(project)
    path = project / MANIFEST_RELPATH
    body = yaml.safe_load(path.read_text())
    path.write_text(yaml.safe_dump({**body, "host": {"kind": "generic"}}))
    assert not cli._can_start(project)
