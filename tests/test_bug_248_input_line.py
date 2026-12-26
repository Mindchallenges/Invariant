"""BUG_248: a message from the page reaches a window with a name, and one that shows a
suggestion, and still none where somebody typed or a dialog stands (DEC_ADR_029_B248).

The page's own path is built by the composition root; only the tmux program is replaced. The
styled screens are Claude Code 2.1.358's (``fixtures/claude_screens_styled``), each captured
twice from one window, with its styles (``.ansi``) and without (``.txt``).
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from test_bug_198_repro import SCREENS, screen
from test_host_claude_code_line import DIALOGS

from invariant.cli import main as cli_main
from invariant.hosts import claude_code_talk as talk
from invariant.hosts import tmux
from invariant.hosts.claude_code_line import input_line
from invariant.hosts.claude_code_talk import Look, Unreadable

STYLED = Path(__file__).parent / "fixtures" / "claude_screens_styled"
HOST = SimpleNamespace(host_id="h", tty="ttys012")
PANES = "/dev/ttys012\tinvariant-work\t%7\t0\n"
RULE = "─" * 60
NAMED = "─" * 50 + " LAB-ONE ─"
#: Dialogs of 2.1.358 with the window's input line under them, a draft in it.
OVER_A_DRAFT = ("question-line-typed", "question-over-line", "permission-over-line")
DRAFTS = ("draft-coloured", "draft-one-letter", "draft-with-hint")
SUGGESTED = ("suggested", "suggested-away")


def styled(name: str) -> str:
    return (STYLED / f"{name}.ansi").read_text(encoding="utf-8")


def plain(name: str) -> str:
    return (STYLED / f"{name}.txt").read_text(encoding="utf-8")


def drawn(line: str, over: str = "⏺ Done.", rule: str = NAMED) -> str:
    return f"{over}\n\n{rule}\n{line}\n{RULE}\n  ⏸ manual mode on\n"


def pane(shows: str, with_styles: str | None = None) -> tuple[tmux.TmuxPanes, list[list[str]]]:
    """The panes of a tmux whose one window shows this, and each call it got."""
    calls: list[list[str]] = []

    def run(argv, **_):
        calls.append(argv[1:])
        out = PANES
        if argv[1] == "capture-pane":
            out = with_styles if "-e" in argv and with_styles is not None else shows
        return subprocess.CompletedProcess(argv, 0, out, "")

    return tmux.TmuxPanes(tmux.Tmux(run=run, which=lambda name: "/opt/bin/tmux")), calls


def looked(shows: str, with_styles: str | None = None) -> Look | Unreadable:
    """What the page's own look at that window says."""
    page = cli_main._real_oracle_talk()
    page._reader.panes = pane(shows, with_styles)[0]
    return page.quiet(HOST)


# -- the two causes ------------------------------------------------------------------------


def test_BUG_248_a_window_with_a_name_and_an_empty_input_line_can_be_typed_into():
    look = looked(screen("named-idle"))
    assert isinstance(look, Look) and (look.empty, look.shows) == (True, "input")


@pytest.mark.parametrize("name", SUGGESTED)
def test_BUG_248_a_suggestion_nobody_typed_leaves_the_input_line_empty(name):
    look = looked(plain(name), styled(name))
    assert isinstance(look, Look) and look.empty is True


# -- what somebody typed stays ---------------------------------------------------------------


@pytest.mark.parametrize("name", DRAFTS)
def test_a_draft_is_never_empty_whatever_its_colours(name):
    look = looked(plain(name), styled(name))
    assert isinstance(look, Look) and look.empty is False
    assert talk.as_typed(styled(name)) == plain(name)


@pytest.mark.parametrize("line", [
    "\x1b[38;2;2;2;2mmy draft\x1b[0m", "\x1b[48;2;1;2;3mmy draft\x1b[0m",
    "\x1b[38;5;2mmy draft\x1b[0m", "\x1b[58;5;2mmy draft\x1b[0m",
    "\x1b[38:2::1:2:3mmy draft\x1b[0m", "\x1b[38:5:2mmy draft\x1b[0m",
    "\x1b[4:2mmy draft\x1b[0m", "\x1b[2;22mmy draft\x1b[0m", "\x1b[2;0mmy draft",
    "\x1b[2m\x1b[mmy draft", "\x1b[>4;2mmy draft", "my draft\x1b[2m and more\x1b[0m",
    "\x1b[2mand \x1b[0mmy draft", "\x1b[7mm\x1b[0my\x1b[2m draft\x1b[0m",
    "\x1b[7mmy\x1b[0;2m draft\x1b[0m", "\x1b[7mm\x1b[0m", "\x1b[7mm\x1b[27;2m \x1b[0m",
    "\x1b[2m1. my draft\x1b[0m",
])
def test_doubt_about_what_was_typed_counts_as_typed(line):
    shown = talk.as_typed(drawn(f"❯\xa0{line}"))
    assert talk.input_box(shown)[1] is False
    assert talk.as_known(shown).splitlines()[3].startswith(("❯ m", "❯ and my", "❯ 1. my"))


@pytest.mark.parametrize("line", [
    "\x1b[2mgo on\x1b[0m", "\x1b[7mg\x1b[0;2mo on\x1b[0m", "\x1b[7mg\x1b[27;2mo on\x1b[0m",
    "\x1b[38;2;9;9;9;2mgo on\x1b[0m", "\x1b[38;5;9;2mgo on\x1b[0m", "\x1b[02mgo on\x1b[0m", "",
])
def test_a_line_that_is_faint_throughout_was_typed_by_nobody(line):
    assert talk.as_typed(drawn(f"❯\xa0{line}")).splitlines()[3] == "❯\xa0"


