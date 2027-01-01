"""ADR-045, put together: ``oracle web`` serves the app at the front and the old
page beside it, ``invariant ask`` files a question the page and the watcher see,
and each part that is not there takes nothing else with it.

Through the CLI as a person runs it, over projects made here; the server binds
nothing (``RecordingWeb``) and no thread builds documents (``oracle_builds``).
"""

from __future__ import annotations

import ast
import contextlib
import json
import os
import re
import subprocess
import time
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import pytest
import yaml
from test_oracle_scan import FakeProbe, make_project, put_attention, put_session
from test_oracle_web import ENGINE, TS4, _get, _paired
from test_oracle_webpage import _HELPERS, _PRELUDE, _script, _state
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli import alerts_wiring
from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import questions as q
from invariant.core.errors import InvariantError
from invariant.core.questionstore import question_store
from invariant.core.store import JsonStore
from invariant.hosts.claude_code_talk import prompt_digest
from invariant.oracle import appfiles
from invariant.oracle.ahead import ReadAhead
from invariant.oracle.attention import AttentionStore
from invariant.oracle.contract import FEATURES
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.documents import feature as documents
from invariant.oracle.home import oracle_home
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.scan import ScanCache
from invariant.oracle.slots import Contribution
from invariant.oracle.web import Request
from invariant.oracle.webactions import AUDIT_FILE

ASKED = {
    "question": "How large should the finished tasks be?",
    "about": "The page draws a project as a line of tasks.",
    "why_now": "The line is built next. The rest goes on without it.",
    "choices": [{"title": "Smaller", "leads_to": "More of them fit on a phone."},
                {"title": "As large as the others", "leads_to": "Easier to tap."}],
    "recommends": {"choice": 1, "why": "You look for what comes next."}}


@pytest.fixture
def billing(tmp_path, monkeypatch):
    """A registered project with a session at work, and the shell that works in it."""
    monkeypatch.setattr(cli_main, "_oracle_cache", _cache)
    manifest = make_project(tmp_path, "Billing")
    put_session(manifest, id="s-1", name="round-the-sums", state="working",
                worktree=str(manifest.root), host_session_id="window-1", hosts=["window-1"])
    put_attention(manifest, "window-1", pid=os.getpid(), turn="ended")
    monkeypatch.chdir(manifest.root)
    monkeypatch.setenv("INVARIANT_SESSION_ID", "s-1")
    return manifest


def _cache():
    from invariant.cli.question_desk import dialogs_shown, waiting_counts
    return ScanCache(probe=FakeProbe(), asked=waiting_counts, dialogs=dialogs_shown)


class Page:
    """The web agent as it was last started, and one paired phone."""

    def __init__(self, oracle_web, *argv) -> None:
        oracle_web.addresses = [TS4]
        assert main(["oracle", "web", *argv]) == 0
        self.app = oracle_web.servers[-1].app
        self.token = _paired(DeviceStore(oracle_home()))

    def get(self, path):
        return _get(self.app, path, token=self.token)

    def read(self, path):
        answer = self.get(f"/api/v1{path}")
        assert answer.status == 200, answer.body
        return json.loads(answer.body)["data"]

    def post(self, path, body):
        return self.app.handle(Request("POST", f"/api/v1{path}", {
            "host": f"{TS4}:7341", "origin": f"http://{TS4}:7341",
            "content-type": "application/json", "cookie": f"{COOKIE_NAME}={self.token}"},
            json.dumps(body).encode()))


@pytest.fixture
def page(billing, oracle_web):
    return Page(oracle_web)


def ask(tmp_path, *raws) -> str:
    path = tmp_path / "ask.yaml"
    path.write_text(yaml.safe_dump({"questions": list(raws or (ASKED,))}))
    assert main(["ask", "file", str(path)]) == 0
    return question_store().shelf().questions[-1].id


# -- what is served --------------------------------------------------------------------------


def test_every_declared_feature_answers(page):
    """Each route of the contract is claimed by a group that is handed over."""
    router = page.app.front._routes
    for feature in FEATURES:
        found = [router.find(r.method, r.path.replace("<", "").replace(">", ""))
                 for r in feature.routes]
        assert all(found), feature.id


