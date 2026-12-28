"""What a command is on a sheet, whoever words it (``oracle/sheets``, ADR-045 I27)."""

from __future__ import annotations

import ast
import inspect

import pytest

from invariant.oracle import deedwords, panel, reads, sheets, signing, stepwords
from invariant.oracle.sheets import (
    Command,
    command,
    copy_line,
    outcome,
    reason,
    step_key,
)

ROW = {"kind": "session", "worktree": "/w/billing-s1/", "branch": "session/s1", "root": "/w/billing",
       "origin": "/w/origin", "hosts": [{"host_session_id": "h0", "pid": 1},
                                        {"host_session_id": "h1", "pid": 4100, "current": True}]}
CLOSE = ("invariant", "oracle", "close-host", "h1")


class TestWhichStepACommandIs:
    @pytest.mark.parametrize("words, step", [
        *((words, step) for words, step in sheets.COMMANDS),
        (("session", "resume", "--id", "s1"), "resume"),
        (("session", "resume", "--id", "s1", "--force"), "resume_force")])
    def test_by_its_first_words(self, words, step):
        assert step_key(["invariant", *words]) == step
        assert step in stepwords.STEPS

    @pytest.mark.parametrize("argv", [(), ("rm", "-rf"), ("invariant",), ("invariant", "session"),
                                      ("invariant", "session", "reap")])
    def test_and_no_other_is_one(self, argv):
        assert step_key(argv) is None

    def test_what_takes_something_away_is_what_todays_page_says_does(self):
        assert sheets.DESTRUCTIVE == {k for k, w in panel._STEPS.items() if w.destructive}
        assert sheets.ENDS == {k for k, w in panel._STEPS.items() if w.ends}


class TestTheLineToCopy:
    def test_its_variables_lead_and_are_quoted(self):
        assert copy_line(["invariant", "x y"], {"B": "1", "A": "b c"}) == (
            "A='b c' B=1 invariant 'x y'")
        assert copy_line(["invariant"], None) == "invariant"

    def test_one_with_a_hidden_value_says_that_it_does_not_run(self):
        assert copy_line(["invariant"], {"A": "***", "B": "1"}, ["A", "C"]) == (
            "# Not runnable as shown, A masked: A='***' B=1 invariant")


class TestACommand:
    def test_whole(self):
        found = command(ROW, CLOSE, "run", "/w/billing", {"A": "1", "B": "***"}, "cd /w", ["B"])
        assert found == Command(
            f"# Not runnable as shown, B masked: A=1 B='***' {' '.join(CLOSE)}", "main",
            "/w/billing",
            ("A=1", "B=***  (masked; the session's recorded value is used when it runs)"),
            None, ("Window h1 · process 4100",), True, True)

    @pytest.mark.parametrize("cwd, there", [
        ("/w/billing-s1/", "worktree"), ("/w/billing", "main"), ("/w/origin", "main"),
        ("/elsewhere", "other"), ("", "other"), (None, "other")])
    def test_where_it_runs(self, cwd, there):
        assert command(ROW, ["invariant", "doctor"], "run", cwd, None, None).where == there
        assert sheets.where({}, cwd) == "other"

    def test_what_goes_is_named_as_far_as_it_is_there(self):
        teardown = ["invariant", "session", "teardown"]
        assert command(ROW, teardown, "run", None, None, None).names == (
            "Folder billing-s1", "Branch session/s1")
        assert command({"branch": "b"}, teardown, "run", None, None, None).names == ("Branch b",)
        assert command({}, CLOSE, "run", None, None, None).names == ()
        assert command({"hosts": [{}]}, CLOSE, "run", None, None, None).names == (
            "Window  · process None",)

    def test_what_takes_nothing_away_names_nothing(self):
        found = command(ROW, ["invariant", "session", "merge"], "run", None, None, None)
        assert (found.names, found.ends, found.destructive) == ((), False, False)

    def test_only_one_that_opens_a_terminal_has_its_line(self):
        argv = ["invariant", "session", "resume"]
        assert command(ROW, argv, "terminal", None, None, "cd /w").launch == "cd /w"
        assert command(ROW, argv, "run", None, None, "cd /w").launch is None


class TestWhatAnEndedCommandSaid:
    @pytest.mark.parametrize("given, said", [
        ((3, "it moved", "x", True), "invariant said: it moved"),
        ((3, "discovery for 'commands.test' produced nothing", None, True),
         ("invariant could not get a value for commands.test: its discovery found none, or could "
          "not choose between several.")),
        ((3, 'discovery for "a" timed out after 5 s', None, True),
         "invariant ran out of time finding a value for a."),
        ((2, None, "2 failed", True), "Failed, exit 2. 2 failed"),
        ((None, None, "OSError: no", True), "Failed. OSError: no"),
        ((1, None, None, False), "Failed, exit 1. It printed nothing."),
        ((1, None, None, True), "Failed, exit 1. See the full output.")])
    def test_why_it_failed(self, given, said):
        assert reason(*given) == said

    def test_what_a_close_did_and_nothing_of_any_other(self):
        assert outcome(CLOSE, True, "It closed.") == "It closed."
        assert outcome(CLOSE, False, "It closed.") == "" == outcome(CLOSE, True, None)
        assert outcome(["invariant", "session", "merge"], True, "merged") == ""


# -- who asks it -------------------------------------------------------------------------------------


def _imported(module) -> set[str]:
    """What a module of the oracle imports beside it."""
    return {alias.name if node.module is None else node.module
            for node in ast.walk(ast.parse(inspect.getsource(module)))
            if isinstance(node, ast.ImportFrom) and node.level == 1 for alias in node.names}


def test_it_knows_the_commands_and_no_page():
    assert _imported(sheets) == {"recommend"}


@pytest.mark.parametrize("module", [stepwords, deedwords, signing])
def test_the_app_asks_nothing_of_todays_page_for_it(module):
    assert "panel" not in _imported(module)


@pytest.mark.parametrize("task, named", [
    ({"name": None}, "A task with no title"),
    ({"name": None, "pipeline": {"task": "Mend the roof. Now."}}, "Mend the roof"),
    ({"name": "round-the-sums-s1"}, "Round the sums")])
def test_what_goes_is_called_as_its_task_is_everywhere_else(task, named):
    """And no more "Unnamed session", which today's page goes on saying."""
    argv = ("invariant", "session", "teardown", "--id", "s1")
    row = {**ROW, "session_id": "s1", **task}
    sheet = stepwords.WORDING.step(row, "Billing", argv, "run", "/w/billing", {}, None)
    assert sheet["deletes"] == [f"The folder of “{named}”", f"The branch of “{named}”"]
    assert named in (reads.NO_TITLE, reads.called(row["name"], "s1",
                                                  (row.get("pipeline") or {}).get("task")))
    if named == reads.NO_TITLE:
        old = panel.confirm_words(row, "Billing", argv, "run", "/w/billing", {}, None)
        assert old["deletes"][0] == "The folder of Unnamed session"


@pytest.mark.parametrize("own, todays", [
    (signing.SIGNING_HTTP, "signing_http"), (signing.REGISTER_LINE, "signing_register_line")])
def test_the_words_of_signing_are_todays_until_that_page_goes(own, todays):
    assert own == panel.WORDS[todays]
