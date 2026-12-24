# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-045 increment 17: a loosened locked setting lands with the user's word
or not at all (``config.changes_signed``).

Each change is a real one: a project, a worktree of it, the settings file
edited by hand or by ``config set`` there, judged from the main checkout as a
merge judges it.
"""

from __future__ import annotations

import json
import shlex

import pytest
import yaml
from settings_projects import TEXT, git, make
from test_config_set import (  # noqa: F401 - fixtures, imported to be used
    ada,
    run,
    terminal,
)

from invariant.cli import main as cli
from invariant.cli.setting_facts import setting_facts
from invariant.core.accepted import Unaccepted
from invariant.core.errors import ManifestError
from invariant.core.home import user_config_path
from invariant.core.machines import load_session_machine
from invariant.core.manifest import MANIFEST_RELPATH, Level, Manifest
from invariant.core.rules import RuleContext, evaluate

GATE = "config.changes_signed"
COVER, PUSH = "methodology.gates.coverage_min", "session.push"
LOG = ".claude/signed-rulings.jsonl"


class Change:
    """A task's own copy of a project, and how its landing would be judged."""

    def __init__(self, root, copy) -> None:
        self.root, self.copy = root, copy

    @property
    def file(self):
        return self.copy / MANIFEST_RELPATH

    def edit(self, old: str, new: str) -> None:
        text = self.file.read_text(encoding="utf-8")
        assert old in text
        self.file.write_text(text.replace(old, new), encoding="utf-8")

    def commit(self) -> None:
        git(self.copy, "add", "-A")
        git(self.copy, "commit", "-qm", "work")

    def judged(self, **more):
        more.setdefault("setting_facts", setting_facts)
        session = {"id": "s1", "base": "main", "branch": "task", "worktree": str(self.copy),
                   **more.pop("session", {})}
        (one,) = evaluate([GATE], RuleContext(
            manifest=Manifest.locate(self.root), cwd=self.root, session=session, **more))
        return one.verdict


def start(root, copy) -> Change:
    git(root, "worktree", "add", "-q", "-b", "task", str(copy))
    return Change(root, copy)


@pytest.fixture
def change(tmp_path, monkeypatch) -> Change:
    made = start(make(tmp_path / "billing", "Billing"), tmp_path / "copy")
    monkeypatch.chdir(made.copy)
    return made


def refused(verdict, *said: str):
    assert not verdict.ok, verdict.message
    whole = "\n".join([verdict.message, verdict.detail, *verdict.fixes])
    for words in said:
        assert words in whole, whole
    return verdict


def passes(verdict):
    assert verdict.ok and not verdict.skipped, f"{verdict.message}\n{verdict.fixes}"
    return verdict


class TestWhereItStands:
    @pytest.mark.parametrize("profile", ["loose", "standard", "strict"])
    def test_it_blocks_in_every_profile(self, tmp_path, profile):
        root = make(tmp_path / profile, "Billing",
                    f"version: 1\nenforcement:\n  profile: {profile}\n")
        assert Manifest.locate(root).rule_level(GATE) is Level.BLOCK

    def test_a_merge_asks_it(self):
        assert GATE in load_session_machine().state("merged").entry_gates


class TestWhatNeedsNoWord:
    def test_no_change(self, change):
        passes(change.judged())

    def test_a_tighter_value_a_free_key_and_a_comment(self, change):
        change.edit("coverage_min: 85   # agreed with everybody", "coverage_min: 95   # more")
        change.edit("name: Billing", "name: Invoices")
        passes(change.judged())

    def test_a_loose_value_that_was_there_already(self, tmp_path, monkeypatch):
        text = (TEXT % "Billing").replace("push: false", "push: true").replace("85", "20")
        made = start(make(tmp_path / "b", "Billing", text), tmp_path / "copy")
        passes(made.judged())

    def test_the_first_settings_a_project_has(self, tmp_path):
        root = tmp_path / "new"
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.email", "t@example.invalid")
        git(root, "config", "user.name", "T")
        git(root, "commit", "-qm", "start", "--allow-empty")
        made = start(root, tmp_path / "copy")
        made.file.parent.mkdir()
        made.file.write_text("version: 1\nsession: {push: true}\n", encoding="utf-8")
        session = {"id": "s1", "base": "main", "worktree": str(made.copy)}
        (one,) = evaluate([GATE], RuleContext(
            manifest=Manifest.locate(made.copy), cwd=made.copy, session=session,
            setting_facts=setting_facts))
        passes(one.verdict)

    def test_with_no_task_there_is_no_landing(self, change):
        (one,) = evaluate([GATE], RuleContext(
            manifest=Manifest.locate(change.root), cwd=change.root))
        assert one.verdict.ok and one.verdict.skipped