def test_the_first_screens_answer_over_a_real_project(page, billing):
    lines = page.read("/lines")
    assert [line["name"] for line in lines["lines"]] == ["Billing"]
    key = str(billing.state_root)
    assert page.read(f"/line?project={key}")["line"]["project"] == key
    assert [book["name"] for book in page.read("/documents")["books"]] == ["Billing"]
    assert page.read("/conversation?of=" + f"{key}|s-1".replace("|", "%7C"))["title"]


def test_a_waiting_tasks_model_and_the_alerts_answer_over_a_real_project(page, billing):
    """What the settings' feature asks of the host beside the settings is lent to it (I18B)."""
    assert main(["queue", "add", "round-the-sums", "--brief", "Round the sums.",
                 "--priority", "low"]) == 0
    key = f"{billing.state_root}|stop:Q1".replace("|", "%7C")
    task = page.read(f"/settings/task?stop={key}")
    assert (task["name"], task["fixed"]) == ("Billing", None)
    assert task["models"][0]["now"] and task["efforts"][0]["now"]
    alerts = page.read("/alerts")
    assert (alerts["on"], alerts["can"], alerts["key"]) == (False, False, None)
    sheet = page.read(f"/stop?key={key}")
    assert [a["opens"] for a in sheet["actions"] if a["id"] == "model"] == [
        {"kind": "screen", "to": "model", "query": {"stop": f"{billing.state_root}|stop:Q1"}}]


def test_each_feature_names_the_screens_its_half_in_the_app_has(
        billing, oracle_web, monkeypatch):
    """So an action that opens one is drawn where the feature is, and only there."""
    made, make = [], cli_main._oracle_features
    monkeypatch.setattr(cli_main, "_oracle_features",
                        lambda parts: made.append(make(parts)) or made[-1])
    Page(oracle_web)
    app = Path(__file__).parents[1] / "oracle-app/src/plugins"
    drawn = {f"oracle-{index.parent.name}": re.findall(r'\bpath: "([^"]*)"', index.read_text("utf-8"))
             for index in app.glob("*/index.ts")}
    assert all(drawn.values())
    assert {f.id: list(f.screens) for f in made[-1] if f.screens} == drawn


def test_the_features_stand_in_the_order_of_a_tasks_one_card():
    assert list(cli_main._ORACLE_FEATURES)[:5] == [
        "oracle-questions", "oracle-queues", "oracle-sessions", "host", "oracle-reviews"]


def test_no_feature_leads_to_todays_page_any_more():
    """The contract keeps the choice until the swap (I27), and nobody sends it (I26B)."""
    oracle = Path(cli_main.__file__).parents[1] / "oracle"
    sends = [path.name for path in sorted(oracle.rglob("*.py")) for node in ast.walk(
        ast.parse(path.read_text(encoding="utf-8")))
             if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Opens"
             and node.args and getattr(node.args[0], "value", None) == "today"]
    assert sends == [] and not (oracle / "todaycards.py").exists()


def test_the_counts_under_the_lines_each_open_a_screen(page, billing):
    """The week's figure is not there: nothing was ever read of it here."""
    put_session(billing, id="s-9", name="print-the-letters", state="torn_down",
                history=[{"from": "reviewed", "to": "merged"}], heartbeat=time.time())
    counts = {one["id"]: one["opens"] for one in page.read("/lines")["counts"]}
    # And the one device here never had alerts, which today's page says in a quiet row too.
    assert counts == {"space": {"kind": "screen", "to": "settings",
                                "query": {"key": "storage.warn_below"}},
                      "landings": {"kind": "screen", "to": "inspections", "query": {}},
                      "alerts": {"kind": "screen", "to": "settings", "query": {}}}


@pytest.mark.parametrize("gone", [*cli_main._ORACLE_FEATURES, "all of them"])
def test_without_a_feature_the_rest_is_served(billing, oracle_web, monkeypatch, gone, capsys):
    """Taken out as the removal test takes it out, and broken as a mistake breaks it."""
    def broken(parts):
        raise ImportError("no such part")

    for name, feature in list(cli_main._ORACLE_FEATURES.items()):
        if gone in (name, "all of them"):
            monkeypatch.setitem(cli_main._ORACLE_FEATURES, name, replace(feature, made=broken))
    page = Page(oracle_web)
    assert "is not served: ImportError" in capsys.readouterr().err
    assert page.read("/meta")["engine"]
    assert page.get("/").status == page.get("/old").status == page.get("/api/state").status == 200
    front = page.get("/api/v1/lines")
    assert front.status == (404 if gone in ("oracle-queues", "all of them") else 200)


