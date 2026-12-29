"""ADR-045 increment 8, put together: what the oracle typed by itself, what a
window heard, what a question may not hold, its project's settings, and the
page of the documents it attaches (``oracle/typed``, ``oracle/attention``,
``cli/question_desk``)."""

from __future__ import annotations

import datetime
import json
import math
import stat
from dataclasses import replace

import pytest
from test_questiondraft import question

from invariant.cli import question_desk as desk
from invariant.core.errors import StateError
from invariant.core.home import invariant_home
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.core.questions import READ, TAKEN_BACK, QuestionSettings
from invariant.core.questionstore import question_store
from invariant.core.store import JsonStore
from invariant.hosts.claude_code_talk import prompt_digest
from invariant.oracle.attention import HEARD_LIMIT, AttentionStore
from invariant.oracle.typed import FILE, KEPT, TypedLines

NOW = 1_792_640_000.0


def iso(at: float) -> str:
    return datetime.datetime.fromtimestamp(at, datetime.timezone.utc).isoformat(timespec="seconds")


# -- what the oracle typed ------------------------------------------------------------------


@pytest.fixture
def typed(tmp_path):
    return TypedLines(tmp_path / "home", prompt_digest, clock=lambda: NOW)


def test_a_line_is_noted_before_it_is_typed_and_only_its_fingerprint(typed):
    seen = []
    typer = typed.noting(lambda tty, line: seen.append((tty, typed.has(line))) or ("typed", ""))
    assert not typed.has("Run it.")
    assert typer("ttys004", "Run it.") == ("typed", "")
    assert seen == [("ttys004", True)] and typed.has("  Run it.\n")
    assert "Run" not in (typed.store.root / FILE).read_text()


def test_a_line_that_cannot_be_noted_is_not_typed(typed, monkeypatch):
    monkeypatch.setattr(typed, "note", lambda line: (_ for _ in ()).throw(StateError("full")))
    assert typed.noting(lambda *_: pytest.fail("typed"))("ttys004", "x") == ("failed", "full")


def test_the_newest_lines_are_kept(typed):
    typed.store.write(FILE, {"lines": {f"h{n}": 1.0 for n in range(KEPT)}})
    typed.note("one more")
    held = typed.store.read(FILE)["lines"]
    assert len(held) == KEPT and "h0" not in held and typed.has("one more")


def test_a_record_nobody_can_read_vouches_for_nobody(typed):
    typed.store.write(FILE, {"lines": [1]})
    with pytest.raises(StateError):
        typed.has("x")


# -- what a window heard ----------------------------------------------------------------------


@pytest.fixture
def window(tmp_path):
    store = JsonStore(tmp_path / "state")
    times = iter(NOW + n for n in range(99))
    return store, AttentionStore(store, clock=lambda: iso(next(times)))


def heard(store, typed_already=lambda line: False):
    return desk.HeardInWindow(prompt_digest, typed_already), question(
        project=str(store.root), session="s-1", host="window-1", filed=NOW - 5)


def test_the_last_prompts_are_heard_by_their_fingerprints(window):
    store, attention = window
    for n in range(HEARD_LIMIT + 2):
        attention.prompt("window-1", received=prompt_digest(f"answer {n}"))
    record = attention.read("window-1")
    assert len(record.heard) == HEARD_LIMIT
    assert record.heard[-1] == {"hash": record.received["hash"], "at": record.received["at"]}
    ears, asked = heard(store)
    assert ears.heard(asked, "answer 1") is None
    assert ears.heard(asked, " answer 5 ") == NOW + 5
    assert ears.heard(asked, "answer five") is None


def test_the_window_its_session_was_opened_in_again_counts_and_no_other(window):
    store, attention = window
    store.write("sessions/s-1.json", {"host_session_id": "window-3", "hosts": ["window-2"]})
    for name in ("window-2", "window-3", "window-9"):
        attention.prompt(name, received=prompt_digest(f"from {name}"))
    ears, asked = heard(store)
    assert ears.heard(asked, "from window-2") == NOW
    assert ears.heard(asked, "from window-3") == NOW + 1
    assert ears.heard(asked, "from window-9") is None


def test_what_the_oracle_typed_is_no_answer(window):
    store, attention = window
    attention.prompt("window-1", received=prompt_digest("Go on."))
    ears, asked = heard(store, typed_already=lambda line: line == "Go on.")
    assert ears.heard(asked, "Go on.") is None


def test_a_record_that_cannot_be_read_hides_no_other(window):
    store, attention = window
    attention.prompt("window-2", received=prompt_digest("yes"))
    store.write("sessions/s-1.json", {"hosts": ["window-2", "../x"]})
    (store.root / "attention" / "window-1.json").write_text("{")
    ears, asked = heard(store)
    assert ears.heard(asked, "yes") == NOW
    (store.root / "sessions" / "s-1.json").write_text("{")
    assert ears.heard(asked, "yes") is None
    store.write("attention/window-1.json", {"heard": [3, {"hash": prompt_digest("yes"), "at": 7}]})
    assert ears.heard(asked, "yes") is None


# -- what it may not hold, and its settings --------------------------------------------------------


