"""``hosts/claude_code_line``: a line of the oracle's own goes only into an empty input line
it has seen (DEC_ADR_038_B198), and what the two typers behind it do for that.

The screens are Claude Code 2.1.358's own (``fixtures/claude_screens``)."""

from __future__ import annotations

import pytest
from test_bug_198_repro import SCREENS, screen

from invariant.cli import main as cli_main
from invariant.hosts import claude_code_launch as launch
from invariant.hosts import claude_code_line as line_of
from invariant.hosts import tmux
from invariant.hosts.claude_code_line import LineTyper, input_line

LINE = ("Health check from the oracle: are you still making progress, and are all running tasks "
        "working? Reply with invariant session report --outcome working|stuck --note "
        "'<one line>'.")
PACKED = "".join(LINE.split())
RULE = "─" * 90
#: Ordinary windows at rest and at work, with all that a conversation holds: tables, boxes,
#: numbered lists, a question in words, earlier prompts.
EMPTY = {"idle", "busy", "long-idle", "long-busy", "background-shell", "background-agent",
         "status-idle", "status-busy", "effort-high"}
HOLDING = {"line-typed": PACKED, "busy-line-typed": PACKED,
           "busy-line-queued": "Pressuptoeditqueuedmessages"}
#: Three of these have an input line, with a dialog above it that waits for it to be emptied.
DIALOGS = {"question", "question-line-typed", "question-over-line", "questions",
           "questions-boxes", "questions-line-ticked", "questions-review", "permission",
           "permission-over-line", "permission-write", "menu-model"}
#: No dialog, and refused all the same: nothing on them says that Claude is at rest or at work.
ORDINARY = {"named-idle", "cleared", "compacted", "help", "shell-mode"}
REFUSED = DIALOGS | ORDINARY
DONE = "✻ Worked for 3s · done 1:06 AM"
MODE = "  ⏸ manual mode on · ? for shortcuts"


#: The list of background agents under the mode.
MAIN = "  ⏺ main"
AGENT = "  ◯ general-purpose  Look around                    4s · ↑ 1 tokens"


def drawn(above: str = DONE, line: str = "❯\xa0", under: str = MODE) -> str:
    return f"❯ go on\n\n⏺ Done.\n\n{above}\n\n{RULE}\n{line}\n{RULE}\n{under}\n"


# -- what a screen proves ------------------------------------------------------------------


def test_every_recorded_screen_is_said_here():
    assert {p.stem for p in SCREENS.glob("*.txt")} == EMPTY | set(HOLDING) | REFUSED


@pytest.mark.parametrize("name", sorted(EMPTY))
def test_the_empty_input_line_of_an_ordinary_window_is_found_with_its_row(name):
    seen = input_line(screen(name))
    assert seen is not None and seen.holds == ""
    assert screen(name).splitlines()[seen.row] == "❯\xa0"


@pytest.mark.parametrize("name", sorted(HOLDING))
def test_what_stands_in_the_input_line_is_read_over_its_lines(name):
    assert input_line(screen(name)).holds == HOLDING[name]


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_what_does_not_say_that_claude_is_at_rest_or_at_work_proves_nothing(name):
    assert input_line(screen(name)) is None


#: Dialogs no build has drawn, each above an empty input line or under it.
UNKNOWN = {
    "a round box": "╭────────╮\n│ Allow? │\n╰────────╯",
    "a square box": "┌────────┐\n│ Allow? │\n└────────┘",
    "choices with no edge": "❯ 1. Yes\n  2. No",
    "indented choices": "  ❯ Yes\n    No",
    "an edge that starts with a title": f"── Allow? {'─' * 80}\n  Yes\n  No",
    "a double edge": f"{'═' * 90}\n Allow?",
    "a whole edge": f"{RULE}\n Allow?",
    "a shaded edge": f"{'▔' * 90}\n Allow?",
    "words alone": "Allow this? (y/n)",
    "what a held back dialog says": "  Send or clear your message to answer · ctrl+s to stash",
}


@pytest.mark.parametrize("dialog", UNKNOWN.values(), ids=UNKNOWN)
def test_a_dialog_nobody_knows_above_an_empty_input_line_proves_nothing(dialog):
    assert input_line(drawn(f"{DONE}\n\n{dialog}")) is None
    assert input_line(drawn(dialog)) is None
    assert input_line(drawn(f"{DONE}\n{dialog}")) is None, "right under Claude's own line"