@pytest.mark.parametrize("how", [(), ("--wait",)])
def test_a_library_that_cannot_be_made_is_said_and_costs_nothing_else(
        billing, oracle_web, monkeypatch, capsys, how):
    """What it builds in the background is its own too, so nothing of it is
    begun before it, and doctor says what is broken."""
    def broken(index, reader):
        raise ImportError("no such part")

    monkeypatch.setattr(cli_main, "_oracle_builds", broken)
    page = Page(oracle_web, *how)
    said = capsys.readouterr().err
    assert "invariant: oracle-documents is not served: ImportError: no such part" in said
    assert page.get("/").status == 200 and page.read("/lines")["lines"]
    assert page.get("/api/v1/documents").status == 404

    documents_row = replace(cli_main._ORACLE_FEATURES["oracle-documents"],
                            checks=lambda: broken(None, None))
    monkeypatch.setitem(cli_main._ORACLE_FEATURES, "oracle-documents", documents_row)
    rows = {label: (ok, said) for label, ok, said in cli_main._oracle_app_checks()}
    assert rows["oracle-documents"] == (False, "cannot be looked at: ImportError: no such part")
    assert rows["oracle speech"][0]


def test_without_its_line_doctor_says_nothing_of_the_library(monkeypatch):
    # A list of its own: ``delitem`` puts the line back at the end, and the order is that of
    # the cards, for every later test of this process too (BUG_231).
    monkeypatch.setattr(cli_main, "_ORACLE_FEATURES", {
        name: line for name, line in cli_main._ORACLE_FEATURES.items()
        if name != "oracle-documents"})
    assert [label for label, _ok, _said in cli_main._oracle_app_checks()] == ["oracle speech"]


def test_work_that_cannot_begin_or_end_is_said_and_the_rest_goes_on(capsys):
    told = []

    class Work:
        def __init__(self, name, fails=()):
            self.name, self.fails = name, fails

        def _do(self, what):
            told.append((self.name, what))
            if what in self.fails:
                raise OSError("no")

        def start(self):
            self._do("start")

        def close(self):
            self._do("close")

    features = [Contribution("a", background=Work("a", ["start"])), Contribution("still"),
                Contribution("b", background=Work("b", ["close"])),
                Contribution("c", background=Work("c"))]
    with pytest.raises(KeyboardInterrupt), cli_main._working(features):
        told.append("served")
        raise KeyboardInterrupt
    assert told == [("a", "start"), ("b", "start"), ("c", "start"), "served",
                    ("c", "close"), ("b", "close")]
    said = capsys.readouterr().err
    assert "invariant: a does nothing in the background: OSError: no" in said
    assert "invariant: b did not end what it does in the background: OSError: no" in said


def test_a_feature_begins_only_while_the_page_is_served(billing, oracle_web, oracle_builds):
    """A page that finds no place to listen has begun nothing."""
    def refused(*_args, **_kwargs):
        raise OSError("in use")

    oracle_web.factory = refused
    with contextlib.suppress(OSError):
        Page(oracle_web)
    assert [builds.told for builds in oracle_builds] == [[]]


def test_the_machine_is_read_ahead_while_it_serves_and_no_longer(billing, oracle_web, monkeypatch):
    """A page that is over leaves no thread behind (DEC_ADR_050_D1)."""
    told, real = [], ReadAhead.running

    @contextlib.contextmanager
    def running(ahead):
        with real(ahead):
            told.append(ahead._thread.is_alive())
            yield
        told.append(ahead._thread)

    monkeypatch.setattr(ReadAhead, "running", running)
    for more in ((), ("--wait",)):
        Page(oracle_web, *more)
    assert told == [True, None] * 2


def test_the_apps_page_wakes_what_reads_ahead(page, monkeypatch):
    """So its first screen is under way before it is asked for."""
    woken = []
    monkeypatch.setattr(page.app.front, "_opened", lambda: woken.append(1))
    assert page.get("/").status == 200 and page.get("/nothing-is-here").status == 404
    assert woken == [1]
    page.read("/meta")                                    # as it does for as long as it is open
    assert woken == [1, 1]


