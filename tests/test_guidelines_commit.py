# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-045 I19B: a ruling written as one commit in the project's main checkout, or not at
all (``guidelines … --commit``).

Every project here is a scratch one with its rules rendered and kept in its history, the
home a temporary one, and the phone ``webauthn_fake``'s passkey, signing from the sleep
seam.
"""

from __future__ import annotations

import json
import subprocess

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401
    OCP,
    RULESET,
    SRP,
    no_terminal,
    terminal,
)
from test_adr_037_signed_rulings import Phone, _config, _signer
from test_domains import git_project
from test_guidelines_domain import RULESET_REL, write
from webauthn_fake import Authenticator

from invariant.cli import main as cli
from invariant.cli import ruling_commit, setting_wiring
from invariant.core.errors import UsageError
from invariant.core.signingstore import signing_home
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex

LOG_REL = "docs/guidelines/signed-rulings.jsonl"
CHECKLIST = "docs/guidelines/checklist.md"
WHY = "the old module is retired next week"


def git(root, *args) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True,
                          text=True).stdout.strip()


@pytest.fixture
def billing(tmp_path, monkeypatch, capsys):
    """A registered project, its rules and their pages kept in its history."""
    root = tmp_path / "billing"
    write(root, RULESET_REL, RULESET)
    write(root, "app/m.py", "x = 1\n")
    write(root, "CLAUDE.md", "# Billing\n")
    manifest = git_project(root, {
        "version": 1, "project": {"name": "billing", "ecosystems": ["python"]},
        "guidelines": {"ruleset": RULESET_REL}})
    monkeypatch.chdir(root)
    assert cli.main(["guidelines", "render", "--insert", "guidelines/index"]) == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "rendered")
    ProjectIndex(oracle_home()).register(manifest, "init")
    monkeypatch.chdir(tmp_path)  # a command from outside of the project
    capsys.readouterr()
    return root


@pytest.fixture
def phone(monkeypatch, no_terminal):
    auth = Authenticator()
    _config([_signer(auth, "Ada")])
    return Phone(auth, monkeypatch)


def rule(capsys, *argv, to="Ada") -> tuple[int, dict]:
    code = cli.main(["--json", "guidelines", *argv, "--project", "billing", "--reason", WHY,
                     *(["--to", to] if to else [])])
    out = capsys.readouterr()
    return code, json.loads(out.out)


def severity(root, rule_id=SRP) -> str:
    rules = yaml.safe_load((root / RULESET_REL).read_text())["rules"]
    return next((r["severity"] for r in rules if r["id"] == rule_id), "gone")


LOOSEN = ("loosen", SRP, "--level", "warn", "--commit")


def nothing_happened(root, head) -> None:
    assert git(root, "rev-parse", "HEAD") == head and git(root, "status", "--porcelain") == ""


@pytest.fixture
def head(billing):
    return git(billing, "rev-parse", "HEAD")


# -- once it is in ------------------------------------------------------------------------


def test_the_record_the_rules_and_every_page_are_one_commit(billing, phone, capsys, head):
    code, done = rule(capsys, *LOOSEN)
    assert code == 0 and done["written"] and done["committed"]
    assert git(billing, "rev-parse", "HEAD~1") == head
    assert git(billing, "status", "--porcelain") == ""
    assert git(billing, "log", "-1", "--format=%s") == (
        f"House rules: loosen {SRP} from blocker to warn")
    changed = git(billing, "diff", "--name-only", "HEAD~1").splitlines()
    assert {LOG_REL, RULESET_REL, CHECKLIST, "CLAUDE.md"} == set(changed)
    (record,) = [json.loads(line) for line in (billing / LOG_REL).read_text().splitlines()]
    kept = yaml.safe_load((billing / RULESET_REL).read_text())["rules"][0]
    assert kept["ruled"]["signed"] == record["id"] == done["signed"]
    assert kept["severity"] == "warn"


def test_the_pages_are_what_a_render_makes_of_them(billing, phone, capsys, monkeypatch):
    rule(capsys, "retire", SRP, "--commit")
    monkeypatch.chdir(billing)
    assert cli.main(["guidelines", "render"]) == 0
    assert git(billing, "status", "--porcelain") == ""
    assert "Single responsibility" not in (billing / CHECKLIST).read_text()


def test_a_second_ruling_stands_beside_the_first(billing, phone, capsys):
    rule(capsys, *LOOSEN)
    code, _done = rule(capsys, "tighten", SRP, "--level", "blocker", "--commit")
    assert code == 0 and severity(billing) == "blocker"
    assert len((billing / LOG_REL).read_text().splitlines()) == 2


def test_the_request_asks_with_the_warning_and_names_no_task(billing, phone, capsys):
    rule(capsys, "retire", SRP, "--commit")
    (asked,) = signing_home()._requests()
    assert asked.plan["shown"][-1] == "WARNING: No work is held to this rule any more."
    assert asked.plan["payload"]["warning"] == "No work is held to this rule any more."
    assert asked.plan["payload"]["session"] is None and asked.choices is None


def test_typed_at_a_terminal_it_has_no_record(billing, capsys, terminal):
    asked = terminal("y")
    code = cli.main(["guidelines", *LOOSEN, "--project", str(billing), "--by", "Ada",
                     "--reason", WHY])
    assert code == 0 and asked == ["Record this ruling? [y/N] "]
    assert "written and committed" in capsys.readouterr().out
    assert git(billing, "status", "--porcelain") == "" and not (billing / LOG_REL).exists()


def test_more_places_are_nobodys_to_rule_on_and_are_committed_too(billing, phone, capsys,
                                                                  tmp_path):
    more = tmp_path / "more.yaml"
    more.write_text(f"rules:\n  - id: {SRP}\n    applies_to: ['cli/*.txt']\n")
    code, done = rule(capsys, "amend", str(more), "--commit")
    assert code == 0 and done["committed"] and done["signed"] is None
    assert signing_home()._requests() == []
    assert git(billing, "status", "--porcelain") == ""


# -- why it cannot be ------------------------------------------------------------------------


def _dirty(root):
    page = root / CHECKLIST
    page.write_text(page.read_text() + "\nmine\n")


def _merging(root):
    (root / ".git" / "MERGE_HEAD").write_text("x")


def _by_hand(root):
    page = root / CHECKLIST
    page.write_text(page.read_text() + "\nmine\n")
    git(root, "commit", "-qam", "by hand")


def _not_a_page_of_ours(root):
    (root / CHECKLIST).write_text("somebody's own\n")
    git(root, "commit", "-qam", "another page")


@pytest.mark.parametrize("meanwhile, blocked", [
    (_dirty, "unsaved"), (_merging, "under-way"), (_by_hand, "pages"),
    (_not_a_page_of_ours, "pages")])
class TestInTheWay:
    def test_before_anybody_is_asked(self, billing, phone, capsys, meanwhile, blocked):
        meanwhile(billing)
        before = git(billing, "rev-parse", "HEAD")
        code, done = rule(capsys, *LOOSEN)
        assert code == 1 and done["blocked"] == blocked and not done["written"]
        assert done["refused"] and signing_home()._requests() == []
        assert git(billing, "rev-parse", "HEAD") == before and severity(billing) == "blocker"

    def test_and_once_more_before_the_signature_is_spent(self, billing, phone, capsys,
                                                         monkeypatch, meanwhile, blocked):
        def sleep(seconds):
            meanwhile(billing)
            phone.sleep(seconds)

        monkeypatch.setattr(cli, "_signing_sleep", sleep)
        code, done = rule(capsys, *LOOSEN)
        assert code == 1 and done["blocked"] == blocked and done["request"]
        assert [one.spent for one in signing_home()._requests()] == [None]
        assert severity(billing) == "blocker" and not (billing / LOG_REL).exists()


def test_something_private_in_the_text(billing, phone, capsys, head):
    code = cli.main(["--json", "guidelines", *LOOSEN, "--project", "billing", "--to", "Ada",
                     "--reason", "ask ada@" + "example.com"])
    done = json.loads(capsys.readouterr().out)
    assert code == 1 and done["blocked"] == "private" and signing_home()._requests() == []
    nothing_happened(billing, head)


def test_a_task_that_holds_the_documents(billing, phone, capsys, monkeypatch, head):
    def held(self, session, paths, proven=True):
        raise UsageError("held by 1a2b")

    monkeypatch.setattr("invariant.domains.session.SessionDomain.docs_write", held)
    code, done = rule(capsys, *LOOSEN)
    assert code == 1 and done["blocked"] == "held"
    nothing_happened(billing, head)


def test_a_tasks_own_checkout(billing, phone, capsys, tmp_path, monkeypatch, head):
    copy = tmp_path / "copy"
    git(billing, "worktree", "add", "-q", str(copy), "-b", "work")
    monkeypatch.chdir(copy)
    code = cli.main(["--json", "guidelines", *LOOSEN, "--to", "Ada", "--reason", WHY])
    done = json.loads(capsys.readouterr().out)
    assert code == 1 and done["blocked"] == "worktree" and "--project" in done["refused"]
    nothing_happened(copy, head)


@pytest.mark.parametrize("change", [
    lambda text: text + "# one more line\n", lambda text: text.replace(SRP, "solid.other")])
def test_rules_that_changed_while_it_waited(billing, phone, capsys, monkeypatch, change):
    def sleep(seconds):
        path = billing / RULESET_REL
        path.write_text(change(path.read_text()))
        git(billing, "commit", "-qam", "meanwhile")
        phone.sleep(seconds)

    monkeypatch.setattr(cli, "_signing_sleep", sleep)
    code, done = rule(capsys, *LOOSEN)
    assert code == 1 and done["refused"] == "Something changed since this was shown."
    assert [one.spent for one in signing_home()._requests()] == [None]


def test_a_commit_git_refuses_puts_every_file_back(billing, phone, capsys, head):
    hook = billing / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho 'not on my watch' >&2\nexit 1\n")
    hook.chmod(0o755)
    code, done = rule(capsys, *LOOSEN)
    assert code == 1 and "not on my watch" in done["refused"] and done["signed"] is None
    assert not (billing / LOG_REL).exists()
    nothing_happened(billing, head)


@pytest.fixture
def unmade(billing, monkeypatch):
    """No page can be made of the rules once one only warns; what the file held each time."""
    real, stood = ruling_commit.plan_render, []

    def of_the_new_ones(rules, *, ruleset=None):
        stood.append((billing / RULESET_REL).read_text())
        if ruleset is not None and ruleset.any_rule(SRP).severity == "warn":
            raise ruling_commit.RenderRefused("the page is too long", "shorten it")
        return real(rules, ruleset=ruleset)

    monkeypatch.setattr(ruling_commit, "plan_render", of_the_new_ones)
    return stood


def test_a_page_that_cannot_be_made_of_the_new_rules_is_known_before_anybody_is_asked(
        billing, phone, capsys, unmade, head):
    code, done = rule(capsys, *LOOSEN)
    assert code == 1 and done["blocked"] == "unmade" and signing_home()._requests() == []
    assert rule(capsys, "loosen", SRP, "--level", "off", "--commit")[0] == 0
    # The rules in the file are the old ones for as long as anything is planned.
    assert unmade and not any("severity: warn" in text for text in unmade)
    assert git(billing, "rev-parse", "HEAD~1") == head


def test_a_page_that_cannot_be_made_any_more_once_it_is_signed(
        billing, phone, capsys, monkeypatch, head):
    def refuses(rules, *, ruleset=None):
        raise ruling_commit.RenderRefused("the page is too long", "shorten it")

    monkeypatch.setattr(ruling_commit, "not_now", lambda *_: None)
    monkeypatch.setattr(ruling_commit, "plan_render", refuses)
    code, done = rule(capsys, *LOOSEN)
    assert code == 1 and "too long" in done["refused"]
    nothing_happened(billing, head)


def inline_passes(root) -> None:
    """A list the line editor cannot add to in place."""
    path = root / RULESET_REL
    path.write_text(path.read_text().replace(
        '    applies_to: ["**/*.py"]\n',
        '    applies_to: ["**/*.py"]\n    exceptions: [{path: x.py, reason: r, '
        'ruled: {by: o, date: "2026-01-01", reason: r}}]\n', 1))


def test_rules_that_cannot_be_changed_in_place_are_not_asked_about(billing, phone, capsys):
    inline_passes(billing)
    git(billing, "commit", "-qam", "written another way")
    code, done = rule(capsys, "except", SRP, "app/m.py", "--commit")
    assert code == 1 and "in place" in done["refused"] and signing_home()._requests() == []


# -- as the app begins it -------------------------------------------------------------------


def test_a_run_of_the_page_is_found_by_its_number_and_told_to_nobody(
        billing, phone, capsys, monkeypatch):
    told = []
    monkeypatch.setattr(cli, "_signing_announce", told.append)
    monkeypatch.setenv(setting_wiring.RUN_ENV, "r1")
    code, _done = rule(capsys, *LOOSEN)
    (asked,) = signing_home()._requests()
    assert code == 0 and told == [] and asked.run == "r1"


def test_a_go_back_answers_for_its_own_run_alone(billing, phone, capsys, monkeypatch):
    monkeypatch.setattr(cli, "_signing_sleep", lambda _s: signing_home().decline(
        signing_home().open_requests(int(phone.now))[-1].id, None, at=int(phone.now)))
    monkeypatch.setenv(setting_wiring.RUN_ENV, "r1")
    code, done = rule(capsys, *LOOSEN)
    assert code == 1 and done["refused"] == "declined"
    monkeypatch.setattr(cli, "_signing_sleep", phone.sleep)
    monkeypatch.setenv(setting_wiring.RUN_ENV, "r2")
    assert rule(capsys, *LOOSEN)[0] == 0