def test_a_token_is_refused_and_a_time_or_a_person_is_not():
    assert desk.secrets_in("Use gh" + "p_" + "a" * 20) == ["a key or a token"]
    assert desk.secrets_in("Tomorrow at 8:00, or ask ada@example.org?") == []


def test_the_settings_are_the_projects_and_the_defaults_where_it_has_none(make_manifest):
    manifest = make_manifest({"oracle": {"questions": {"where": "window_first",
                                                       "window_minutes": 3}}})
    assert desk.settings_of(manifest) == QuestionSettings("window_first", 3)
    asked = []

    def root_of(project):
        asked.append(project)
        if project == "gone":
            raise StateError("not registered")
        return str(manifest.root)

    settings = desk.ProjectSettings(root_of)
    assert settings("billing").where == "window_first" and settings("gone") == QuestionSettings()
    path = manifest.root / MANIFEST_RELPATH
    said = path.read_text()
    path.write_text(said.replace("window_minutes: 3", "window_minutes: 7"))
    assert settings("billing").window_minutes == 7, "as it stands now, not half a minute ago"


def test_while_they_cannot_be_read_none_is_asked_aloud_and_none_is_deleted(make_manifest):
    """The user may have said never aloud, or a year: the shipped hours and days are not theirs."""
    manifest = make_manifest({"oracle": {"questions": {"voice_after": None, "keep_days": 365}}})
    settings = desk.ProjectSettings(lambda _: str(manifest.root))
    (manifest.root / MANIFEST_RELPATH).write_text("oracle: [")
    found = settings("billing")
    assert (found.voice_after, found.keep_days) == (None, math.inf)
    assert found.where == QuestionSettings().where, "it is shown all the same"


def test_null_says_never_aloud_and_at_any_hour(make_manifest):
    said = make_manifest({"oracle": {"questions": {
        "voice_when": "waiting", "voice_after": None, "voice_hours": None}}})
    found = desk.settings_of(said)
    assert (found.voice_when, found.voice_after, found.voice_hours) == ("waiting", None, None)
    late = desk.settings_of(make_manifest({"oracle": {"questions": {
        "voice_after": 5, "voice_hours": [22, 6]}}}))
    assert (late.voice_after, late.voice_hours) == (5, (22, 6))


# -- where it is shown, and who waits on one ------------------------------------------------------------


def test_the_page_shows_it_once_a_device_is_paired_and_the_app_has_the_feature(
        tmp_path, monkeypatch):
    from invariant.oracle import appfiles

    monkeypatch.setattr(appfiles, "FOLDER", tmp_path)
    assert not desk.shown_on_the_page(lambda: ["a phone"])
    record = tmp_path / appfiles.RECORD
    record.write_text(json.dumps({"plugins": [desk.FEATURE]}))
    assert desk.shown_on_the_page(lambda: ["a phone"]) and not desk.shown_on_the_page(list)
    record.write_text(json.dumps({"plugins": ["oracle-queues"]}))
    assert not desk.shown_on_the_page(lambda: ["a phone"])
    record.write_text("[]")
    assert not desk.shown_on_the_page(lambda: ["a phone"])


def test_each_question_of_a_session_is_listed_with_where_the_app_opens_it():
    store = question_store()
    for n, (state, session) in enumerate((("put_off", "s-1"), ("open", "s-1"), (READ, "s-1"),
                                          ("open", "s-2"))):
        store.create(replace(question(), id=f"{n:012x}", state=state, session=session,
                             question=f"Question {n}?"), {})
    project = question().project
    assert desk.filed_questions([desk.FEATURE]) == {
        (project, "s-1"): [
            {"text": "Question 1?", "opens": f"/question/?id={1:012x}"},
            {"text": "Question 0?", "opens": f"/question/?id={0:012x}"}],
        (project, "s-2"): [{"text": "Question 3?", "opens": f"/question/?id={3:012x}"}]}
    without = desk.filed_questions(["oracle-queues"])
    assert [one["opens"] for one in without[(project, "s-1")]] == [None, None]


def test_who_waits_and_what_an_agent_still_has_to_do_with():
    store = question_store()
    for n, state in enumerate(("open", "put_off", "answered", READ, TAKEN_BACK)):
        store.create(replace(question(), id=f"{n:012x}", state=state), {})
    assert desk.waiting_counts() == {(question().project, "s-1"): 2}
    lines = desk.standing_lines(question().project, "s-1")
    assert len(lines) == 3 and "is answered and you have not read it" in lines[2]
    assert f"invariant ask wait {0:012x}" in lines[0]
    assert desk.standing_lines("elsewhere", "s-1") == []
    held = invariant_home() / "questions"
    assert stat.S_IMODE(held.stat().st_mode) == 0o700
    held.chmod(0)
    try:
        assert desk.standing_lines(question().project, "s-1") == []
    finally:
        held.chmod(0o700)


def test_in_its_window_it_is_short_while_the_page_has_the_whole():
    path_of = desk.path_in(question_store())
    short = desk.window_form(question(), shown=True, where="both", path_of=path_of)
    assert "whole in Oracle" in short and "Finished tasks drawn smaller" not in short
    assert desk.window_form(question(), shown=True, where="oracle", path_of=path_of) == (
        "A question waits for you in Oracle.")
    assert "Finished tasks drawn smaller" in desk.window_form(
        question(), shown=False, where="oracle", path_of=path_of)
