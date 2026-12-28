"""BUG_236, landing 2, put together: a question stands in Claude Code's dialog and in Oracle
at once, the first answer counts, and the other place closes (ruling 41 of ADR-045,
DEC_ADR_045_B236B, DEC_ADR_045_B236C).

A person's path through the real commands: ``ask file`` prints the dialog, each hook gets the
payload Claude Code 2.1.358 hands it, and a paired phone answers over the page's own route.
Nothing is typed anywhere: a typer fails the test.
"""

from __future__ import annotations

import io
import json
import os
import signal
import threading
import time
from dataclasses import replace

import pytest
from test_oracle_composition import ASKED, Page, ask, billing  # noqa: F401
from test_oracle_scan import put_attention
from web_seams import builds_seam, speech_seam  # noqa: F401

from invariant.cli import alerts_wiring
from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import questions as q
from invariant.core.questionstore import question_store
from invariant.core.store import JsonStore
from invariant.oracle.attention import AttentionStore

WINDOW, CALL, TOOL = "window-1", "toolu_1", "AskUserQuestion"
COLOUR = {**ASKED, "question": "In which colour?", "choices": [
    {"title": "Red", "leads_to": "It stands out."}, {"title": "Grey", "leads_to": "It is calm."}]}


def the_user_leaves():
    """SIGTERM, as the host sends it, once somebody listens: on a busy machine that takes a while."""
    before = signal.getsignal(signal.SIGTERM)

    def leave():
        until = time.monotonic() + 20
        while signal.getsignal(signal.SIGTERM) is before and time.monotonic() < until:
            time.sleep(0.02)
        time.sleep(0.3)
        signal.raise_signal(signal.SIGTERM)

    threading.Thread(target=leave, daemon=True).start()


@pytest.fixture
def desk(billing, oracle_web, monkeypatch, tmp_path, capsys):  # noqa: F811
    """The project with a phone whose alerts work, and a window that began with every hook."""
    monkeypatch.setattr(alerts_wiring, "reached", lambda home: True)
    monkeypatch.setattr(cli_main, "_real_chain_typer",
                        lambda: lambda tty, line: pytest.fail(f"typed: {line}"))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(billing.root))
    monkeypatch.setenv("CLAUDE_PID", str(os.getpid()))
    put_attention(billing, WINDOW, pid=os.getpid(), turn="running", closes_dialogs=True)
    return Desk(billing, Page(oracle_web), tmp_path, monkeypatch, capsys)


class Desk:
    def __init__(self, manifest, page, folder, monkeypatch, capsys) -> None:
        self.manifest, self.page, self.folder = manifest, page, folder
        self._monkeypatch, self._capsys = monkeypatch, capsys
        self.said = {"session_id": WINDOW, "cwd": str(manifest.root)}
        #: Every dialog the last filing printed.
        self.calls: list[dict] = []

    # the agent
    def file(self, *raws) -> tuple[list[str], dict]:
        self._capsys.readouterr()
        before = {one.id for one in question_store().shelf().questions}
        ask(self.folder, *(raws or (ASKED,)))
        said = self._capsys.readouterr().out
        self.calls = [json.loads(line) for line in said.splitlines()
                      if line.startswith('{"questions"')]
        return [one.id for one in question_store().shelf().questions
                if one.id not in before], self.calls[0] if self.calls else None

    def hook(self, event, **body) -> dict:
        self._capsys.readouterr()
        self._monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(
            {**self.said, **body})))
        assert main(["hook", event]) == 0
        return json.loads(self._capsys.readouterr().out)

    def opens(self, call, tool_use_id=CALL) -> str:
        """Why the dialog may not open; empty where it does."""
        said = self.hook("pre-tool-use", tool_name=TOOL, tool_input=call,
                         tool_use_id=tool_use_id).get("hookSpecificOutput", {})
        return said["permissionDecisionReason"] if said.get("permissionDecision") == "deny" else ""

    def beside(self, call) -> dict:
        """What the hook beside the open dialog answers."""
        return self.hook("permission-request", tool_name=TOOL, tool_input=call).get(
            "hookSpecificOutput", {}).get("decision", {})

    def tapped(self, call, answers, tool_use_id=CALL) -> dict:
        return self.hook("post-tool-use", tool_name=TOOL, tool_use_id=tool_use_id,
                         tool_input={**call, "answers": answers},
                         tool_response={**call, "answers": answers, "annotations": {}})

    # the phone
    def phone(self, made, step="answer", **body) -> None:
        turn = self.page.read(f"/questions/{made}")["turn"]
        body = body if step != "answer" else {"words": "", "files": [], "spoken": None, **body}
        answer = self.page.post(f"/questions/{made}/{step}", {**body, "turn": turn})
        assert answer.status == 200, answer.body

    def attention(self) -> dict:
        return AttentionStore(JsonStore(self.manifest.state_root)).read(WINDOW).to_dict()

    def card(self) -> dict:
        view = json.loads(self.page.get("/api/state").body)["view"]
        (needs,) = [group for group in view["groups"] if group["id"] == "needs"]
        (card,) = needs["cards"]
        return card