@pytest.mark.parametrize("under", [
    "Allow? (y/n)", f"{MODE}\n  Allow? (y/n)", f"  Allow? (y/n)\n{MODE}", "", "  ❯ Yes\n    No",
    f"{MODE}\n  1. Yes\n  2. No", f"{MODE}\n{RULE}", "  ⏸ Allow this on main? (y/n)",
    "  a status line of somebody else's\n" + MODE])
def test_anything_under_the_input_line_but_claudes_own_lines_proves_nothing(under):
    assert input_line(drawn(under=under)) is None


@pytest.mark.parametrize("under", [
    "  ⏸ waiting on you · y to allow, n to deny", "  ⏸ waiting on your approval (y/n)",
    "  ⏸ manual mode on · enter to approve · esc to reject", "  ⏸ manual mode on (y/n)",
    f"{MODE} · ↓ to manage\n  ◯ Allow once\n  ◯ Deny",
    f"{MODE} · ↓ to manage\n  ⏺ Yes, run it\n  ◯ No",
    f"{MODE} · ↓ to manage\n  ⏺ Permission needed: y to allow, n to deny",
    f"{MODE} · ↓ to manage\n{AGENT}", f"{MODE} · ↓ to manage\n{MAIN}\n  ◯ Deny",
    f"{MODE}\n{MAIN}\n{AGENT}"])
def test_a_prompt_drawn_like_the_mode_or_like_the_agents_proves_nothing(under):
    assert input_line(drawn(under=under)) is None


@pytest.mark.parametrize("own", [DONE, "✽ Mustering…"])
@pytest.mark.parametrize("prompt", [
    "  ⎿  Allow Bash(rm -rf build)? (y/n)", "  ⎿  Tip: Allow Bash(rm -rf build)? (y/n)",
    "       Allow this", "     ╭────────╮\n     │ Allow? │\n     ╰────────╯", "     > Yes\n       No",
    "     ● Yes\n     ○ No", "     a) Yes\n     b) No",
    "  ⎿  Tip: Use /theme to change the color theme\n     ● Yes\n     ○ No",
    f"{' ' * 60}Allow it · /effort", f"{' ' * 60}y allow · /effort"])
def test_a_prompt_right_under_claudes_own_line_proves_nothing(own, prompt):
    assert input_line(drawn(f"{own}\n{prompt}")) is None


@pytest.mark.parametrize("above", [
    DONE, "✻ Cogitated for 12m 3s · done 2:31 AM · 1 shell still running",
    "✻ Waiting for 2 background agents to finish", "✽ Mustering…",
    "✶ Moonwalking… (4s · ↓ 140 tokens)", "· Fixing the tests… (2m 3s · ↑ 1.2k tokens)",
    f"{DONE}\n\n{' ' * 70}● high · /effort", f"{DONE}\n\n{' ' * 69}◉ xhigh · /effort",
    "✢ Billowing…\n  ⎿  Tip: Use /theme to change the color theme",
    f"{DONE}\n\n{' ' * 70}◐ medium · /effort", f"{DONE}\n{' ' * 60}ctrl+y to paste deleted text"])
@pytest.mark.parametrize("under", [
    MODE, "  ⏵⏵ auto mode on (shift+tab to cycle) · esc to interrupt",
    "  ⏵⏵ accept edits on (shift+tab to cycle)", f"  week 41% · 5h 12%\n{MODE}",
    f"  usage ?\n{MODE}", "  ⏸ manual mode on · 1 shell · ↓ to manage", "  ⏸ manual mode on",
    f"{MODE} · ↓ to manage\n{MAIN}\n{AGENT}\n{AGENT}"])
def test_claudes_own_lines_are_known_at_rest_and_at_work(above, under):
    assert input_line(drawn(above, under=under)).holds == ""


@pytest.mark.parametrize("shown", ["", "\n\n", "$ ls\n$ ", "> no rules\n", f"{DONE}\n{RULE}\n❯ \n"])
def test_a_screen_without_the_input_line_proves_nothing(shown):
    assert input_line(shown) is None


def test_a_hint_that_claude_wrote_into_the_line_is_not_empty():
    assert input_line(drawn(line='❯\xa0Try "fix lint errors"')).holds == 'Try"fixlinterrors"'


