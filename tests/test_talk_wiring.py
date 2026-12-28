"""ADR-045 I26D: what opening a conversation asks of a project and of the Mac
(``cli/talk_wiring``), over real projects; the stand-in of the page's own tests is held to the
same cases. Then one really opened: by the real command, from the plan to its row, with the
window, the watch for its program and the passkey as recorders."""

from __future__ import annotations

import contextlib
import io
from pathlib import Path
from types import SimpleNamespace

import pytest
from opening_page import NAME, SAID, WINDOW, WORDS, Talks, Works
from settings_page import Clock, Held, a_signer
from test_adding_wiring import has
from test_oracle_scan import make_project
from test_oracle_start_session import (  # noqa: F401 - fixtures
    _launch_files_here,
    macos_with_claude,
    successor,
)
from webauthn_fake import RP_ID

from invariant.cli import main as cli
from invariant.cli import setting_wiring, talk_wiring
from invariant.core.errors import InvariantError
from invariant.core.home import load_user_config, signers_of
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.core.signing import unb64url
from invariant.core.signingstore import signing_home
from invariant.hosts.claude_code_talk import ClaudeCodeTalk
from invariant.oracle import newtalk
from invariant.oracle.contract.opening import Opening
from invariant.oracle.contract.shared import RunSignature, RunTurn
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.reads import Reader
from invariant.oracle.routes import Data, Refused, RouteGroup, Router
from invariant.oracle.signing import SigningPage

#: Not a person's: the domain is one nobody can have.
PRIVATE = "somebody@example.com"
OTHER = Works("sonnet", "low", starts=False, ours=False)


def opened_row(project: str, name: str, session: str | None = None, alive=True) -> dict:
    """A window as the scan has it: a conversation no task has, or the task's it is in."""
    host = {"host_session_id": f"h-{name}", "current": True, "alive": alive, "pid": 4242,
            "launched_name": name, "attention": None}
    return {"kind": "host" if session is None else "session", "project": project,
            "session_id": session, "name": None, "hosts": [host], "signals": []}


class Real:
    """The real filling over two projects, a third that is torn, and a scan made by hand."""

    def __init__(self, tmp_path, patched):
        made = [make_project(tmp_path, name) for name in ("Billing", "Website", "Torn")]
        self.usual, self.other, self.torn = (one.root for one in made)
        self.key, self.other_key, self.torn_key = (str(one.state_root) for one in made)
        has(self.other, host__window_model=OTHER.model, host__window_effort=OTHER.effort,
            host__kind="none", oracle__chain__queue="propose", oracle__chain__backlog="off")
        (self.torn / MANIFEST_RELPATH).write_text("version: [")
        self.rows: list[dict] = []
        patched.setattr(cli, "_oracle_names_in_use", lambda: {
            host["launched_name"] for row in self.rows for host in row["hosts"]})
        self.desk = talk_wiring.MacTalks(
            tmp_path / "oracle", starter=cli._oracle_starter(ProjectIndex(oracle_home())),
            talk=ClaudeCodeTalk(), can_start=cli._can_start, scanned=self.scanned)

    def scanned(self):
        return {"projects": [{"project": {"key": self.key}, "rows": self.rows}]}

    def puts(self, name):
        self.rows.append(opened_row(self.key, name))

    def goes_on(self, name, session, to=None):
        self.rows = [opened_row(self.key, to or name, session)]
        if to is not None:
            (earlier,) = opened_row(self.key, name)["hosts"]
            self.rows[0]["hosts"].append({**earlier, "current": False})

    def changes(self, count):
        for n in range(count):
            (self.usual / f"new-{n}.txt").write_text("x")


class Made:
    def __init__(self, tmp_path, patched):
        self.usual, self.other, self.torn = (tmp_path / name for name in ("billing", "b", "c"))
        self.key, self.other_key, self.torn_key = "/billing", "/website", "/torn"
        self.desk = Talks(tmp_path / "oracle", {
            self.usual: Works(), self.other: OTHER, self.torn: InvariantError("torn")},
            {self.key: self.usual, self.other_key: self.other, self.torn_key: self.torn}, Clock())
        self.desk.secret = (PRIVATE,)
        self.desk.named = {self.key: "Billing", self.other_key: "Website"}

    def puts(self, name):
        self.desk.puts(self.key, name)

    def goes_on(self, name, session, to=None):
        self.desk.goes_on(self.key, name, session, to)

    def changes(self, count):
        self.desk.unsaved = count