class TestAHandEdit:
    def test_it_names_the_setting_both_values_and_the_line(self, change):
        change.edit("coverage_min: 85", "coverage_min: 80")
        change.commit()
        verdict = refused(change.judged(), "Tests must cover: 85 % -> 80 %")
        assert f"invariant config set {COVER} 80 --to <signer>" in verdict.fixes

    def test_each_loosened_one_is_named(self, change):
        change.edit("coverage_min: 85", "coverage_min: 80")
        change.edit("push: false", "push: true")
        verdict = refused(change.judged(), "Tests must cover", "Send work to the internet")
        assert "2 " in verdict.message and f"invariant config set {PUSH} on --to <signer>" in (
            verdict.fixes)

    @pytest.fixture
    def strict(self, tmp_path) -> Change:
        text = TEXT % "Billing" + "enforcement: {profile: strict}\n"
        return start(make(tmp_path / "strict", "Billing", text), tmp_path / "copy2")

    def test_a_tight_value_taken_out_is_a_loosening(self, strict):
        strict.edit("enforcement: {profile: strict}\n", "")
        verdict = refused(strict.judged(), "Strict", "Standard")
        assert "invariant config set enforcement.profile --unset --to <signer>" in verdict.fixes

    def test_the_whole_file_taken_away(self, strict):
        strict.file.unlink()
        refused(strict.judged(), "Strict", "Standard")

    def test_a_loose_one_committed_and_then_hidden(self, change):
        change.edit("push: false", "push: true")
        change.commit()
        change.file.unlink()
        refused(change.judged(), "Send work to the internet")

    def test_a_command_is_asked_for_whatever_it_says(self, change):
        change.edit("session:\n", "commands:\n  lint: ruff check 'a b'\nsession:\n")
        verdict = refused(change.judged(), "Style check command")
        (line,) = verdict.fixes
        assert shlex.split(line)[4] == "ruff check 'a b'"

    def test_what_is_committed_counts_and_not_only_the_file(self, change):
        change.edit("push: false", "push: true")
        change.commit()
        change.edit("push: true", "push: false")
        refused(change.judged(), "Send work to the internet")


class TestTheUsersWord:
    def test_a_signed_change_lands(self, change, run, ada):
        code, said = run(COVER, "80", "--to", "Ada")
        assert code == 0, said
        change.commit()
        passes(change.judged())

    def test_a_typed_yes_lands(self, change, run, terminal):
        terminal()
        assert run(COVER, "80", "--by", "Ada", "--reason", "For now.")[0] == 0
        change.commit()
        passes(change.judged())

    @pytest.mark.parametrize("way", [("--to", "Ada"), ("--by", "Ada", "--reason", "For now.")])
    def test_it_allows_its_own_value_and_no_other(self, change, run, ada, terminal, way):
        if way[0] == "--by":
            terminal()
        assert run(COVER, "80", *way)[0] == 0
        change.edit("coverage_min: 80", "coverage_min: 60")
        refused(change.judged(), "85 % -> 60 %")

    @pytest.mark.parametrize("way", [("--to", "Ada"), ("--by", "Ada", "--reason", "For now.")])
    def test_a_word_from_before_does_not_count_again(self, tmp_path, monkeypatch, run, ada,
                                                     terminal, way):
        """Allowed once, taken back, and written once more by hand."""
        root = make(tmp_path / "b", "Billing")
        monkeypatch.chdir(root)
        if way[0] == "--by":
            terminal()
        assert run(COVER, "80", *way)[0] == 0
        path = root / MANIFEST_RELPATH
        path.write_text(path.read_text().replace("coverage_min: 80", "coverage_min: 90"))
        git(root, "add", "-A")
        git(root, "commit", "-qm", "tighter")
        made = start(root, tmp_path / "copy")
        made.edit("coverage_min: 90", "coverage_min: 80")
        refused(made.judged(), "90 % -> 80 %")

    def test_a_record_left_out_of_the_commit(self, change, run, ada):
        assert run(COVER, "80", "--to", "Ada")[0] == 0
        git(change.copy, "add", str(MANIFEST_RELPATH))
        git(change.copy, "commit", "-qm", "the value alone")
        refused(change.judged(), "85 % -> 80 %")

    def test_the_line_it_names_settles_it(self, change, run, ada):
        change.edit("coverage_min: 85", "coverage_min: 80")
        verdict = refused(change.judged())
        assert "take it out" in verdict.detail
        change.edit("coverage_min: 80", "coverage_min: 85")
        args = shlex.split(verdict.fixes[0].replace("<signer>", "Ada"))
        assert args[:3] == ["invariant", "config", "set"]
        code, said = run(*args[3:])
        assert code == 0, said
        passes(change.judged())