def test_a_look_at_a_conversation_scans_nothing_of_its_own(page, billing, monkeypatch):
    """It takes the shared read, whose age it says; what is sent begins with a scan (DEC_ADR_050_D4)."""
    scans, scanned = [], cli_main._oracle_scan_document
    monkeypatch.setattr(cli_main, "_oracle_scan_document", lambda *a: scans.append(1) or scanned(*a))
    of = f"{billing.state_root}|s-1"
    asked = page.get(f"/api/v1/conversation?of={of}".replace("|", "%7C"))
    body = json.loads(asked.body)
    assert body["data"]["of"] == of and 0 <= body["age"] < 60 and len(scans) == 1
    scans.clear()
    about = {"rule": "x", "way": "fix", "note": None}
    assert page.post("/conversation/send",
                     {"of": of, "turn": "x", "text": "", "about": about}).status == 409
    assert scans


def test_whatever_is_really_done_lets_go_of_what_was_read(page, billing, monkeypatch):
    """A message is typed seconds after it was sent, an action ends later than its tap; the old page's
    deeds write the same lines (DEC_ADR_050_D4)."""
    dropped = []
    monkeypatch.setattr(ReadAhead, "drop", lambda ahead: dropped.append(1))
    app = page.app
    for write in (app.sender.audit, app.remote.audit.record, app.signing.audit, app.rules.audit):
        write({"event": "x"})
        assert dropped.pop() == 1 and not dropped
    written = []
    cli_main._oracle_audit(oracle_home(), written.append)({"event": "x"})
    assert written == [{"event": "x"}]


def test_without_a_built_app_todays_page_is_as_it_was(billing, oracle_web, monkeypatch, capsys):
    monkeypatch.setattr(appfiles, "shipped", lambda: None)
    page = Page(oracle_web)
    shown = page.get("/").body.decode()
    assert '<main id="screen">' in shown and 'id="newapp"' not in shown
    assert page.get("/task/").status == 404
    assert page.read("/lines")["lines"]


def test_the_documents_are_built_while_it_serves_and_no_longer(page, oracle_builds):
    assert [builds.told for builds in oracle_builds] == [["start", "close"]]


def test_the_agents_mode_builds_and_ends_them_too(billing, oracle_web, oracle_builds):
    Page(oracle_web, "--wait")
    assert oracle_builds[-1].told == ["start", "close"]


def test_without_an_environment_for_its_documents_a_project_says_so(page, oracle_builds):
    oracle_builds[-1].look()
    (book,) = page.read("/documents")["books"]
    assert book["name"] == "Billing" and book["why"]
    assert not oracle_builds[-1].step()


def test_a_draft_is_kept_for_a_task_under_way_and_none_is_lost_where_nobody_knows(page, billing):
    tasks = cli_main._library_tasks(_reader())
    (task,) = tasks(str(billing.state_root))
    assert (task.session, task.title) == ("s-1", "Round the sums")
    assert str(task.worktree) == str(billing.root) and tasks("gone") is None


def _reader():
    index = cli_main._project_index()
    return cli_main._oracle_ahead(
        index, lambda: cli_main._oracle_scan_document(index, _cache(), cli_main._oracle_gates()),
        cli_main._oracle_review_reader(index), build="")


def test_landings_that_cannot_be_read_leave_the_line_readable(billing):
    class Broken:
        def read(self, document):
            raise InvariantError("no")

    index = cli_main._project_index()
    assert cli_main._oracle_ahead(
        index, lambda: cli_main._oracle_scan_document(index, _cache(), cli_main._oracle_gates()),
        Broken(), build="").read().projects


# -- a question, from the agent to the page and back ----------------------------------------------


def test_a_question_is_filed_shown_answered_and_read(page, billing, tmp_path, capsys):
    made = ask(tmp_path)
    said = capsys.readouterr().out
    assert made in said and "whole in Oracle" in said
    one = question_store().get(made)
    assert (one.project, one.project_name, one.session, one.host) == (
        str(billing.state_root), "Billing", "s-1", "window-1")

    front = page.read("/lines")
    assert front["waits"][0]["says"] == f"Billing asks: {ASKED['question']}"
    assert front["lines"][0]["now"][0]["kind"] == "asks"
    shown = page.read(f"/questions/{made}")
    assert shown["speaking"]["can"] is False and "not installed" in shown["speaking"]["why_not"]
    answer = page.post(f"/questions/{made}/answer", {
        "choices": [2], "words": "", "files": [], "spoken": None, "turn": shown["turn"]})
    assert answer.status == 200, answer.body

    assert main(["ask", "wait", made]) == 0
    out = capsys.readouterr().out
    assert "Answered in Oracle" in out and "2. As large as the others" in out
    assert question_store().get(made).state == q.READ
    # Each step has its line in the audit, and no word of it.
    log = (oracle_home() / AUDIT_FILE).read_text()
    assert all(event in log for event in ("question-filed", "question-answered", "question-read"))
    assert "Smaller" not in log