@pytest.fixture(params=[Real, Made], ids=["the Mac", "the stand-in"])
def there(request, tmp_path, monkeypatch):
    return request.param(tmp_path, monkeypatch)


class TestTheTwoFillingsOfItsPort:
    """The real one, and the one the page's own tests stand on."""

    def rows(self, found):
        return [(one.value, one.says, one.size, one.locked) for one in found]

    def test_whether_oracle_opens_its_program(self, there):
        assert there.desk.opens(there.usual) and not there.desk.opens(there.other)

    def test_the_models(self, there):
        assert self.rows(there.desk.models(there.usual)) == [
            (None, "Opus", "same", False), ("sonnet", "Sonnet", "smaller", False),
            ("fable", "Fable", "bigger", True)]
        assert self.rows(there.desk.models(there.other)) == [
            (None, "Sonnet", "same", False), ("opus", "Opus", "bigger", True),
            ("fable", "Fable", "bigger", True)]

    @pytest.mark.parametrize(("model", "becomes", "asks"), [
        (None, "Opus, high effort", (False, False)), ("sonnet", "Sonnet, high effort", (False, False)),
        ("fable", "Fable, high effort", (True, True))])
    def test_what_one_would_need(self, there, model, becomes, asks):
        found = there.desk.weigh(there.usual, model)
        assert (found.was, found.becomes) == ("Opus, high effort", becomes)
        assert (found.bigger, found.always) == asks

    def test_whether_anything_on_its_line_starts(self, there):
        assert there.desk.starts(there.usual) and not there.desk.starts(there.other)

    def test_what_is_private(self, there):
        assert there.desk.private(there.usual, f"Write to {PRIVATE} today.") == (PRIVATE,)
        assert there.desk.private(there.usual, WORDS) == ()

    @pytest.mark.parametrize(("words", "takes"), [
        (WORDS, True), ("Look at /reports.", True), ("x --model fable", True), ("1. Look.", True),
        *[(words, False) for words in (
            "/model fable", "/clear", "/anything", "  /model", "-p", "--model fable", "\n- a list",
            "!ls", "#note", "\ufeff/model fable", " \u200b\ufeff /model fable", "\u2060--model fable",
            "\ufeff!ls")],
        ("\ufeffLook at /reports.", True)])
    def test_what_an_agent_takes_as_a_message(self, there, words, takes):
        assert there.desk.takes(words) is takes

    def test_what_would_be_opened(self, there):
        found = there.desk.prepared(there.key, NAME, WORDS, "sonnet")
        assert (found.name, found.label, found.taken) == (WINDOW, NAME, False)
        assert (found.others, found.unsaved) == (0, 0)
        assert WINDOW in found.command and "sonnet" in found.command and found.folder

    def test_a_name_another_one_has(self, there):
        there.puts(WINDOW)
        found = there.desk.prepared(there.key, NAME, None, None)
        assert (found.name, found.taken, found.others) == (f"{WINDOW}-2", True, 1)
        there.puts(f"{WINDOW}-2")
        assert there.desk.prepared(there.key, NAME, None, None).name == f"{WINDOW}-3"

    def test_a_name_that_ends_with_a_number_is_not_taken(self, there):
        found = there.desk.prepared(there.key, f"{NAME} 2", None, None)
        assert (found.name, found.taken) == (f"{WINDOW}-2", False)

    def test_with_nothing_typed_the_time_is_its_label_and_makes_the_same_name_again(self, there):
        found = there.desk.prepared(there.key, None, None, None)
        assert found.name == f"billing-{found.label}"
        assert there.desk.prepared(there.key, found.label, None, None).name == found.name

    def test_what_nobody_saved(self, there):
        there.changes(3)
        assert there.desk.prepared(there.key, NAME, None, None).unsaved == 3

    def test_which_one_has_a_name(self, there):
        assert there.desk.found(there.key, WINDOW) is None
        there.puts(WINDOW)
        assert there.desk.found(there.key, WINDOW) == f"{there.key}|host:h-{WINDOW}"
        assert there.desk.found(there.key, f"{WINDOW}-2") is None
        assert there.desk.found(there.other_key, WINDOW) is None

    def test_one_whose_agent_has_begun_a_task_goes_by_the_tasks_key(self, there):
        there.goes_on(WINDOW, "s7")
        assert there.desk.found(there.key, WINDOW) == f"{there.key}|s7"

    def test_one_a_task_was_in_before_is_not_what_the_tasks_key_leads_to(self, there):
        """The task went on in another conversation and the first is still open, so its name is
        taken; the key would open the other."""
        there.goes_on(WINDOW, "s7", to="billing-another")
        assert there.desk.found(there.key, WINDOW) is None
        assert there.desk.found(there.key, "billing-another") == f"{there.key}|s7"
        found = there.desk.prepared(there.key, NAME, None, None)
        assert (found.name, found.others) == (f"{WINDOW}-2", 2)

    def test_the_private_file(self, there, tmp_path):
        held = there.desk.hold(WORDS)
        assert held.path.parent == tmp_path / "oracle" / "web" / "handed"
        assert held.path.name.startswith("conversation-") and not held.path.exists()
        held.before()
        assert held.path.read_text(encoding="utf-8") == WORDS
        assert held.path.stat().st_mode & 0o077 == 0
        held.after()
        assert not held.path.exists()

    def test_a_project_that_cannot_be_read(self, there):
        for asked in (lambda: there.desk.opens(there.torn), lambda: there.desk.models(there.torn),
                      lambda: there.desk.weigh(there.torn, None), lambda: there.desk.starts(there.torn),
                      lambda: there.desk.private(there.torn, WORDS),
                      lambda: there.desk.prepared(there.torn_key, NAME, None, None)):
            with pytest.raises(InvariantError):
                asked()


