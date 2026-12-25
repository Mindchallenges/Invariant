"""BUG_198 beside its proof: whatever stands in the window, the oracle types only into an
empty input line it has seen, and says so where it types nothing.

The window, its watcher and its tmux are ``test_bug_198_repro``'s. The screens are the ones
Claude Code 2.1.358 drew (``fixtures/claude_screens``). Where the hooks said nothing of a
dialog, or the dialog opens after the scan, only the screen can tell.
"""

from __future__ import annotations

import pytest
from test_bug_198_repro import (
    NOW,
    PANE,
    Window,
    _expect,
    _opens_a_dialog,
    screen,
    window,  # noqa: F401 - the fixture
)
from test_oracle_scan import HOUR

from invariant.cli import main as cli_main
from invariant.hosts import tmux
from invariant.oracle import chain

ASKS = {"tool_name": "Bash", "tool_input": {"command": "touch made-by-lab"}}


def _said(window: Window) -> list[str]:  # noqa: F811
    return [sent.message for sent in window.notifier.sent if "health check" in sent.message]


def _shows(window: Window, *screens: tmux.Ran | str) -> None:  # noqa: F811
    """What the window shows at each look, the last one from then on."""
    left = [one if isinstance(one, tmux.Ran) else tmux.Ran(0, one, "") for one in screens]
    window.shows = lambda: left.pop(0) if len(left) > 1 else left[0]


def test_nothing_is_typed_into_an_open_permission_prompt(window):  # noqa: F811
    window.hook("notification", notification_type="permission_prompt",
                message="Claude needs your permission", **ASKS)
    window.process.status = "waiting"
    _shows(window, screen("permission"))

    row = window.tick(NOW)

    _expect(row["turn_state"] == "waiting", f"the scan shows the prompt: {row}")
    assert window.sent == []


@pytest.mark.parametrize("shown", [
    "question", "questions", "questions-boxes", "questions-review", "permission", "help",
    "permission-write", "menu-model", "question-line-typed"])
def test_a_dialog_the_scan_did_not_see_is_not_typed_into_and_the_user_is_told(
        window, shown):  # noqa: F811
    """No hook spoke of it, or it opened after the scan: the look before typing finds it."""
    _shows(window, screen(shown))

    row = window.tick(NOW)

    _expect(row["turn_state"] == "busy", f"the scan shows no dialog: {row}")
    assert window.sent == []
    assert len(_said(window)) == 1 and "nothing was typed" in _said(window)[0]


@pytest.mark.parametrize("shown", [
    tmux.Ran(1, "", "can't find pane: %7"), tmux.Ran(124, "", "tmux did not answer"),
    "", "a screen\nno build of invariant knows\n", "$ ls\nnotes.txt\n$ "])
def test_a_screen_that_cannot_be_read_or_is_not_known_is_not_typed_into(
        window, shown):  # noqa: F811
    _shows(window, shown)

    window.tick(NOW)

    assert window.sent == []
    assert len(_said(window)) == 1


@pytest.mark.parametrize("shown", [
    "line-typed", "busy-line-typed", "busy-line-queued", "shell-mode",
    "question-over-line", "permission-over-line"])
def test_text_somebody_left_in_the_input_line_is_not_added_to(window, shown):  # noqa: F811
    _shows(window, screen(shown))

    window.tick(NOW)

    assert window.sent == []
    assert len(_said(window)) == 1


@pytest.mark.parametrize("opened", [
    "question", "question-line-typed", "question-over-line", "questions-line-ticked",
    "permission", "permission-over-line"])
def test_a_dialog_that_opens_while_the_line_is_typed_gets_no_return(window, opened):  # noqa: F811
    """The text went out and the dialog came up under it: no Return is sent, and the user is
    told that the line may stand there."""
    _shows(window, screen("busy"), screen(opened))

    window.tick(NOW)

    assert window.sent == [chain.HEALTH_LINE]
    assert len(_said(window)) == 1 and "was not sent" in _said(window)[0]


@pytest.mark.parametrize("before, after", [
    ("idle", "line-typed"), ("busy", "busy-line-typed"), ("long-idle", "line-typed"),
    ("long-busy", "busy-line-typed"), ("status-idle", "line-typed"),
    ("background-shell", "line-typed"), ("background-agent", "line-typed")])
def test_an_empty_input_line_is_typed_into_idle_or_at_work(window, before, after):  # noqa: F811
    _shows(window, screen(before), screen(after))

    window.tick(NOW)

    assert window.sent == [chain.HEALTH_LINE, "Enter"] and _said(window) == []


@pytest.mark.parametrize("dialog", [
    "╭────────╮\n│ Allow? │\n╰────────╯", "❯ 1. Yes\n  2. No", f"── Allow? {'─' * 80}\n  Yes",
    f"{'═' * 90}\n Allow?", "Allow this? (y/n)"])