def words(call, n=0) -> str:
    return call["questions"][n]["question"]


def context(said) -> str:
    return said.get("hookSpecificOutput", {}).get("additionalContext", "")


# -- in the dialog ---------------------------------------------------------------------


def test_a_tap_in_the_dialog_is_the_answer_and_closes_it_in_oracle(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    said = context(desk.tapped(call, {words(call): "As large as the others"}))
    one = question_store().get(made)
    assert (one.state, one.answer.channel, one.answer.choices) == (q.READ, q.DIALOG, (2,))
    assert one.dialog is None and "Answered at the Mac" in said and "2. As large" in said
    shown = desk.page.read(f"/questions/{made}")
    assert shown["state"] == q.READ and shown["answer"]["where"] == "Answered at the Mac"


def test_own_words_count_too_and_a_skipped_question_stays_open(desk):
    (one, two), call = desk.file(ASKED, COLOUR)
    assert desk.opens(call) == ""
    said = context(desk.tapped(call, {words(call, 1): "blue, please"}))
    assert f"invariant ask wait {one}" in said and "blue, please" in said
    assert question_store().get(one).state == q.OPEN and question_store().get(one).dialog is None
    assert question_store().get(two).answer.words == "blue, please"


def test_of_several_each_keeps_the_first_answer_it_got(desk):
    (one, two), call = desk.file(ASKED, COLOUR)
    assert desk.opens(call) == ""
    desk.phone(one, choices=[2])
    said = desk.tapped(call, {words(call, 1): "Grey"})
    assert "2. As large as the others" in context(said) and "2. Grey" in context(said)
    assert "systemMessage" not in said                  # nothing was picked in vain
    held = {made: question_store().get(made).answer for made in (one, two)}
    assert (held[one].channel, held[two].channel) == ("oracle", q.DIALOG)


# -- in Oracle -------------------------------------------------------------------------


def test_an_answer_in_oracle_closes_the_open_dialog_and_reaches_the_agent(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    later = threading.Timer(0.3, lambda: desk.phone(made, choices=[1], words="but not the last"))
    later.start()
    began = time.monotonic()
    decision = desk.beside(call)
    later.join()
    assert time.monotonic() - began < 5
    assert decision["behavior"] == "allow"
    line = decision["updatedInput"]["answers"][words(call)]
    assert line == "Smaller. In their words: but not the last"
    said = desk.tapped(call, {words(call): line})
    assert "Answered in Oracle" in context(said) and "In their words: but not the last" in context(
        said)
    assert "systemMessage" not in said                  # what the dialog shows is what counts
    assert question_store().get(made).state == q.READ


def test_the_dialog_tapped_second_changes_nothing_and_says_so(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    desk.phone(made, choices=[1])
    said = desk.tapped(call, {words(call): "As large as the others"})
    assert said["systemMessage"].startswith("Answered in Oracle first: Smaller.")
    assert "1. Smaller" in context(said)
    assert question_store().get(made).answer.choices == (1,)


def test_an_answer_that_comes_before_the_dialog_keeps_it_from_opening(desk):
    (made,), call = desk.file()
    desk.phone(made, choices=[1])
    assert f"invariant ask wait {made}" in desk.opens(call)
    assert question_store().get(made).dialog is None


@pytest.mark.parametrize(("step", "body", "word"), [
    ("ask-back", {"words": "What does it cost?"}, "asks back"),
    ("later", {"when": "hour"}, "put")])
def test_asking_back_and_later_close_the_dialog_and_say_what_to_do(desk, step, body, word):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    desk.phone(made, step, **body)
    decision = desk.beside(call)
    assert decision["behavior"] == "deny"
    assert word in decision["message"] and f"invariant ask wait {made}" in decision["message"]
    assert question_store().get(made).dialog is None
    assert desk.attention()["waiting"] is None
    assert f"invariant ask wait {made}" in desk.opens(call, "toolu_2")    # not before it is read


# -- the dialog goes -------------------------------------------------------------------


def test_esc_leaves_the_question_open_and_says_that_the_turn_is_over(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    the_user_leaves()
    before = signal.getsignal(signal.SIGTERM)
    assert desk.beside(call) == {}
    assert signal.getsignal(signal.SIGTERM) is before
    one, attention = question_store().get(made), desk.attention()
    assert (one.state, one.dialog, one.waiting) == (q.OPEN, None, None)
    assert attention["waiting"] is None and attention["turn"] == "ended"


@pytest.mark.parametrize("event", ["user-prompt-submit", "stop", "session-end"])
def test_a_dialog_nobody_heard_the_end_of_is_over_with_the_next_word(desk, event):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    desk.hook(event, prompt="Go on.")
    assert question_store().get(made).dialog is None


# -- what may open ---------------------------------------------------------------------


def test_a_bare_dialog_is_refused_and_told_to_be_filed_first(desk):
    call = {"questions": [{"question": "Now?", "header": "Now", "multiSelect": False, "options": [
        {"label": "Yes", "description": ""}, {"label": "No", "description": ""}]}]}
    assert "invariant ask file" in desk.opens(call)
    (made,), _ = desk.file()
    assert f"invariant ask show {made}" in desk.opens(call)


def test_a_window_whose_dialog_oracle_cannot_close_asks_as_before(desk):
    put_attention(desk.manifest, WINDOW, pid=os.getpid(), turn="running")
    (made,), call = desk.file()
    assert call is None                                 # so nobody is told to open one
    filed = question_store().get(made)
    asks = {"questions": [{"question": filed.question, "header": "Q", "multiSelect": False,
                           "options": [{"label": c.title, "description": ""}
                                       for c in filed.choices]}]}
    assert f"invariant ask wait {made}" in desk.opens(asks)


@pytest.mark.parametrize("where", ["both", "oracle", "window_first"])
def test_the_setting_says_whether_a_dialog_opens(desk, where):
    path = desk.manifest.path
    path.write_text(path.read_text() + f"\noracle:\n  questions:\n    where: {where}\n")
    _, call = desk.file()
    assert (call is None) is (where == "oracle")
    if call is not None:
        assert desk.opens(call) == ""


def test_where_no_alert_reaches_the_user_every_dialog_opens(desk, monkeypatch):
    monkeypatch.setattr(alerts_wiring, "reached", lambda home: False)
    put_attention(desk.manifest, WINDOW, pid=os.getpid(), turn="running")
    (made,), call = desk.file()
    assert desk.opens(call) == "" and desk.opens({"questions": []}, "toolu_2") == ""
    desk.tapped(call, {words(call): "Smaller"})
    assert question_store().get(made).answer.choices == (1,)


def test_questions_that_cannot_be_read_keep_no_dialog_from_opening(desk, monkeypatch):
    from invariant.core.errors import StateError

    _, call = desk.file()
    monkeypatch.setattr("invariant.core.questionstore.QuestionStore.shelf",
                        lambda self: (_ for _ in ()).throw(StateError("gone")))
    assert desk.opens(call) == ""
    the_user_leaves()
    assert desk.beside(call) == {}                      # it watches on until the user leaves it
    attention = desk.attention()
    assert attention["turn"] == "ended" and "gone" in attention["degraded"]["error"]


# -- one wait --------------------------------------------------------------------------


def test_an_open_dialog_of_a_filed_question_is_one_wait_on_the_page_and_in_the_app(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    desk.hook("notification", notification_type="permission_prompt", message="Claude needs you")
    assert desk.attention()["waiting"]["filed"] is True
    card = desk.card()
    assert [link["href"] for link in card["links"]] == [f"/app/question/?id={made}"]
    assert card["answer"] is None and card["note"] == ASKED["question"]
    front = desk.page.read("/lines")
    asks = [one for one in front["waits"] if "asks" in one["says"]]
    assert len(asks) == 1 and front["lines"][0]["now"][0]["kind"] == "asks"


def test_an_open_dialog_of_its_own_is_its_own_wait(desk, monkeypatch):
    monkeypatch.setattr(alerts_wiring, "reached", lambda home: False)
    desk.opens({"questions": [{"question": "Now?", "options": []}]})
    assert "filed" not in desk.attention()["waiting"]


def test_an_answer_to_a_dialog_nobody_can_close_says_where_it_stands(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""                       # and nothing waits beside it
    desk.phone(made, choices=[1])
    assert "dialog" in desk.page.read(f"/questions/{made}")["answer"]["got"]


# -- what the agent is told ------------------------------------------------------------


def test_the_dialog_is_printed_again_after_a_reply(desk, capsys):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    desk.phone(made, "ask-back", words="What does it cost?")
    desk.beside(call)
    assert main(["ask", "wait", made]) == 0
    reply = desk.folder / "reply.yaml"
    reply.write_text("words: Nothing at all.\n")
    capsys.readouterr()
    assert main(["ask", "reply", made, "--file", str(reply)]) == 0
    assert json.dumps(call, ensure_ascii=False) in capsys.readouterr().out
    assert desk.opens(call, "toolu_2") == ""


def test_the_probe_of_doctor_waits_for_nothing_and_changes_nothing(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    assert desk.hook("permission-request", invariantProbe=True, tool_name=TOOL,
                     tool_input=call) == {}
    assert question_store().get(made).dialog is not None


# -- when something of it fails -----------------------------------------------------------


def test_a_tap_for_a_question_taken_back_meanwhile_is_told_to_the_agent(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    assert main(["ask", "withdraw", made, "--reason", "It is not needed any more."]) == 0
    said = context(desk.tapped(call, {words(call): "Smaller"}))
    assert "could not be kept" in said and "taken back" in said
    assert question_store().get(made).state == q.TAKEN_BACK


def test_a_question_taken_back_meanwhile_closes_its_dialog(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    main(["ask", "withdraw", made, "--reason", "It is not needed any more."])
    assert "taken back" in desk.beside(call)["message"]


def test_a_desk_that_cannot_be_put_together_costs_no_hook_its_answer(desk, monkeypatch):
    (made,), call = desk.file()
    monkeypatch.setattr(cli_main, "_made_dialog_desk",
                        lambda *_: (_ for _ in ()).throw(RuntimeError("no")))
    assert desk.opens(call) == "" and desk.beside(call) == {}
    assert desk.attention()["degraded"]["error"] == "RuntimeError: no"
    assert question_store().get(made).dialog is None


def test_a_window_nobody_knows_of_has_no_dialog_oracle_could_close(desk):
    from invariant.cli.dialog_desk import window_closes

    store = JsonStore(desk.manifest.state_root)
    assert window_closes(store, WINDOW) is True
    assert [window_closes(store, one) for one in (None, "", "window-2", "../x")] == [False] * 4


def test_waiting_beside_it_works_off_the_main_thread_too(desk):
    from invariant.cli.dialog_desk import _told_when_it_goes

    seen = []

    def wait():
        with _told_when_it_goes():
            seen.append(signal.getsignal(signal.SIGTERM))

    before = signal.getsignal(signal.SIGTERM)
    thread = threading.Thread(target=wait)
    thread.start()
    thread.join()
    assert seen == [before]


# -- several in one dialog ----------------------------------------------------------------


BRANCH = {**ASKED, "question": "Delete the old branch?", "choices": [
    {"title": "Yes", "leads_to": "It is gone."}, {"title": "No", "leads_to": "It stays."}]}
UNMERGED = {**BRANCH, "question": "Delete the old branch? It has unmerged work."}


def held(*made) -> list:
    return [(one.state, one.answer and one.answer.choices)
            for one in map(question_store().get, made)]


def test_each_answer_lands_on_the_question_it_was_given_to(desk):
    (one, two), call = desk.file(BRANCH, UNMERGED)
    assert desk.opens(call) == ""
    said = context(desk.tapped(call, {words(call, 0): "Yes", words(call, 1): "No"}))
    assert held(one, two) == [(q.READ, (1,)), (q.READ, (2,))]
    assert "1. Yes" in said and "2. No" in said


def test_a_question_nobody_filed_does_not_pass_for_one_that_begins_like_it(desk):
    (made,), call = desk.file(BRANCH)
    more = json.loads(json.dumps(call).replace(
        "Delete the old branch?", "Delete the old branch? And push main?"))
    assert "invariant ask file" in desk.opens(more)
    desk.tapped(more, {words(more): "Yes"})
    assert held(made) == [(q.OPEN, None)]


def test_two_with_the_same_words_each_get_their_own_answer(desk):
    (one, two), _ = desk.file(BRANCH, BRANCH)
    for n, (made, label) in enumerate(((one, "Yes"), (two, "No"))):
        call = desk.calls[n]
        assert desk.opens(call, f"toolu_{n}") == ""
        assert question_store().get(made).dialog is not None
        desk.tapped(call, {words(call): label}, f"toolu_{n}")
    assert held(one, two) == [(q.READ, (1,)), (q.READ, (2,))]


def test_one_put_off_leaves_the_others_to_be_asked_at_once(desk):
    (one, two), call = desk.file(ASKED, COLOUR)
    assert desk.opens(call) == ""
    desk.phone(one, "later", when="hour")
    said = desk.beside(call)["message"]
    rest = next(json.loads(line) for line in said.splitlines() if line.startswith('{"questions"'))
    assert [item["question"] for item in rest["questions"]] == [words(call, 1)]
    assert f"invariant ask wait {one}" in said and COLOUR["question"] in said
    assert desk.opens(rest, "toolu_2") == ""
    desk.tapped(rest, {words(rest): "Grey"}, "toolu_2")
    assert held(one, two) == [(q.PUT_OFF, None), (q.READ, (2,))]


def test_one_asked_back_is_replied_to_first_and_then_all_are_asked_again(desk, capsys):
    (one, two), call = desk.file(ASKED, COLOUR)
    assert desk.opens(call) == ""
    desk.phone(two, "ask-back", words="Which grey?")
    said = desk.beside(call)["message"]
    assert '{"questions"' not in said                   # the user waits for the reply
    assert COLOUR["question"] in said and f"invariant ask wait {two}" in said
    assert main(["ask", "wait", two]) == 0
    reply = desk.folder / "reply.yaml"
    reply.write_text("words: A light one.\n")
    capsys.readouterr()
    assert main(["ask", "reply", two, "--file", str(reply)]) == 0
    out = capsys.readouterr().out
    assert json.dumps(call, ensure_ascii=False) in out and one in out
    assert desk.opens(call, "toolu_2") == ""


def test_one_answered_in_oracle_beside_one_put_off_is_named_to_be_read(desk):
    (one, two), call = desk.file(ASKED, COLOUR)
    assert desk.opens(call) == ""
    desk.phone(one, choices=[2])
    desk.phone(two, "later", when="hour")
    said = desk.beside(call)["message"]
    assert f"invariant ask wait {one}" in said and '{"questions"' not in said


# -- what fails leaves a trace --------------------------------------------------------------


def broken(monkeypatch, *names) -> None:
    from invariant.core.errors import StateError

    for name in names:
        monkeypatch.setattr(f"invariant.core.questionstore.QuestionStore.{name}",
                            lambda *_a, **_k: (_ for _ in ()).throw(StateError("disk gone")))


def test_an_answer_that_cannot_be_kept_is_told_to_the_agent_and_recorded(desk, monkeypatch):
    _, call = desk.file()
    assert desk.opens(call) == "" and desk.attention()["degraded"] is None
    broken(monkeypatch, "shelf")
    said = context(desk.tapped(call, {words(call): "Smaller"}))
    assert "could not be kept" in said and "disk gone" in said and "invariant ask" in said
    failed = desk.attention()["degraded"]
    assert failed["event"] == "post-tool-use" and "disk gone" in failed["error"]


def test_a_dialog_that_could_not_be_noted_tells_the_agent_when_it_comes_back(desk, monkeypatch):
    (made,), call = desk.file()
    with monkeypatch.context() as patch:
        broken(patch, "change")
        assert desk.opens(call) == ""                   # the user is asked all the same
    assert desk.attention()["degraded"]["event"] == "pre-tool-use"
    said = context(desk.tapped(call, {words(call): "Smaller"}))
    assert "could not be kept" in said and made in said
    assert held(made) == [(q.OPEN, None)]


def test_an_answer_that_cannot_be_marked_read_is_recorded(desk, monkeypatch):
    from invariant.domains.questions import Questions

    (made,), call = desk.file()
    assert desk.opens(call) == ""
    monkeypatch.setattr(Questions, "read", lambda *_: (_ for _ in ()).throw(OSError("full")))
    desk.tapped(call, {words(call): "Smaller"})
    assert held(made) == [(q.ANSWERED, (1,))]
    assert "full" in desk.attention()["degraded"]["error"]


def test_a_failed_first_look_does_not_leave_the_dialog_alone(desk, monkeypatch):
    from invariant.core.errors import StateError
    from invariant.core.questionstore import QuestionStore

    (made,), call = desk.file()
    assert desk.opens(call) == ""
    desk.phone(made, choices=[1])
    real, looks = QuestionStore.shelf, []

    def shelf(self):
        looks.append(1)
        if len(looks) == 1:
            raise StateError("busy")
        return real(self)

    monkeypatch.setattr(QuestionStore, "shelf", shelf)
    assert desk.beside(call)["behavior"] == "allow"


# -- two conversations of one task ------------------------------------------------------------


def test_a_second_conversation_does_not_take_the_dialog_of_the_first(desk, monkeypatch):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    question_store().change(made, lambda one: replace(one, waiting={
        "process": os.getpid(), "since": 1.0, "first": 1.0, "until": 9e9}))
    monkeypatch.setitem(desk.said, "session_id", "window-2")
    assert "another conversation" in desk.opens(call, "toolu_2")
    monkeypatch.setitem(desk.said, "session_id", WINDOW)
    desk.tapped(call, {words(call): "Smaller"})
    assert held(made) == [(q.READ, (1,))]


# -- how a dialog that stands is spoken of -------------------------------------------------------


ANSWERED_SAYS = "You answered"


def places(desk, window=None) -> dict[str, str]:
    """What the user reads of it: today's page, the app's cards, the stop, the task's screen
    and the conversation of ``window``, by its session where none is named."""
    from urllib.parse import quote

    key = str(desk.manifest.state_root)
    front = desk.page.read("/lines")
    view = json.loads(desk.page.get("/api/state").body)["view"]
    row = f"{key}|host:{window}" if window else f"{key}|s-1"
    return {
        "today": json.dumps([c for g in view["groups"] for c in g["cards"]]),
        "cards": json.dumps(front["waits"]),
        "stop": json.dumps(front["lines"][0]["now"]),
        "task": desk.page.read(f"/task?key={quote(front['lines'][0]['now'][0]['key'])}")["says"],
        "conversation": desk.page.read(f"/conversation?of={quote(row)}")["says"]}


def test_a_question_that_is_answered_reads_so_in_every_place(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""                       # and nothing waits beside it
    desk.phone(made, choices=[1])
    said = places(desk)
    for place in ("today", "cards", "task", "conversation"):
        assert ANSWERED_SAYS in said[place], place
    assert "answered" in said["stop"]
    assert "Answer it here" not in said["today"]


@pytest.mark.parametrize("case", ["its own", "after a clear", "a second window"])
def test_an_open_question_is_never_called_answered_and_has_one_card(desk, monkeypatch, case):
    window = None if case == "its own" else "window-2"
    if window:                                          # one the task is not bound to
        monkeypatch.setitem(desk.said, "session_id", window)
        put_attention(desk.manifest, window, pid=os.getpid(), turn="running", closes_dialogs=True)
    if case == "after a clear":
        put_attention(desk.manifest, WINDOW, pid=None, last_pid=os.getpid(), ended=True,
                      closes_dialogs=True)
    (made,), call = desk.file()
    assert desk.opens(call) == "" and question_store().get(made).dialog is not None
    said = places(desk, window)
    assert ANSWERED_SAYS not in json.dumps(said)
    cards = [card["kind"] for card in desk.page.read("/lines")["waits"]
             if card["key"] != "oracle|host:watch"]         # no watcher runs beside a test
    assert [kind for kind in cards if kind != "go_ahead"] == ["question"]
    assert said["conversation"].startswith("The agent has asked you a question.")
    assert said["today"].count(ASKED["question"]) == 1


def test_questions_nobody_can_read_are_not_called_answered(desk, monkeypatch):
    _, call = desk.file()
    assert desk.opens(call) == ""
    broken(monkeypatch, "shelf")
    said = places(desk)
    assert ANSWERED_SAYS not in json.dumps(said)
    assert "Claude asked you a question" in said["today"] or "Waiting for your answer" in said[
        "today"]


def test_a_question_taken_back_is_not_called_answered(desk):
    (made,), call = desk.file()
    assert desk.opens(call) == ""
    assert main(["ask", "withdraw", made, "--reason", "It is not needed any more."]) == 0
    assert ANSWERED_SAYS not in json.dumps(places(desk))


def test_one_answered_beside_one_nobody_can_read_is_not_called_answered(desk):
    (one, two), call = desk.file(ASKED, COLOUR)
    assert desk.opens(call) == ""
    desk.phone(one, choices=[1])
    record = question_store().root / two / "question.json"
    record.write_text("{")
    assert ANSWERED_SAYS not in json.dumps(places(desk))