class TestTheMacAlone:
    @pytest.fixture
    def mac(self, tmp_path, monkeypatch):
        return Real(tmp_path, monkeypatch)

    def test_a_line_that_starts_what_came_from_the_backlog_alone(self, mac):
        has(mac.other, oracle__chain__backlog="auto")
        assert mac.desk.starts(mac.other)

    def test_one_that_went_on_to_another_task_is_found_there(self, mac):
        """The first task has it among its earlier ones, and its row comes first."""
        mac.goes_on(WINDOW, "s7", to="billing-another")
        mac.rows.append(opened_row(mac.key, WINDOW, session="s8"))
        assert mac.desk.found(mac.key, WINDOW) == f"{mac.key}|s8"

    def test_one_that_was_closed_is_not_there(self, mac):
        mac.rows.append(opened_row(mac.key, WINDOW, alive=False))
        assert mac.desk.found(mac.key, WINDOW) is None

    def test_neither_list_nor_weighing_asks_the_line(self, mac):
        """The port the choices are over would read the queue; a new conversation has none."""
        with pytest.raises(InvariantError):
            talk_wiring._no_line(mac.usual)
        assert mac.desk.models(mac.usual) and mac.desk.weigh(mac.usual, "fable")

    def test_a_name_has_one_maker(self, mac):
        """What is said to be free is what the command itself would call it."""
        for label in ("Q7", "BUG_12", "Rechnungen für März"):
            assert mac.desk.prepared(mac.key, label, None, None).taken is False


# -- over the real command -----------------------------------------------------------------------


class Really(Held):
    """``oracle start-session`` itself, with what it says of an error kept for the test."""

    signed_with = "--sign"
    errors = ""

    def _go(self):
        out = io.StringIO()
        with contextlib.redirect_stderr(out):
            try:
                super()._go()
            finally:
                self.errors = out.getvalue()