class TestFailClosed:
    @pytest.fixture
    def signed(self, change, run, ada):
        assert run(COVER, "80", "--to", "Ada")[0] == 0
        return change

    def test_a_log_that_cannot_be_read(self, signed):
        (signed.copy / LOG).write_bytes(b"\xff\xfe no text\n")
        refused(signed.judged(), "Tests must cover", "cannot be read")

    def test_a_signer_this_mac_does_not_know(self, signed):
        user_config_path().write_text("version: 1\n")
        refused(signed.judged(), "not among the signers")

    def test_an_altered_record(self, signed):
        log = signed.copy / LOG
        record = json.loads(log.read_text())
        record["plan"]["payload"]["values"] = [60]
        log.write_text(json.dumps(record) + "\n")
        signed.edit("coverage_min: 80", "coverage_min: 60")
        refused(signed.judged(), "digest")

    def test_a_record_written_twice(self, signed):
        log = signed.copy / LOG
        log.write_text(log.read_text() * 2)
        refused(signed.judged(), "more than once")

    def test_settings_that_cannot_be_resolved(self, change):
        change.edit("version: 1", "version: 7")
        refused(change.judged(), "cannot be read", "version 7")
        change.file.write_text("a: [", encoding="utf-8")
        refused(change.judged(), "cannot be read")

    def test_a_base_nobody_can_find(self, change):
        refused(change.judged(session={"base": ""}), "base")
        refused(change.judged(session={"base": "gone"}), "gone")

    def test_with_no_facts_every_model_is_a_bigger_one(self, tmp_path):
        text = (TEXT % "Billing") + "host: {window_model: opus}\n"
        made = start(make(tmp_path / "b", "Billing", text), tmp_path / "copy")
        made.edit("window_model: opus", "window_model: sonnet")
        passes(made.judged())
        refused(made.judged(setting_facts=None), "Opus")

    def test_facts_that_cannot_be_had(self, change):
        def facts(manifest):
            raise ManifestError("a route cannot be read")

        change.edit("push: false", "push: true")
        refused(change.judged(setting_facts=facts), "a route cannot be read")


RULES = """\
version: 1
project: {name: Billing}
enforcement:
  rules:
    docs.updated: block
  rulings: {}
"""