def test_words_count_only_where_the_window_heard_them(billing, tmp_path, capsys):
    made = ask(tmp_path)
    assert main(["ask", "answered", made, "--choice", "1", "--words", "the first"]) == 1
    assert "not typed in this conversation" in capsys.readouterr().err
    store = question_store()
    store.change(made, lambda one: replace(one, filed=one.filed - 60))
    AttentionStore(JsonStore(billing.state_root)).prompt(
        "window-1", received=prompt_digest("the first"))
    assert main(["ask", "answered", made, "--choice", "1", "--words", "the first"]) == 0
    assert "Answered at the Mac" in capsys.readouterr().out
    assert store.get(made).state == q.READ


def test_a_question_with_a_token_or_without_its_page_is_refused(billing, tmp_path, capsys):
    path = tmp_path / "ask.yaml"
    path.write_text(yaml.safe_dump({"questions": [{
        **ASKED, "about": "The key is gh" + "p_" + "a" * 20,
        "attached": [{"name": "page", "page": "look", "caption": "The page"}]}]}))
    assert main(["ask", "file", str(path)]) == 1
    said = capsys.readouterr().err
    assert "holds a key or a token" in said and "no docs project" in said
    assert question_store().shelf().questions == ()


def test_outside_a_task_nobody_asks_and_anybody_reads(billing, tmp_path, monkeypatch, capsys):
    made = ask(tmp_path)
    monkeypatch.delenv("INVARIANT_SESSION_ID")
    monkeypatch.chdir(tmp_path)
    capsys.readouterr()
    assert main(["ask", "list"]) == 0 and made in capsys.readouterr().out
    assert main(["ask", "show", made]) == 0 and "Smaller" in capsys.readouterr().out
    assert main(["ask", "withdraw", made, "--reason", "No longer needed."]) != 0
    monkeypatch.chdir(billing.root)
    assert main(["ask", "withdraw", made, "--reason", "No longer needed.", "--id", "s-1"]) == 0


def test_a_project_nobody_registered_has_its_own_settings(billing, tmp_path):
    index = cli_main._project_index()
    index.remove(str(billing.state_root))
    assert cli_main._question_root(index, str(billing.state_root)) == str(billing.root)
    with pytest.raises(InvariantError):
        cli_main._question_root(index, "/elsewhere")
    assert ask(tmp_path)


def test_the_hosts_question_tool_is_known_to_the_rules_with_whether_the_user_is_reached(
        billing, monkeypatch):
    from invariant.hosts.claude_code import ClaudeCodeHost

    monkeypatch.setattr(ClaudeCodeHost, "question_tool", "AskUserQuestion", raising=False)
    tool = cli_main.Context().rule_context().question_tool
    assert tool.name == "AskUserQuestion" and tool.reaches() is False
    _paired(DeviceStore(oracle_home()))
    assert tool.reaches() is False                      # paired, and no alert reaches it
    monkeypatch.setattr(alerts_wiring, "reached", lambda home: True)
    assert tool.reaches() is (appfiles.FOLDER / appfiles.RECORD).is_file()


# -- the watcher, and what the oracle types ---------------------------------------------------------