class SignedWhileItWaits(Really):
    """The same, where the passkey answers while the command waits in its one place, after
    ``before`` it."""

    def _waits(self, seconds):
        self.before()
        (asked,) = signing_home().open_requests(int(self.clock()))
        self.sign(RunSignature(asked.id, **self.passkey.get(asked.challenge())), RP_ID)


class Mac:
    """A registered project, the page's desk and the real command, in this process. What it
    opens is a plan in the suite's launcher, and the scan has it once it ``shows``."""

    def __init__(self, tmp_path, patched, launcher) -> None:
        self.passkey, self.clock, self.audit, self.commands = a_signer(), Clock(), [], []
        self.manifest = make_project(tmp_path, "Billing")
        self.key, self.launcher, self.shows, self.task = str(self.manifest.state_root), launcher, True, None
        patched.setattr(setting_wiring, "_start", self._start)
        patched.setattr(cli, "_oracle_names_in_use", lambda: {one.name for one in launcher.plans})
        index = ProjectIndex(oracle_home())
        self.last: dict = {}
        self.reader = Reader(self._document, cli._oracle_chain_reader(index).read,
                             ended=lambda key: {}, clock=self.clock)
        signing = SigningPage(signing_home(), lambda: signers_of(load_user_config()), self.clock)
        self.held = Really
        self.lent = newtalk.Lent(**talk_wiring.lent(
            oracle_home(), signing=signing, audit=self.audit.append, clock=self.clock,
            fresh=self.reader.drop, starter=cli._oracle_starter(index), talk=ClaudeCodeTalk(),
            can_start=cli._can_start, scanned=lambda: (self.reader.read(), self.last)[1],
            root_of=lambda key: self.manifest.root if key == self.key else None))
        self.router = Router([RouteGroup(
            "sessions", newtalk.OpeningTalks(self.reader.read, self.lent).endpoints())])

    def _document(self):
        rows = [opened_row(self.key, one.name, session=self.task)
                for one in self.launcher.plans] if self.shows else []
        self.last = {"now": self.clock(), "oracle": {}, "projects": [{
            "project": {"key": self.key, "name": "Billing", "root": str(self.manifest.root)},
            "rows": rows, "unread": None}]}
        return self.last

    def _start(self, argv, env):
        self.commands.append(self.held(argv, env, self.clock))
        return self.commands[-1]

    def ask(self, method, path, request=None, **query):
        endpoint, _ = self.router.find(method, path)
        answer = endpoint.answer(SimpleNamespace(
            device=SimpleNamespace(id="phone", name="Ada’s iPhone"), query=query, request=request, rp_id=RP_ID))
        return answer.value if isinstance(answer, Data) else answer

    def plan(self, name=NAME, words=WORDS, model=None):
        plan = self.ask("POST", "/conversation/new/plan", Opening(self.key, name, words, model))
        assert not isinstance(plan, Refused) and plan.refused is None, plan
        return plan

    def put(self, *wanted, **more):
        plan = self.plan(*wanted, **more)
        self.ask("POST", "/conversation/new/open", RunTurn(plan.turn))
        now = self.opened(plan)
        if now.change.ask is not None:
            self.sign(now)
            now = self.opened(plan)
        return plan, now

    def sign(self, now):
        given = self.passkey.get(unb64url(now.change.ask.challenge))
        return self.ask("POST", "/conversation/new/sign",
                        RunSignature(now.change.ask.request, **given))

    def opened(self, plan):
        return self.ask("GET", "/conversation/new/opened", turn=plan.turn)

    def handed(self) -> list[Path]:
        folder = oracle_home() / "web" / "handed"
        return list(folder.iterdir()) if folder.exists() else []


@pytest.fixture
def mac(tmp_path, monkeypatch, _no_real_terminal_launch, macos_with_claude, successor):  # noqa: F811
    return Mac(tmp_path, monkeypatch, _no_real_terminal_launch)


