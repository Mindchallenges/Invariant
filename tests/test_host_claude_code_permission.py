"""Claude Code's side of answering a permission prompt (ADR-029 increment 6).

``hosts/claude_code_talk`` reads the prompt Claude Code draws at the bottom of
the window's tab, ties it to the open tool call in the window's transcript,
names each choice by what it does, types the one chosen, and finds the
evidence the answer left (DEC_ADR_029_D47 to D53). The screens here are the
ones Claude Code 2.1.332 drew in a pseudo-terminal 120 columns wide on
2026-11-27; anything else must read as ``Unreadable`` (ruling 11).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from invariant.hosts import claude_code_talk as talk
from invariant.hosts.claude_code_talk import ClaudeCodeTalk, Unreadable

HOST = "2abd173c-1111-2222-3333-444455556666"
WIDTH = 120
RULE = "─" * WIDTH
DASHED = "╌" * WIDTH
BOX = f"{RULE}\n❯ \n{RULE}\n  ⏸ manual mode on\n"


def at(second: int) -> str:
    return f"2026-11-27T09:14:{second:02d}Z"


def epoch(second: int) -> float:
    from datetime import datetime

    return datetime.fromisoformat(at(second).replace("Z", "+00:00")).timestamp()


def you(text, second=0, **extra):
    return {"type": "user", "timestamp": at(second), "version": "2.1.332",
            "message": {"role": "user", "content": text}, **extra}


def call(tool="Bash", given=None, ident="toolu_b1", second=1, **extra):
    given = {"command": "python3 -c 'print(6*7)'", "description": "Print"} if given is None \
        else given
    return {"type": "assistant", "timestamp": at(second), "version": "2.1.332",
            "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": ident, "name": tool, "input": given}]}, **extra}


def result(ident="toolu_b1", second=3, rejected=False, **extra):
    content = ("The user doesn't want to proceed with this tool use. The tool use was "
               "rejected." if rejected else "42")
    return {"type": "user", "timestamp": at(second),
            "toolUseResult": "User rejected tool use" if rejected else {"stdout": "42"},
            "message": {"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": ident, "content": content,
                 "is_error": rejected}]}, **extra}


def write(path: Path, records, tail: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join((r if isinstance(r, str) else json.dumps(r)) + "\n" for r in records)
    path.write_text(body + tail, encoding="utf-8")
    return path


def bash_screen(command="python3 -c 'print(6*7)'", at_row=0, rule="python3 *",
                footer="Esc to cancel · Tab to amend"):
    rows = ["Yes", f"Yes, and don’t ask again for: {rule}",
            "Yes, and switch to auto mode · auto mode handles these prompts for you", "No"]
    drawn = "\n".join(f" {'❯' if n == at_row else ' '} {n + 1}. {label}"
                      for n, label in enumerate(rows))
    return (f"❯ Run it\n\n  Printing the result\n  ⎿  $ {command}\n\n\n{RULE}\n"
            f" Bash command\n Tip: auto mode handles these prompts for you — choose "
            f"\"switch to auto mode\" below\n Print the result of 6 times 7\n{DASHED}\n"
            f" {command}\n{DASHED}\n This command requires approval\n\n"
            f" Do you want to proceed?\n{drawn}\n\n {footer}\n")


#: The directory grant's long label, wrapped where the tab's width ran out.
FOLDER = ("/private/tmp/claude-501/-Users-mindchallenges-playground-invariant/92dd70ac-dc0c-"
          "457f-bd8e-d69fc71aef8a/scratchpad/measure/proj2")
WRAPPED = (f"{RULE}\n Bash command\n Create an empty file\n{DASHED}\n touch made.txt\n"
           f"{DASHED}\n Do you want to proceed?\n ❯ 1. Yes\n"
           "   2. Yes, and always allow access to /private/tmp/claude-501/-Users-mindchallenges-"
           "playground-invariant/92dd70ac-dc0c-\n"
           "      457f-bd8e-d69fc71aef8a/scratchpad/measure/proj2 from this project\n"
           "   3. Yes, and switch to auto mode · auto mode handles these prompts for you\n"
           "   4. No\n\n Esc to cancel · Tab to amend\n")

WRITE = (f"{RULE}\n Create file\n notes.txt\n{DASHED}\n  1 hello\n{DASHED}\n"
         " Do you want to create notes.txt?\n ❯ 1. Yes\n"
         "   2. Yes, and switch to accept edits (auto-approve file edits and common file "
         "commands) for this session (shift+tab)\n   3. No\n\n Esc to cancel · Tab to amend\n")

FETCH = (f"{RULE}\n Fetch · from the web-fetch agent\n Claude wants to fetch content from "
         f"example.com\n{DASHED}\n url: https://example.com/\n │ prompt: What is the title?\n"
         f"{DASHED}\n Do you want to allow Claude to fetch this content?\n ❯ 1. Yes\n"
         "   2. Yes, and don't ask again for example.com\n"
         "   3. No, and tell Claude what to do differently (esc)\n")


class TestThePromptOnTheTab:
    def test_the_bash_prompt_as_2_1_332_draws_it(self):
        seen = talk.permission_screen(bash_screen())
        assert seen.title == "Bash command"
        assert seen.question == "Do you want to proceed?"
        assert seen.labels == (
            "Yes", "Yes, and don’t ask again for: python3 *",
            "Yes, and switch to auto mode · auto mode handles these prompts for you", "No")
        assert seen.at == 0
        assert "python3 -c 'print(6*7)'" in seen.text

    def test_the_highlight_is_where_the_sign_is(self):
        assert talk.permission_screen(bash_screen(at_row=3)).at == 3

    def test_a_label_cut_by_the_width_is_joined_without_a_space(self):
        seen = talk.permission_screen(WRAPPED)
        assert seen.labels[1] == f"Yes, and always allow access to {FOLDER} from this project"

    def test_a_label_wrapped_at_a_space_keeps_one(self):
        long = "Yes, and don’t ask again for: " + "word " * 30
        cut = long.rstrip()[:100].rstrip()
        rest = long.rstrip()[len(cut):].strip()
        screen = bash_screen().replace(" ❯ 1. Yes\n", f" ❯ 1. Yes\n   9. {cut}\n      {rest}\n")
        assert talk.permission_screen(screen) is None
        screen = (f"{RULE}\n Bash command\n{DASHED}\n ls\n{DASHED}\n Do you want to proceed?\n"
                  f" ❯ 1. Yes\n   2. {cut}\n      {rest}\n   3. No\n")
        assert talk.permission_screen(screen).labels[1] == " ".join(long.split())

    def test_a_write_and_a_fetch_and_no_footer(self):
        write_seen = talk.permission_screen(WRITE)
        assert (write_seen.title, write_seen.question) == ("Create file",
                                                          "Do you want to create notes.txt?")
        fetch_seen = talk.permission_screen(FETCH)
        assert fetch_seen.labels[2] == "No, and tell Claude what to do differently (esc)"

    @pytest.mark.parametrize("screen", [
        "",
        BOX,
        bash_screen().replace(" Do you want to proceed?", " Shall I?"),
        bash_screen().replace(f"{DASHED}\n This", " This"),
        bash_screen().replace("   2. ", "   5. "),
        bash_screen().replace(" ❯ 1.", "   1."),
        bash_screen(at_row=1).replace(" ❯ 1.", "   1.").replace("   1.", " ❯ 1."),
        bash_screen().replace(RULE + "\n Bash", " Bash"),
        bash_screen() + "  some line under it\n",
        f"{RULE}\n Bash command\n{DASHED}\n ls\n{DASHED}\n Do you want to proceed?\n ❯ 1. Yes\n",
    ])
    def test_anything_else_is_no_prompt(self, screen):
        assert talk.permission_screen(screen) is None


class TestTheChoices:
    @pytest.mark.parametrize("label, kind, rule", [
        ("Yes", "once", None),
        ("Yes, and don’t ask again for: python3 *", "always", "python3 *"),
        ("Yes, and don't ask again for example.com", "always", "example.com"),
        ("Yes, and switch to auto mode · auto mode handles these prompts for you",
         "session", None),
        (("Yes, and switch to accept edits (auto-approve file edits and common file commands) "
          "for this session (shift+tab)"), "session", None),
        ("Yes, allow reading from /tmp/x during this session", "session", None),
        (f"Yes, and always allow access to {FOLDER} from this project", "session", None),
        ("No", "deny", None),
        ("No, and tell Claude what to do differently (esc)", "deny", None),
    ])
    def test_each_seen_on_2_1_332_is_named_by_what_it_does(self, label, kind, rule):
        found = talk.permission_choice(label)
        assert (found.label, found.kind, found.rule) == (label, kind, rule)

    @pytest.mark.parametrize("label", ["Yes please", "Maybe", "No, never", "",
                                       "Yes, and do something new"])
    def test_words_it_does_not_know_name_nothing(self, label):
        assert talk.permission_choice(label) is None

    def test_the_version_it_was_seen_on_is_named(self):
        assert talk.PERMISSION_SEEN_ON == "2.1.332"


def calls_of(*records, tmp_path):
    return talk.open_calls(write(tmp_path / "t.jsonl", list(records)))


class TestTheOpenCalls:
    def test_a_call_no_result_answers_is_open(self, tmp_path):
        found = calls_of(you("go"), call(), tmp_path=tmp_path)
        assert [(c.id, c.tool, c.version) for c in found] == [("toolu_b1", "Bash", "2.1.332")]
        assert found[0].input["command"] == "python3 -c 'print(6*7)'"

    def test_an_answered_call_a_subagents_and_a_question_are_not(self, tmp_path):
        found = calls_of(you("go"), call(ident="a"), result("a"),
                         call(ident="s", isSidechain=True),
                         call("AskUserQuestion", {"questions": []}, ident="q"),
                         call(ident="b", second=4), tmp_path=tmp_path)
        assert [c.id for c in found] == ["b"]

    def test_the_persons_prompt_ends_the_search(self, tmp_path):
        assert calls_of(call(ident="old"), you("go", 2), tmp_path=tmp_path) == ()

    def test_several_open_calls_in_order(self, tmp_path):
        found = calls_of(you("go"), call(ident="a"), call(ident="b", second=2),
                         tmp_path=tmp_path)
        assert [c.id for c in found] == ["a", "b"]

    @pytest.mark.parametrize("line", ["{not json", "[1, 2]",
                                      json.dumps(call(given="ls")),
                                      json.dumps(call(ident=""))])
    def test_a_line_or_a_call_it_cannot_read_is_unreadable(self, tmp_path, line):
        found = calls_of(you("go"), line, tmp_path=tmp_path)
        assert isinstance(found, Unreadable)

    def test_a_transcript_that_cannot_be_opened_says_nothing_about_them(self, tmp_path):
        assert isinstance(talk.open_calls(tmp_path / "missing.jsonl"), Unreadable)


class TestThePrompt:
    def calls(self, *records):
        return tuple(talk.Call(r["message"]["content"][0]["id"],
                               r["message"]["content"][0]["name"],
                               r["message"]["content"][0]["input"], "2.1.332")
                     for r in records)

    def test_the_call_the_tab_shows_and_its_choices(self):
        found = talk.permission_prompt(self.calls(call()), talk.permission_screen(bash_screen()))
        assert (found.id, found.kind, found.tool, found.asks, found.version) == (
            "toolu_b1", "permission", "Bash", "python3 -c 'print(6*7)'", "2.1.332")
        assert found.question == "Do you want to proceed?"
        assert [(c.kind, c.rule) for c in found.choices] == [
            ("once", None), ("always", "python3 *"), ("session", None), ("deny", None)]

    def test_of_several_open_calls_the_one_it_shows(self):
        calls = self.calls(call(given={"command": "ls -la"}, ident="a"), call(ident="b"))
        found = talk.permission_prompt(calls, talk.permission_screen(bash_screen()))
        assert found.id == "b"

    def test_a_file_is_tied_by_its_name(self):
        calls = self.calls(call("Write", {"file_path": "/p/notes.txt", "content": "hello"}))
        found = talk.permission_prompt(calls, talk.permission_screen(WRITE))
        assert (found.tool, found.asks) == ("Write", "/p/notes.txt")
        assert [c.kind for c in found.choices] == ["once", "session", "deny"]

    def test_a_long_command_is_tied_by_its_start_and_capped(self):
        command = "echo " + "x" * 5000
        screen = bash_screen(command=command[:200])
        found = talk.permission_prompt(self.calls(call(given={"command": command})),
                                       talk.permission_screen(screen))
        assert len(found.asks) == talk.ASKS_CAP

    @pytest.mark.parametrize("calls, why", [
        ((), "no open call"),
        (("Agent", {"description": "fetch"}), "a tool this build does not read"),
        (("mcp__x__y", {"q": "python3"}), "a tool this build does not read"),
        (("Bash", {"command": "rm -rf /"}), "no open call"),
    ])
    def test_a_prompt_it_cannot_tie_to_one_call_is_unreadable(self, calls, why):
        built = self.calls(call(*calls)) if calls else ()
        found = talk.permission_prompt(built, talk.permission_screen(bash_screen()))
        assert isinstance(found, Unreadable) and why in found.reason

    def test_two_calls_it_shows_alike_are_unreadable(self):
        calls = self.calls(call(ident="a"), call(ident="b"))
        found = talk.permission_prompt(calls, talk.permission_screen(bash_screen()))
        assert isinstance(found, Unreadable)

    @pytest.mark.parametrize("old, new", [
        ("   4. No", "   4. Perhaps"),
        ("   4. No", "   4. Yes"),
        ("   4. No", ("   4. Yes, and switch to auto mode · auto mode handles these prompts "
                     "for you")),
    ])
    def test_choices_it_cannot_name_or_tell_apart_or_with_no_deny_are_unreadable(self, old,
                                                                                    new):
        screen = talk.permission_screen(bash_screen().replace(old, new))
        found = talk.permission_prompt(self.calls(call()), screen)
        assert isinstance(found, Unreadable)


class Window:
    def __init__(self, host_id=HOST, tty="ttys004", pid=4242):
        self.host_id, self.tty, self.pid = host_id, tty, pid


class Tab:
    """A Terminal tab: what it shows, and what the keys turn it into."""

    def __init__(self, *screens, code="typed"):
        self.screens = list(screens)
        self.code = code
        self.steps: list[tuple[str, tuple[str, ...], str]] = []
        self.reads = 0

    def read(self, tty):
        self.reads += 1
        shown = self.screens[0]
        return shown if isinstance(shown, tuple) else ("contents", shown)

    def keys(self, tty, names, text=""):
        self.steps.append((tty, tuple(names), text))
        if len(self.screens) > 1:
            self.screens.pop(0)
        return self.code, ""


@pytest.fixture
def home(tmp_path):
    return tmp_path / "claude"


def transcript(home: Path, records, host_id=HOST) -> Path:
    return write(home / "projects" / "-p" / f"{host_id}.jsonl", records)


def record(home: Path, pid=4242, **fields):
    path = home / "sessions" / f"{pid}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"pid": pid, "sessionId": HOST, **fields}), encoding="utf-8")


def reader(home, tab=None, **kw):
    return ClaudeCodeTalk(home=home, reader=tab, typer=tab, wait=lambda s: None, **kw)


class TestPending:
    def test_a_permission_prompt_when_no_question_is_open(self, home):
        transcript(home, [you("go"), call()])
        found = reader(home, Tab(bash_screen())).pending(Window())
        assert (found.kind, found.id) == ("permission", "toolu_b1")

    def test_a_question_comes_first_and_reads_no_tab(self, home):
        question = call("AskUserQuestion", {"questions": [
            {"question": "Pick", "header": "H", "multiSelect": False,
             "options": [{"label": "A", "description": ""},
                         {"label": "B", "description": ""}]}]}, ident="q1")
        transcript(home, [you("go"), question])
        tab = Tab(bash_screen())
        assert reader(home, tab).pending(Window()).kind == "question"
        assert tab.reads == 0

    @pytest.mark.parametrize("records", [
        [you("go")], [you("go"), call()], [you("go"), call(), result()],
        [you("go"), call("Task", {"prompt": "x"}), call(ident="s", isSidechain=True)]])
    def test_claudes_input_box_and_no_prompt_is_that_nothing_is_asked(self, home, records):
        transcript(home, records)
        tab = Tab(BOX)
        assert reader(home, tab).pending(Window()) is None and tab.reads == 1

    @pytest.mark.parametrize("records", [
        [you("go")], [you("go"), call(), result()],
        [you("go"), call(ident="s", isSidechain=True)],
        [you("go"), call("Task", {"prompt": "x"}), call(ident="s", isSidechain=True)]])
    def test_a_prompt_that_is_not_the_windows_own_is_unreadable(self, home, records):
        """A subagent asks in the same tab, and the agent is held until it is answered."""
        transcript(home, records)
        assert isinstance(reader(home, Tab(bash_screen())).pending(Window()), Unreadable)

    def test_where_nobody_could_look_it_never_says_that_nothing_is_asked(self, home):
        assert isinstance(reader(home, Tab(BOX)).pending(Window()), Unreadable), "no transcript"
        transcript(home, [you("go")])
        for shown in (("no_tab", ""), ("no_claude", ""), "a menu of its own\n",
                      f"{RULE}\n❯ 1. Yes\n  2. No\n{RULE}\n"):
            assert isinstance(reader(home, Tab(shown)).pending(Window()), Unreadable), shown
        assert isinstance(reader(home, Tab(BOX)).pending(Window(tty=None)), Unreadable)

    @pytest.mark.parametrize("shown", [("no_tab", ""), ("failed", ""), "a menu of its own\n"])
    def test_a_tab_it_cannot_read_is_unreadable(self, home, shown):
        transcript(home, [you("go"), call()])
        assert isinstance(reader(home, Tab(shown)).pending(Window()), Unreadable)

    def test_no_terminal_is_unreadable(self, home):
        transcript(home, [you("go"), call()])
        assert isinstance(reader(home, Tab(bash_screen())).pending(Window(tty=None)), Unreadable)

    def test_an_unreadable_transcript_is_unreadable(self, home):
        transcript(home, [you("go"), "{not json"])
        assert isinstance(reader(home, Tab(bash_screen())).pending(Window()), Unreadable)

    def test_the_real_reader_is_claude_code_launchs(self, home, monkeypatch):
        from invariant.hosts import claude_code_launch as launch

        transcript(home, [you("go"), call()])
        monkeypatch.setattr(launch.TerminalReader, "read",
                            lambda self, tty: ("contents", bash_screen()))
        assert ClaudeCodeTalk(home=home).pending(Window()).kind == "permission"


def prompt_of(screen=None, given=None, tool="Bash"):
    built = (talk.Call("toolu_b1", tool, given or {"command": "python3 -c 'print(6*7)'"},
                       "2.1.332"),)
    return talk.permission_prompt(built, talk.permission_screen(screen or bash_screen()))


class TestTypingTheChoice:
    def test_the_moves_from_the_highlight_then_the_return(self, home):
        tab = Tab(bash_screen(), BOX)
        assert reader(home, tab).answer_permission(Window(), prompt_of(), 1) == ("typed", "")
        assert tab.steps == [("ttys004", ("down",), "")]

    def test_the_first_choice_is_a_lone_return(self, home):
        tab = Tab(bash_screen(), BOX)
        reader(home, tab).answer_permission(Window(), prompt_of(), 0)
        assert tab.steps == [("ttys004", (), "")]

    def test_a_prompt_that_does_not_close_is_failed_after_its_wait(self, home):
        tab = Tab(bash_screen())
        code, detail = reader(home, tab).answer_permission(Window(), prompt_of(), 3)
        assert code == "failed" and "did not close" in detail
        assert len(tab.steps) == 1

    def test_the_highlight_moved_at_the_mac_is_busy(self, home):
        tab = Tab(bash_screen(at_row=2))
        assert reader(home, tab).answer_permission(Window(), prompt_of(), 1)[0] == "busy"
        assert tab.steps == []

    def test_the_input_box_back_is_answered(self, home):
        tab = Tab(BOX)
        assert reader(home, tab).answer_permission(Window(), prompt_of(), 1)[0] == "answered"

    def test_another_prompt_is_answered_and_an_unknown_view_unknown(self, home):
        other = bash_screen(command="ls -la")
        assert reader(home, Tab(other)).answer_permission(
            Window(), prompt_of(), 1)[0] == "answered"
        assert reader(home, Tab("a menu\n")).answer_permission(
            Window(), prompt_of(), 1)[0] == "unknown_shape"

    @pytest.mark.parametrize("choice", [-1, 4, "1", True])
    def test_a_choice_the_prompt_does_not_offer_is_not_typed(self, home, choice):
        tab = Tab(bash_screen())
        assert reader(home, tab).answer_permission(
            Window(), prompt_of(), choice)[0] == "unknown_shape"
        assert tab.steps == []

    def test_a_tab_that_cannot_be_typed_into_says_why(self, home):
        assert reader(home, Tab(("no_claude", ""))).answer_permission(
            Window(), prompt_of(), 1) == ("no_claude", "")
        assert reader(home, Tab(bash_screen())).answer_permission(
            Window(tty=None), prompt_of(), 1) == ("no_tab", "")
        tab = Tab(bash_screen(), code="not_allowed")
        assert reader(home, tab).answer_permission(Window(), prompt_of(), 1)[0] == \
            "not_allowed"

    def test_the_real_typer_is_claude_code_launchs(self, home, monkeypatch):
        from invariant.hosts import claude_code_launch as launch

        shown = [bash_screen(), BOX]
        monkeypatch.setattr(launch.TerminalReader, "read",
                            lambda self, tty: ("contents", shown[0]))
        typed = []

        def keys(self, tty, names, text=""):
            typed.append((tty, tuple(names)))
            shown.pop(0)
            return "typed", ""

        monkeypatch.setattr(launch.TerminalTyper, "keys", keys)
        talker = ClaudeCodeTalk(home=home, wait=lambda s: None)
        assert talker.answer_permission(Window(), prompt_of(), 3) == ("typed", "")
        assert typed == [("ttys004", ("down", "down", "down"))]


class TestTheDigest:
    def test_it_is_the_calls_id_and_the_verdict(self, home):
        prompt = prompt_of()
        talker = ClaudeCodeTalk(home=home)
        assert talker.permission_digest(prompt, 0) == talk.verdict_digest("toolu_b1", "allow")
        assert talker.permission_digest(prompt, 2) == talk.verdict_digest("toolu_b1", "allow")
        assert talker.permission_digest(prompt, 3) == talk.verdict_digest("toolu_b1", "deny")
        assert talk.verdict_digest("a", "allow") != talk.verdict_digest("a", "deny")


class TestTheReceipt:
    def test_a_deny_is_the_rejected_result(self, home):
        transcript(home, [you("go"), call(), result(second=5, rejected=True)])
        found = reader(home).receipt(Window(), "permission", epoch(4))
        assert found.hash == talk.verdict_digest("toolu_b1", "deny")
        assert found.at == epoch(5)

    def test_an_allow_whose_tool_ended_is_its_result(self, home):
        transcript(home, [you("go"), call(), result(second=5)])
        assert reader(home).receipt(Window(), "permission", epoch(4)).hash == \
            talk.verdict_digest("toolu_b1", "allow")

    def test_an_allow_whose_tool_runs_is_claude_codes_status(self, home):
        transcript(home, [you("go"), call()])
        record(home, status="busy", statusUpdatedAt=int(epoch(5) * 1000))
        found = reader(home).receipt(Window(), "permission", epoch(4))
        assert (found.hash, found.at) == (talk.verdict_digest("toolu_b1", "allow"), epoch(5))

    @pytest.mark.parametrize("fields", [
        {"status": "waiting", "statusUpdatedAt": 1795771005000},
        {"status": "busy", "statusUpdatedAt": 1000},
        {"status": "busy"},
    ])
    def test_a_status_that_is_not_busy_since_the_key_is_no_evidence(self, home, fields):
        transcript(home, [you("go"), call()])
        if "statusUpdatedAt" in fields and fields["statusUpdatedAt"] > 10**12:
            fields["statusUpdatedAt"] = int(epoch(5) * 1000)
        record(home, **fields)
        assert reader(home).receipt(Window(), "permission", epoch(4)) is None

    def test_status_with_several_open_calls_or_no_process_is_no_evidence(self, home):
        transcript(home, [you("go"), call(ident="a"), call(ident="b", second=2)])
        record(home, status="busy", statusUpdatedAt=int(epoch(5) * 1000))
        assert reader(home).receipt(Window(), "permission", epoch(4)) is None
        assert reader(home).receipt(Window(pid=None), "permission", epoch(4)) is None

    def test_an_older_result_or_a_line_it_cannot_read_is_no_evidence(self, home):
        transcript(home, [you("go"), call(), result(second=2)])
        assert reader(home).receipt(Window(), "permission", epoch(4)) is None
        transcript(home, [you("go"), call(), "{not json", result(second=5)])
        assert talk.permission_after(home / "projects" / "-p" / f"{HOST}.jsonl",
                                     epoch(4)) is None
        transcript(home, [you("go"), call(), result(second=5), "[1]"])
        assert talk.permission_after(home / "projects" / "-p" / f"{HOST}.jsonl",
                                     epoch(4)) is None

    def test_no_transcript_is_no_evidence(self, home, tmp_path):
        assert reader(home).receipt(Window("nobody"), "permission", epoch(4)) is None
        assert talk.permission_after(tmp_path / "missing.jsonl", epoch(4)) is None


def settings(path: Path, *rules, **other):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({**other, "permissions": {"allow": list(rules)}}, indent=2),
                    encoding="utf-8")
    return path


class TestTheRules:
    def test_the_projects_two_files_and_the_homes(self, home, tmp_path):
        project = tmp_path / "proj"
        record(home, cwd=str(project))
        local = settings(project / ".claude" / "settings.local.json", "Bash(python3 *)")
        shared = settings(project / ".claude" / "settings.json", "Read")
        user = settings(home / "settings.json", "WebFetch(domain:a.b)")
        found = reader(home).rules(Window())
        assert set(found.rules) == {(str(local), "Bash(python3 *)"), (str(shared), "Read"),
                                    (str(user), "WebFetch(domain:a.b)")}

    def test_missing_files_and_no_permissions_are_no_rules(self, home, tmp_path):
        project = tmp_path / "proj"
        record(home, cwd=str(project))
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.json").write_text(json.dumps({"model": "x"}))
        assert reader(home).rules(Window()).rules == ()

    @pytest.mark.parametrize("body", ["{not json", "[]", json.dumps({"permissions": []}),
                                      json.dumps({"permissions": {"allow": [1]}})])
    def test_a_file_it_cannot_read_is_unreadable(self, home, tmp_path, body):
        project = tmp_path / "proj"
        record(home, cwd=str(project))
        (project / ".claude").mkdir(parents=True)
        (project / ".claude" / "settings.local.json").write_text(body)
        assert isinstance(reader(home).rules(Window()), Unreadable)

    def test_no_project_folder_for_the_window_is_unreadable(self, home):
        assert isinstance(reader(home).rules(Window()), Unreadable)
        record(home)
        assert isinstance(reader(home).rules(Window()), Unreadable)
        assert isinstance(reader(home).rules(Window(pid=None)), Unreadable)


class TestRemovingARule:
    def test_the_exact_rule_goes_and_everything_else_stays(self, tmp_path):
        path = settings(tmp_path / ".claude" / "settings.local.json", "Bash(python3 *)",
                        "Read", model="opus")
        assert ClaudeCodeTalk().remove_rule(str(path), "Bash(python3 *)") == ("removed", "")
        kept = json.loads(path.read_text())
        assert kept == {"model": "opus", "permissions": {"allow": ["Read"]}}

    def test_a_rule_already_gone_is_gone(self, tmp_path):
        path = settings(tmp_path / ".claude" / "settings.json", "Read")
        assert ClaudeCodeTalk().remove_rule(str(path), "Bash(ls)") == ("gone", "")
        assert ClaudeCodeTalk().remove_rule(str(tmp_path / ".claude" / "settings.local.json"),
                                            "Read") == ("gone", "")

    @pytest.mark.parametrize("name", ["other.json", "settings.json"])
    def test_only_a_claude_settings_file_is_touched(self, tmp_path, name):
        folder = tmp_path / (".claude" if name == "other.json" else "elsewhere")
        path = settings(folder / name, "Read")
        code, _ = ClaudeCodeTalk().remove_rule(str(path), "Read")
        assert code == "refused"
        assert json.loads(path.read_text())["permissions"]["allow"] == ["Read"]

    def test_a_file_it_cannot_read_or_write_fails(self, tmp_path):
        path = tmp_path / ".claude" / "settings.json"
        path.parent.mkdir(parents=True)
        path.write_text("{not json")
        assert ClaudeCodeTalk().remove_rule(str(path), "Read")[0] == "failed"
        settings(path, "Read")
        os.chmod(path.parent, 0o500)
        try:
            assert ClaudeCodeTalk().remove_rule(str(path), "Read")[0] == "failed"
        finally:
            os.chmod(path.parent, 0o700)


class TestTheEdges:
    def test_a_prompt_with_nothing_between_its_rules_is_none(self):
        screen = (f"{RULE}\n{DASHED}\n{DASHED}\n Do you want to proceed?\n ❯ 1. Yes\n"
                  "   2. No\n")
        assert talk.permission_screen(screen) is None

    def test_bookkeeping_is_passed_over_by_the_reads(self, tmp_path):
        noise = {"type": "system", "timestamp": at(2), "content": "x"}
        timeless = {"type": "user", "message": {"role": "user", "content": []}}
        path = write(tmp_path / "t.jsonl", [you("go"), call(), noise, timeless,
                                            call(ident="s", second=6, isSidechain=True),
                                            result(second=5)])
        assert [c.id for c in talk.open_calls(path)] == []
        assert talk.permission_after(path, epoch(4)).hash == talk.verdict_digest(
            "toolu_b1", "allow")

    def test_quiet_reads_the_prompt_untouched_or_moved(self, home):
        look = reader(home, Tab(bash_screen())).quiet(Window())
        assert (look.shows, look.empty) == ("permission", True)
        moved = reader(home, Tab(bash_screen(at_row=2))).quiet(Window())
        assert (moved.shows, moved.empty) == ("permission", False)
        assert moved.digest != look.digest

    def test_a_tab_gone_or_unreadable_before_or_after_the_key(self, home):
        assert reader(home, Tab(("not_running", ""))).answer_permission(
            Window(), prompt_of(), 1) == ("no_tab", "")
        assert reader(home, Tab(("failed", ""))).answer_permission(
            Window(), prompt_of(), 1)[0] == "unknown_shape"
        tab = Tab(bash_screen(), ("failed", ""))
        code, detail = reader(home, tab).answer_permission(Window(), prompt_of(), 1)
        assert code == "failed" and "could not be read" in detail

    def test_a_settings_file_that_cannot_be_opened_is_unreadable(self, home, tmp_path):
        project = tmp_path / "proj"
        record(home, cwd=str(project))
        (project / ".claude" / "settings.json").mkdir(parents=True)
        assert isinstance(reader(home).rules(Window()), Unreadable)