def test_a_faint_line_inside_the_older_box_is_left_out_too():
    shown = talk.as_typed("╭────────────╮\n│ > \x1b[2mgo on\x1b[0m    │\n╰────────────╯\n")
    assert talk.input_box(shown)[1] is True


def test_a_style_that_began_on_an_earlier_line_is_still_on():
    assert talk.input_box(talk.as_typed(drawn("❯\xa0go on", over="\x1b[2m⏺ Done.")))[1] is True
    ends = drawn("\x1b[22m❯\xa0go on", over="\x1b[2m⏺ Done.")
    assert talk.input_box(talk.as_typed(ends))[1] is False


# -- every other row is the plain capture's ----------------------------------------------------


@pytest.mark.parametrize("name", SUGGESTED)
def test_only_the_input_line_differs_from_the_plain_capture(name):
    was, now = plain(name).splitlines(), talk.as_typed(styled(name)).splitlines()
    assert [(a, b) for a, b in zip(was, now, strict=True) if a != b] == [
        ("❯\xa0run the tests", "❯\xa0")]


@pytest.mark.parametrize("rows", [
    "  Which one?\n\x1b[1m❯ 1. Wide\x1b[0m \x1b[2muses it all\x1b[0m\n  2. Narrow",
    f"{RULE}\n❯ \x1b[2m1. Type something.\x1b[0m\n{RULE}",
    f"{RULE}\n❯ \x1b[2mone\x1b[0m\n  \x1b[2mtwo\x1b[0m\n{RULE}",
    "❯ \x1b[2ma line with no box\x1b[0m",
])
def test_faint_words_in_a_menu_or_over_several_lines_stay(rows):
    bare = rows
    for style in ("\x1b[0m", "\x1b[1m", "\x1b[2m"):
        bare = bare.replace(style, "")
    assert talk.as_typed(rows) == bare


def test_what_is_no_style_is_left_out_as_in_a_plain_capture():
    link = "\x1b]8;id=1;https://example.org\x1b\\here\x1b]8;;\x1b\\ \x1b]8;;x\x07 now"
    assert talk.as_typed(f"see {link}\x1b(B \x0eq\x0f\x1b[2K   \nend\n") == "see here  now q\nend\n"


# -- where a dialog may stand --------------------------------------------------------------------


@pytest.mark.parametrize("name", OVER_A_DRAFT)
def test_a_dialog_over_the_line_of_a_window_with_a_name_is_not_read_as_no_dialog(name):
    assert isinstance(looked(screen(name)), Unreadable)
    assert talk.asks_nothing(screen(name)) is False


def test_of_every_recorded_screen_none_with_a_dialog_can_be_typed_into():
    looks = {p.stem: looked(screen(p.stem)) for p in SCREENS.glob("*.txt")}
    refused = {name for name, look in looks.items() if isinstance(look, Unreadable)}
    holding = {name for name, look in looks.items() if isinstance(look, Look) and not look.empty}
    assert refused == DIALOGS | {"shell-mode"}
    assert holding == {"line-typed", "busy-line-typed", "busy-line-queued"}


@pytest.mark.parametrize("rule", [NAMED, RULE])
@pytest.mark.parametrize("edge", [RULE, "━" * 60, "═" * 60, "╌" * 61, "▔" * 60])
def test_an_edge_across_the_window_above_an_empty_line_is_a_dialogs(rule, edge):
    assert isinstance(looked(drawn("❯\xa0", f"{edge}\n Allow?\n Yes", rule)), Unreadable)


@pytest.mark.parametrize("line", ["─" * 59, "  " + "─" * 60, "┌" + "─" * 60 + "┐", "a ─── b"])
def test_a_line_of_the_conversation_is_no_edge(line):
    assert looked(drawn("❯\xa0", line)).empty is True


def test_the_health_check_still_sees_a_suggestion_as_text():
    """Its reader stays plain, so nothing of what BUG_198 refuses is let through."""
    guard = cli_main._real_chain_typer().__self__
    guard.reader.panes, calls = pane(plain("suggested"), styled("suggested"))
    assert input_line(guard.reader.read("ttys012")[1]).holds == "runthetests"
    assert calls[-1] == ["capture-pane", "-p", "-t", "%7"]


# -- the reader knows no Claude --------------------------------------------------------------------


def test_the_reader_captures_with_the_styles_only_for_a_function_it_was_handed():
    panes, calls = pane("plain", "\x1b[2mstyled")
    assert tmux.TmuxReader(panes=panes).read("ttys012") == ("contents", "plain")
    assert tmux.TmuxReader(panes=panes, styled=str.upper).read("ttys012") == (
        "contents", "\x1b[2MSTYLED")
    assert [c for c in calls if c[0] == "capture-pane"] == [
        ["capture-pane", "-p", "-t", "%7"], ["capture-pane", "-e", "-p", "-t", "%7"]]


def test_a_styled_capture_tmux_refuses_is_failed():
    panes = pane("")[0]
    panes.find = lambda tty: tmux.Pane("ttys012", "invariant-work", "%7", False)
    panes.tmux.run = lambda argv, **_: subprocess.CompletedProcess(argv, 1, "", "no such pane")
    assert tmux.TmuxReader(panes=panes, styled=str.upper).read("ttys012") == (
        "failed", "no such pane")