class TestOverTheRealCommand:
    def test_one_that_asks_for_nothing(self, mac):
        plan, done = mac.put(model="sonnet")
        assert done.change.state == "done", mac.commands[-1].errors
        (made,) = mac.launcher.plans
        assert (made.name, made.argv[-1], made.cwd) == (WINDOW, WORDS, str(mac.manifest.root))
        assert made.argv[made.argv.index("--model") + 1] == "sonnet"
        assert done.change.says == f"“{SAID}” is open on the Mac." and plan.name == SAID
        assert done.conversation == f"{mac.key}|host:h-{WINDOW}"
        assert mac.handed() == []
        assert mac.lent.command == mac.commands[-1].argv[:3]

    def test_every_list_calls_it_what_the_sheet_said(self, mac):
        for name in (NAME, "Q7", "Über die Rechnungen", None):
            plan, done = mac.put(name)
            assert done.change.state == "done", mac.commands[-1].errors
            assert mac.reader.read().left[-1].title == plan.name

    def test_a_bigger_one_opens_with_the_passkey_and_not_before(self, mac):
        plan = mac.plan(model="fable")
        mac.ask("POST", "/conversation/new/open", RunTurn(plan.turn))
        now = mac.opened(plan)
        assert now.change.state == "asks" and mac.launcher.plans == []
        mac.sign(now)
        done = mac.opened(plan)
        assert done.change.state == "done", mac.commands[-1].errors
        assert mac.launcher.plans[0].argv[-1] == WORDS
        assert mac.commands[-1].argv.count("--sign") == 1 and mac.handed() == []

    def test_a_name_taken_while_the_passkey_was_asked(self, mac):
        """The command looks once more before it spends the signature."""
        class Taken(SignedWhileItWaits):
            passkey, sign = mac.passkey, staticmethod(mac.lent.sign)

            def before(self):
                mac.launcher.plans.append(SimpleNamespace(name=WINDOW))

        mac.held = Taken
        _, now = mac.put(model="fable")
        assert (now.change.state, now.change.says) == ("not_done", (
            "Another conversation took that name. Nothing was opened. Look at the new one first."))
        assert len(mac.launcher.plans) == 1

    def test_its_key_once_its_agent_has_begun_a_task(self, mac):
        plan, _ = mac.put()
        mac.task = "s7"
        mac.reader.drop()
        assert mac.opened(plan).conversation == f"{mac.key}|s7"

    def test_until_the_scan_has_it(self, mac):
        mac.shows = False
        plan, now = mac.put()
        assert (now.waits, now.change.says) == (True, f"“{SAID}” opens on the Mac now.")
        mac.clock.now += 61
        assert mac.opened(plan).waits is False

    def test_a_window_that_did_not_come_up(self, mac, successor):  # noqa: F811
        """Its program was never seen alive, and its name is in use: it may be there."""
        successor.pid = None
        _, now = mac.put()
        assert now.change.state == "not_done"
        assert now.change.says.startswith("A conversation of that name is open on the Mac.")

    def test_no_word_of_the_message_is_in_the_audit_or_left_on_the_mac(self, mac):
        mac.put(model="fable")
        assert [one["event"] for one in mac.audit] == ["conversation-begun", "conversation-over"]
        assert "slow report." not in repr(mac.audit) and "Monday" not in repr(mac.audit)
        assert mac.handed() == []


def test_what_is_lent_is_what_the_feature_takes(tmp_path):
    signing = SimpleNamespace(desk=None, looked_at=lambda run: False)
    lent = newtalk.Lent(**talk_wiring.lent(
        tmp_path, signing=signing, audit=print, clock=Clock(), fresh=lambda: None, starter=None,
        talk=None, can_start=None, scanned=dict, root_of=lambda key: None))
    assert lent.command[1:] == ("-m", "invariant") and list(lent.signers()) == []
    assert lent.most == 4000


def test_what_a_start_before_left_is_gone(tmp_path):
    left = tmp_path / "web" / "handed" / "conversation-0123.txt"
    left.parent.mkdir(parents=True)
    left.write_text(WORDS, encoding="utf-8")
    talk_wiring.MacTalks(tmp_path, starter=None, talk=None, can_start=None, scanned=dict)
    assert not left.exists()