class TestAnAllowedLoosening:
    """A lowered check, a freer profile and a shadowed route have their word
    under a key of their own."""

    @pytest.fixture
    def change(self, tmp_path, monkeypatch):
        made = start(make(tmp_path / "b", "Billing", RULES), tmp_path / "copy")
        monkeypatch.chdir(made.copy)
        return made

    def test_a_check_lowered_by_hand(self, change):
        change.edit("docs.updated: block", "docs.updated: 'off'")
        verdict = refused(change.judged(), "Design documents")
        assert "invariant config set enforcement.rules.docs.updated off --to <signer>" in (
            verdict.fixes)

    @pytest.mark.parametrize("key, value", [
        ("enforcement.rules.docs.updated", "off"), ("enforcement.rules.test.all_pass", "warn"),
        ("enforcement.profile", "loose")])
    @pytest.mark.parametrize("way", [("--to", "Ada"), ("--by", "Ada", "--reason", "For now.")])
    def test_allowed_once_is_enough(self, change, run, ada, terminal, key, value, way):
        if way[0] == "--by":
            terminal()
        code, said = run(key, value, *way)
        assert code == 0, said
        change.commit()
        passes(change.judged())

    def test_a_ruling_that_names_a_record_needs_it(self, change, run, ada):
        assert run("enforcement.rules.docs.updated", "off", "--to", "Ada")[0] == 0
        assert "signed:" in change.file.read_text()
        (change.copy / LOG).unlink()
        refused(change.judged(), "Design documents")

    def test_a_ruling_that_was_there_before(self, tmp_path):
        text = RULES.replace("block", "warn").replace("rulings: {}", (
            "rulings:\n    docs.updated: {by: Ada, date: '2026-01-02', reason: For now.}"))
        made = start(make(tmp_path / "old", "Billing", text), tmp_path / "copy2")
        made.edit("docs.updated: warn", "docs.updated: 'off'")
        refused(made.judged(), "Design documents")

    def test_a_route_that_stands_in_for_a_shipped_one(self, change, run, terminal):
        lane = change.copy / "lanes" / "tdd.yaml"
        lane.parent.mkdir()
        from invariant.core.manifest import DATA_DIR

        lane.write_text((DATA_DIR / "machines" / "tdd.yaml").read_text())
        terminal()
        code, said = run("methodology.extra_machines", "lanes/tdd.yaml", "--by", "Ada",
                         "--reason", "Ours.")
        assert code == 0, said
        assert "machine.tdd" in change.file.read_text()
        change.commit()
        passes(change.judged())
        ruled = yaml.safe_load(change.file.read_text())
        ruled["enforcement"]["rulings"].pop("machine.tdd")
        change.file.write_text(yaml.safe_dump(ruled))
        refused(change.judged(), "config set methodology.extra_machines")


class TestAFamilyAtOnce:
    MORE = "commands:\n  # ours\n  lint: ruff check\n  test: pytest -q\n"

    def test_one_line_for_all_of_its_parts(self, change, run, ada):
        change.edit("session:\n", self.MORE + "session:\n")
        verdict = refused(change.judged(), "Style check command", "Test command")
        (line,) = verdict.fixes
        change.edit(self.MORE, "")
        code, said = run(*shlex.split(line.replace("<signer>", "Ada"))[3:])
        assert code == 0, said
        assert len(ada) == 1
        passes(change.judged())
        change.edit("pytest -q", "pytest -x")
        refused(change.judged(), "Test command")

    def test_a_typed_yes_to_all_of_them_with_a_second_language(self, tmp_path, monkeypatch, run,
                                                               terminal):
        text = "version: 1\nproject: {name: Billing, ecosystems: [python]}\n"
        change = start(make(tmp_path / "two", "Billing", text), tmp_path / "copy2")
        monkeypatch.chdir(change.copy)
        change.edit("[python]", "[python, node]")  # one more to check, so nobody is asked
        terminal()
        code, said = run("commands", "{lint: ruff check, node: {build: make app, test: make try}}",
                         "--by", "Ada", "--reason", "Ours.")
        assert code == 0, said
        change.commit()
        passes(change.judged())
        held = yaml.safe_load(change.file.read_text())
        held["commands"]["node"]["build"] = "make all"
        change.file.write_text(yaml.safe_dump(held))
        refused(change.judged(), "make all")

    def test_a_line_that_is_no_record_allows_nothing(self, change, run, ada):
        assert run(COVER, "80", "--to", "Ada")[0] == 0
        log = change.copy / LOG
        log.write_text("not json\n" + log.read_text())
        passes(change.judged())
        log.write_text("not json\n")
        refused(change.judged(), "Tests must cover")