def test_a_dialog_no_build_knows_above_an_empty_input_line_is_not_typed_into(
        window, dialog):  # noqa: F811
    above, line, under = screen("idle").rpartition("\n" + "─" * 90 + "\n❯\xa0\n")
    _shows(window, f"{above}\n{dialog}\n{line}{under}")

    window.tick(NOW)

    assert window.sent == []
    assert len(_said(window)) == 1 and "nothing was typed" in _said(window)[0]


@pytest.mark.parametrize("under", ["  Allow? (y/n)\n", "  ❯ Yes\n    No\n"])
def test_a_dialog_under_the_empty_input_line_is_not_typed_into(window, under):  # noqa: F811
    _shows(window, screen("idle").rstrip("\n") + "\n" + under)

    window.tick(NOW)

    assert window.sent == [] and len(_said(window)) == 1


def test_a_window_that_moved_between_the_look_and_the_text_gets_no_text(window):  # noqa: F811
    window.moved = True

    window.tick(NOW)

    assert window.sent == []
    assert len(_said(window)) == 1 and "nothing was typed" in _said(window)[0]


def _rows_say(window: Window, **changed):  # noqa: F811
    """The scan right before the typing finds the window as it was, but for ``changed``."""
    def afresh() -> dict:
        window.afresh = None
        project = window._look(window.watcher.index.list()[0].key)
        window.afresh = afresh
        return {**project, "rows": [{**row, **changed} for row in project["rows"]]}

    window.afresh = afresh


@pytest.mark.parametrize("changed", [{"turn_state": "waiting"}, {"asks": 1}])
def test_a_wait_the_hooks_noted_after_the_scan_holds_the_line_back_whatever_is_shown(
        window, changed):  # noqa: F811
    """A second sign beside the screen: a hook notes a question before its dialog is drawn."""
    _rows_say(window, **changed)

    window.tick(NOW)
    assert window.sent == [] and _said(window) == []
    window.afresh = None
    window.tick(NOW + HOUR)
    assert window.sent == [], "its hours began anew"
    window.tick(NOW + 5 * HOUR)
    assert window.sent == [chain.HEALTH_LINE, "Enter"]


@pytest.mark.parametrize("found", [
    lambda: None, lambda: {"rows": []}, lambda: (_ for _ in ()).throw(OSError("unreadable"))],
    ids=["unread", "gone", "fails"])
def test_a_window_that_cannot_be_looked_up_again_is_not_typed_into(window, found):  # noqa: F811
    window.afresh = found

    window.tick(NOW)

    assert window.sent == []
    assert len(_said(window)) == 1 and "nothing was typed" in _said(window)[0]


def test_the_notice_says_when_the_session_was_last_active(window):  # noqa: F811
    _shows(window, screen("question"))

    window.tick(NOW)

    assert "its last activity was 20" in _said(window)[0]


def test_a_dialog_the_scan_saw_starts_the_hours_anew_and_is_said_once_by_its_own_alert(
        window):  # noqa: F811
    _opens_a_dialog(window)
    window.tick(NOW)
    window.hook("post-tool-use", tool_name="AskUserQuestion", tool_use_id="toolu_198",
                tool_input={}, tool_response={"answers": {}})
    window.process.status = "busy"

    window.tick(NOW + HOUR)
    assert window.sent == [] and _said(window) == []
    window.tick(NOW + 5 * HOUR)
    assert window.sent == [chain.HEALTH_LINE, "Enter"]


@pytest.mark.parametrize("outcome", ["needs-user", "stuck", "blocked"])
def test_a_session_that_said_it_waits_without_being_asked_is_not_asked(
        window, outcome):  # noqa: F811
    window.reports(outcome)
    window.hook("stop")
    window.process.status = "idle"

    window.tick(NOW)
    assert window.sent == []


def test_a_session_that_goes_on_is_asked_again_after_its_hours(window):  # noqa: F811
    window.reports("needs-user")
    window.tick(NOW)
    window.reports("working")

    window.tick(NOW + HOUR)
    assert window.sent == []
    window.tick(NOW + 5 * HOUR)
    assert window.sent == [chain.HEALTH_LINE, "Enter"]


@pytest.mark.parametrize("line", [
    "The queue has Q12 BUG_198. Run invariant session next.",
    "There is news about the changes between this task and the ones beside it: P1."])
def test_every_line_of_the_oracles_own_is_held_back_by_the_same_look(
        window, line):  # noqa: F811
    """The waiting window's line and the one about shared files go through the same typer."""
    _expect(PANE.startswith("/dev/ttys004"), "the pane is the window's")
    _shows(window, screen("question"))

    code, why = cli_main._chain_typer()("ttys004", line)

    assert code != "typed" and why and window.sent == []