def test_a_dialog_above_claudes_own_line_is_found_only_by_an_edge_across_the_window():
    """The limit, as DEC_ADR_038_B198 names it: what stands above Claude's own line is taken
    for the conversation unless a line crosses the whole window there."""
    assert input_line(drawn(f"{RULE}\n Allow?\n\n✽ Mustering…")) is None
    assert input_line(drawn("  ❯ Yes\n    No\n\n✽ Mustering…")).holds == ""


@pytest.mark.parametrize("above, under", [
    ("✽ Allow this (y to allow)…", MODE),
    ("✽ Mustering…\n  ⎿  Tip: Press y to allow", MODE),
    (DONE, f"{MODE} · ↓ to manage\n{MAIN}\n  ◯ allow  Press y to allow   4s · ↑ 1 tokens")])
def test_what_is_worded_as_claudes_own_lines_is_taken_for_them(above, under):
    """The rest of the limit DEC_ADR_038_B198 names: only its form is known, not its words."""
    assert input_line(drawn(above, under=under)).holds == ""


# -- the two looks -------------------------------------------------------------------------


class Reader:
    """Shows one screen after the other, the last one from then on."""

    def __init__(self, *shown) -> None:
        self.shown = [one if isinstance(one, tuple) else ("contents", one) for one in shown]

    def read(self, tty):
        return self.shown.pop(0) if len(self.shown) > 1 else self.shown[0]


class Hands:
    def __init__(self, code="drafted", detail="") -> None:
        self.answer, self.returned, self.did = (code, detail), ("typed", ""), []

    def draft(self, tty, line, row):
        self.did.append(("draft", tty, line, row))
        return self.answer

    def keys(self, tty, names):
        self.did.append(("keys", tty, names))
        return self.returned


def _types(hands, *shown):
    slept: list[float] = []
    said = LineTyper(hands, Reader(*shown), slept.append).type("ttys004", LINE)
    return said, [what[0] for what in hands.did], slept


@pytest.mark.parametrize("code, why", [
    ("no_tab", ""), ("no_claude", "zsh"), ("not_allowed", "-1743"), ("failed", "no server")])
def test_a_window_that_cannot_be_read_is_not_typed_into(code, why):
    (said, sentence), did, _ = _types(Hands(), (code, why))
    assert said == code and did == []
    assert why in sentence and "nothing was typed" in sentence


@pytest.mark.parametrize("name", sorted(REFUSED))
def test_a_dialog_is_not_typed_into(name):
    assert _types(Hands(), screen(name))[:2] == (line_of.NO_INPUT_LINE, [])


@pytest.mark.parametrize("name", sorted(HOLDING))
def test_a_draft_is_not_typed_into(name):
    assert _types(Hands(), screen(name))[:2] == (line_of.NOT_EMPTY, [])


def test_the_return_follows_once_the_line_stands_there():
    hands = Hands()
    said, did, slept = _types(hands, screen("busy"), screen("busy"), screen("busy-line-typed"))
    assert (said, did) == (("typed", ""), ["draft", "keys"])
    row = input_line(screen("busy")).row
    assert hands.did == [("draft", "ttys004", LINE, row), ("keys", "ttys004", [])]
    assert slept == [line_of.LOOK_STEP]


@pytest.mark.parametrize("then", [
    "question-line-typed", "question-over-line", "permission-over-line", "busy-line-queued"])
def test_no_return_follows_where_the_line_does_not_stand_alone(then):
    said, did, slept = _types(Hands(), screen("busy"), screen(then))
    assert (said, did) == (line_of.UNSENT, ["draft"])
    assert len(slept) == line_of.LOOKS


def test_no_return_follows_where_the_window_cannot_be_read_again():
    said, did, _ = _types(Hands(), screen("busy"), ("failed", "gone"))
    assert (said, did) == (line_of.UNSENT, ["draft"])


def test_a_typer_that_types_nothing_says_why():
    assert _types(Hands("no_draft", "why"), screen("idle"))[:2] == (("no_draft", "why"), ["draft"])


def test_a_window_that_moved_before_the_text_went_out_is_said():
    assert _types(Hands("changed"), screen("idle"))[:2] == (line_of.CHANGED, ["draft"])


def test_a_typing_that_failed_may_have_left_the_text_there_and_that_is_said():
    (code, why), did, _ = _types(Hands("failed", "tmux did not answer"), screen("idle"))
    assert (code, did) == ("failed", ["draft"])
    assert "tmux did not answer" in why and "may stand there" in why
    assert "nothing was typed" not in why