def test_the_watcher_tells_of_it_once_and_lines_it_types_are_none_of_a_persons(
        billing, tmp_path, monkeypatch, capsys):
    notifier, typed = RecordingNotifier(), []
    monkeypatch.setattr(cli_main, "_oracle_notifier", lambda: notifier)
    monkeypatch.setattr(cli_main, "_real_chain_typer",
                        lambda: lambda tty, line: typed.append((tty, line)) or ("typed", ""))
    made = ask(tmp_path)
    assert main(["oracle", "watch", "--once", "--no-chain"]) == 0
    assert f"ASK  Billing  {made}: its notice" in capsys.readouterr().out
    assert [sent.title for sent in notifier.sent] == ["Billing asks you something."]
    assert main(["oracle", "watch", "--once", "--no-chain", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["questions"] == []

    assert cli_main._chain_typer()("ttys004", "Go on.") == ("typed", "")
    assert typed == [("ttys004", "Go on.")] and cli_main._oracle_typed().has("Go on.")
    cli_main._note_first_message("Resume the task.")
    cli_main._note_first_message(None)
    assert cli_main._oracle_typed().has("Resume the task.")


@pytest.mark.parametrize("installed", [True, False])
def test_a_question_is_offered_aloud_where_an_answer_can_be_spoken(
        billing, tmp_path, monkeypatch, oracle_speech, installed):
    if installed:
        monkeypatch.setattr(oracle_speech, "program_path", lambda: tmp_path / "program")
        monkeypatch.setattr(oracle_speech, "model_path", lambda: tmp_path / "model")
    made, notifier = ask(tmp_path), RecordingNotifier()
    step = cli_main._oracle_question_step(cli_main._project_index(), notifier)
    filed, key = question_store().get(made).filed, str(billing.state_root)
    step.shown = step.reaches = lambda: True
    step.steps.settings = lambda _project: q.QuestionSettings(voice_hours=None)
    idle = {"projects": [{"project": {"key": key, "name": "Billing"}, "unread": None, "rows": [{
        "kind": "session", "project": key, "session_id": "s-1", "turn_state": "idle",
        "last_activity": filed, "signals": [], "hosts": [{"current": True, "alive": True}]}]}]}
    for minutes in (0, 16):
        step.steps.clock = lambda later=minutes * 60: filed + 1 + later
        step.step(idle, step.steps.clock())
    assert [sent.opens for sent in notifier.sent] == [
        f"/question/?id={made}",
        *([f"/question/?id={made}&speak=1"] if installed else [])]


def test_a_first_message_that_cannot_be_noted_opens_its_window_all_the_same(monkeypatch, capsys):
    class Full:
        def note(self, line):
            raise InvariantError("full")

    monkeypatch.setattr(cli_main, "_oracle_typed", Full)
    cli_main._note_first_message("Begin.")
    assert "was not noted: full" in capsys.readouterr().err


def test_an_agent_is_told_what_it_asked_when_its_session_is_opened_again(billing, tmp_path):
    made = ask(tmp_path)
    ctx = cli_main.Context()
    (line,) = ctx.question_lines(ctx.require_session())
    assert f"invariant ask wait {made}" in line


# -- speaking, and doctor ------------------------------------------------------------------------------


def test_speech_is_installed_by_a_person_with_the_model_of_this_mac(
        oracle_speech, monkeypatch, capsys):
    monkeypatch.setattr("platform.machine", lambda: "x86_64")
    assert main(["oracle", "speech", "install"]) == 0
    assert capsys.readouterr().out == "asked for small, by nobody\n"
    monkeypatch.setattr("platform.machine", lambda: "arm64")
    assert main(["oracle", "speech", "install", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["said"] == "asked for turbo, by nobody"
    assert main(["oracle", "speech", "install", "--model", "small"]) == 0
    assert "small" in capsys.readouterr().out
    assert main(["oracle", "speech", "status"]) == 0
    assert "not installed" in capsys.readouterr().out
    assert main(["oracle", "speech", "remove"]) == 0
    assert capsys.readouterr().out == "removed\n"


def test_the_real_speech_finds_nothing_where_nothing_is(monkeypatch, tmp_path):
    speech = cli_main._real_oracle_speech()
    assert speech.model() is None and speech.trial is not None
    assert str(speech.folder).startswith(os.environ["INVARIANT_HOME"])


def test_doctor_says_what_the_app_can_do_and_fails_for_none_of_it(monkeypatch):
    rows = {label: (ok, said) for label, ok, said in cli_main._oracle_app_checks()}
    assert rows["oracle speech"][0] and "not installed" in rows["oracle speech"][1]
    assert rows["oracle library search"][0]
    monkeypatch.setattr(documents, "possible", lambda: False)
    rows = {label: (ok, said) for label, ok, said in cli_main._oracle_app_checks()}
    assert rows["oracle library search"][0] and "not searched" in rows["oracle library search"][1]


# -- today's page, opened at a place -------------------------------------------------------------------


needs_engine = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")


@needs_engine
def test_what_the_address_asks_for():
    asks = ["?open=detail&key=K%7Ct1", "?open=reviews", "?open=leftovers&key=x", "?open=detail",
            "?open=rules", "?open=signature&key=a+b", "?open=chain&key=%E0%A4%A", "", "?x",
            "?open=settings"]
    script = (_PRELUDE + _script() + _HELPERS
              + f"say({json.dumps(asks)}.map((s) => ORACLE.asked(s)));")
    out = subprocess.run([*ENGINE, script], capture_output=True, text=True, timeout=60, check=False)
    assert json.loads(out.stdout.strip().splitlines()[-1]) == [
        {"screen": "detail", "key": "K|t1"}, {"screen": "reviews", "key": None},
        {"screen": "leftovers", "key": None}, None, None, {"screen": "signature", "key": "a b"},
        None, None, None, {"screen": "settings", "key": None}], out.stderr


@needs_engine
@pytest.mark.parametrize("at", ["/old", "/old/", "/"])
def test_it_opens_there_drops_the_address_and_goes_back_to_the_overview(at):
    """What it was asked to open is let go, and the address it stands at is kept: at ``/``
    the app stands, so a reload would lead there."""
    answers = {"/api/state": [200, _state()]}
    script = (_PRELUDE + f"answers = {json.dumps(answers)};\n"
              + 'location.search = "?open=detail&key=K%7Ct1";\n'
              + f"location.pathname = {json.dumps(at)};\n"
              + "const replaced = [];\n"
              + "history.replaceState = (state, title, url) => { replaced.push(url); };\n"
              + _script() + _HELPERS + r"""
(async () => {
  await settle();
  const there = {replaced: replaced, state: history.state,
                 tiles: withClass(screen(), "tile").length};
  history.back();
  await settle();
  say({there: there, tiles: withClass(screen(), "tile").length});
})().catch((err) => say({error: String(err)}));
""")
    out = subprocess.run([*ENGINE, script], capture_output=True, text=True, timeout=60, check=False)
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert result["there"] == {"replaced": [at], "state": {"screen": "detail", "key": "K|t1"},
                               "tiles": 0}, result
    assert result["tiles"] > 0


def test_whoever_starts_the_web_agent_stands_behind_the_seams():
    """No test runs git, Sphinx or a speech program of this Mac on its own thread."""
    bare = [f.name for f in sorted(Path(__file__).parent.glob("test_*.py"))
            if _starts_it_bare(_run_here(f.name, f.read_text(encoding="utf-8")))]
    assert bare == []


def _starts_it_bare(text: str) -> bool:
    return (re.search(r'main\(\[\s*"oracle", "(web|speech)"|cmd_oracle_web\(', text) is not None
            and "from web_seams import builds_seam, speech_seam" not in text)


def _run_here(name: str, text: str) -> str:
    """``text`` as this interpreter runs it. The removal test's ``BUILD`` is the one
    text left out: it proves the real builder, in an interpreter of its own and a
    home with no project, so it finds nothing to build."""
    if name != "test_plugin_removal.py":
        return text
    tree = ast.parse(text)
    (build,) = [node.value for node in tree.body if isinstance(node, ast.Assign)
                and [ast.unparse(target) for target in node.targets] == ["BUILD"]]
    handed = [after for node in ast.walk(tree) if isinstance(node, ast.List)
              for before, after in pairwise(node.elts) if ast.unparse(before) == "'-c'"]
    used = [node for node in ast.walk(tree) if isinstance(node, ast.Name) and node.id == "BUILD"
            and isinstance(node.ctx, ast.Load)]
    assert used and all(node in handed for node in used), "BUILD runs in its own interpreter alone"
    return text.replace(ast.get_source_segment(text, build), "")


def test_the_removal_test_is_excepted_for_its_own_interpreters_text_alone():
    name = "test_plugin_removal.py"
    text = (Path(__file__).parent / name).read_text(encoding="utf-8")
    assert _starts_it_bare(text) and not _starts_it_bare(_run_here(name, text))
    later = text + "\n\ndef test_later():\n    cli_main.cmd_oracle_web(None)\n"
    assert _starts_it_bare(_run_here(name, later))
    with pytest.raises(AssertionError, match="its own interpreter alone"):
        _run_here(name, text + "\n\nexec(BUILD)\n")