class TestASharedStore:
    """A project whose settings lie in a store has its own level in its block there."""

    KEY = "host.example/team/widgets"

    @pytest.fixture
    def shared(self, tmp_path, monkeypatch, capsys):
        root, store = tmp_path / "widgets", tmp_path / "store"
        for place in (root, store):
            place.mkdir()
            git(place, "init", "-q", "-b", "main")
            git(place, "config", "user.email", "t@example.invalid")
            git(place, "config", "user.name", "T")
        git(root, "remote", "add", "origin", "git@host.example:team/widgets.git")
        git(root, "commit", "-qm", "start", "--allow-empty")
        self.write(store, {"methodology": {"gates": {"coverage_min": 85}}})
        monkeypatch.chdir(root)
        assert cli.main(["store", "link", str(store)]) == 0
        capsys.readouterr()
        git(store, "add", "-A")
        git(store, "commit", "-qm", "start")
        return start(root, tmp_path / "copy"), store

    def write(self, store, block, **top) -> None:
        (store / "invariant.yaml").write_text(yaml.safe_dump(
            {"version": 1, **top, "store": {"repos": {self.KEY: block}}}))

    def test_its_block_is_judged_and_the_level_below_is_not(self, shared):
        made, store = shared
        passes(made.judged())
        self.write(store, {"methodology": {"gates": {"coverage_min": 60}}})
        refused(made.judged(), "85 % -> 60 %")
        # What every project of the store gets is a level below this one.
        self.write(store, {"methodology": {"gates": {"coverage_min": 85}}}, session={"push": True})
        passes(made.judged())

    def test_a_block_that_was_empty(self, shared):
        made, store = shared
        self.write(store, {})
        git(store, "commit", "-qam", "empty")
        self.write(store, {"session": {"push": True}})
        refused(made.judged(), "Send work to the internet")

    def test_a_store_whose_file_is_no_settings(self, shared):
        made, store = shared
        (store / "invariant.yaml").write_text("[]")
        git(store, "commit", "-qam", "broken")
        self.write(store, {})
        refused(made.judged(), "must contain a mapping")


class TestTheMacsOwnFile:
    ONE = Unaccepted("chain.weekly_usage_max", 80, 95,
                     "Week's budget went from 80 % to 95 %, and nobody confirmed it.", None, None)

    def test_a_looser_value_nobody_accepted(self, change):
        verdict = refused(change.judged(mac_settings=lambda: [self.ONE]), self.ONE.says)
        assert verdict.fixes == (
            "invariant config set chain.weekly_usage_max 80  # puts it back",
            ("invariant config set chain.weekly_usage_max 95 --to <signer>  # or keeps it, "
             "with your word"))

    def test_a_default_for_every_project(self, change):
        one = Unaccepted(PUSH, None, True, "It was changed.", None, None)
        verdict = refused(change.judged(mac_settings=lambda: [one]))
        assert verdict.fixes[0].split("  #")[0].endswith(f"config set {PUSH} --unset --level user")

    def test_what_only_its_own_command_writes(self, change):
        one = Unaccepted("signing.signers", [], [{"name": "Ben"}], "It was changed.", None, None)
        verdict = refused(change.judged(mac_settings=lambda: [one]), "guidelines signer add")
        assert "config set" not in verdict.fixes[0]

    def test_a_list_that_cannot_be_read(self, change):
        def broken():
            raise ManifestError("the list of accepted values cannot be read")

        refused(change.judged(mac_settings=broken), "the list of accepted values cannot be read")

    def test_nothing_wrong(self, change):
        passes(change.judged(mac_settings=list))
        assert "were not looked at" in change.judged().detail


class TestACommandThatMovesFiles:
    def test_its_own_task_needs_no_second_word(self, tmp_path):
        """The command that moves a record asks for itself, and the task says so."""
        made = start(make(tmp_path / "b", "Billing"), tmp_path / "copy")
        made.edit("session:\n", "paths: {docs: handbook}\nsession:\n")
        refused(made.judged(), "--files-moved")
        passes(made.judged(session={"migrate": {"to": "repo"}}))
        refused(made.judged(session={"migrate": {"to": "repo", "finished": 1.0}}))