def test_a_return_that_failed_is_not_called_sent_nor_unsent():
    hands = Hands()
    hands.returned = ("failed", "tmux did not answer")
    (code, why), _, _ = _types(hands, screen("busy"), screen("busy-line-typed"))
    assert code == "failed" and "not known" in why and "tmux did not answer" in why


def test_what_is_said_of_a_line_that_is_not_empty_is_true_of_claudes_own_words_too():
    assert "not empty" in line_of.NOT_EMPTY[1] and "sent" not in line_of.NOT_EMPTY[1]


# -- the typers behind it ------------------------------------------------------------------


class Runs:
    def __init__(self, stdout="", returncode=0) -> None:
        self.stdout, self.returncode, self.stderr = stdout, returncode, ""
        self.calls: list[list[str]] = []

    def __call__(self, argv, **kwargs):
        self.calls.append(argv)
        return self


def _tmux_typer(fallback=None):
    runs = Runs("/dev/ttys012\tinvariant-x\t%7\t0\n/dev/ttys020\tinvariant-gone\t%8\t1\n")
    runner = tmux.Tmux(run=runs, which=lambda name: "/opt/bin/tmux", environ={})
    return tmux.TmuxTyper(fallback, tmux.TmuxPanes(runner), sleep=pytest.fail), runs


def _drafts(*answers):
    """What each tmux call after the listing answers, the last one from then on."""
    typer, runs = _tmux_typer()
    listing, left = runs.stdout, list(answers)

    def run(argv, **kwargs):
        runs.calls.append(argv)
        runs.stdout, runs.returncode, runs.stderr = (
            (listing, 0, "") if argv[1] == "list-panes" else left.pop(0))
        return runs

    typer.panes.tmux.run = run
    return typer, runs


def test_tmux_puts_the_text_down_in_one_call_and_only_while_the_line_stands_there_empty():
    typer, runs = _drafts(("drafted\n", 0, ""))
    assert typer.draft("ttys012", "run it;", 29) == ("drafted", "")
    assert len(runs.calls) == 2
    (_, *args) = runs.calls[1]
    assert args[:5] == ["set-buffer", "-b", tmux.DRAFT_BUFFER, "--", "run it\\;"]
    assert args[5:10] == [";", "if-shell", "-F", "-t", "%7"]
    where, put, leave = args[10:]
    assert "#{cursor_y},29" in where and f"#{{cursor_x}},{tmux.INPUT_COLUMN}" in where
    assert put.startswith("paste-buffer -p -d ") and "-t %7" in put and "drafted" in put
    assert "delete-buffer" in leave and "changed" in leave
    assert "Enter" not in " ".join(args)


@pytest.mark.parametrize("answer, said", [
    (("changed\n", 0, ""), ("changed", "")), (("", 1, "no pane\n"), ("failed", "no pane")),
    (("", 0, ""), ("failed", "tmux did not say whether it typed"))])
def test_tmux_says_what_became_of_the_text(answer, said):
    assert _drafts(answer)[0].draft("ttys012", LINE, 3) == said


def test_tmux_hands_another_tty_on_and_leaves_a_dead_pane_alone():
    behind = Hands("changed")
    typer, runs = _tmux_typer(behind)
    assert typer.draft("ttys004", LINE, 3) == ("changed", "")
    assert behind.did == [("draft", "ttys004", LINE, 3)]
    assert typer.draft("ttys020", LINE, 3) == ("no_claude", "invariant-gone")
    assert _tmux_typer()[0].draft("ttys004", LINE, 3) == ("no_tab", "")
    assert all(call[1] == "list-panes" for call in runs.calls)


def test_terminal_puts_no_text_down_since_it_sends_a_return_with_it():
    typer = launch.TerminalTyper(run=lambda *a, **k: pytest.fail(f"ran: {a}"))
    code, why = typer.draft("ttys004", LINE, 3)
    assert code == "no_draft" and "nothing was typed" in why


# -- the composition root ------------------------------------------------------------------


def test_every_line_of_the_oracles_own_goes_through_the_look():
    guard = cli_main._real_chain_typer().__self__
    assert isinstance(guard, LineTyper)
    assert isinstance(guard.typer, tmux.TmuxTyper)
    assert isinstance(guard.typer.fallback, launch.TerminalTyper)
    assert isinstance(guard.reader, tmux.TmuxReader)
    assert isinstance(guard.reader.fallback, launch.TerminalReader)
