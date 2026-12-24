"""A conversation read in pieces, Claude Code's side (ADR-045 I15).

Each entry has a key, the place of its line in the transcript with a mark of
the line itself, so what is further back is read from there and not from the
end again. What is held here: a key stays an entry's own while the transcript
grows, forty older entries join without a gap or a double, a shape the reader
does not know ends the read with its reason, and a key of another file finds
nothing. Every transcript is made up.
"""

from __future__ import annotations

import io
import json

import pytest
from test_host_claude_code_talk import (
    HOST,
    Host,
    at,
    claude,
    tool_result,
    transcript,
    write,
    you,
)

from invariant.hosts import claude_code_talk as talk
from invariant.hosts.claude_code_talk import (
    ClaudeCodeTalk,
    lines_back,
    read_conversation,
    read_earlier,
)


def texts(read) -> list[str]:
    return [e.text for e in read.entries]


def many(n, start=0):
    return [(you if i % 2 else claude)(f"turn {i}", second=i % 60) for i in range(start, n)]


def call(ident, command="ls"):
    return {"type": "tool_use", "id": ident, "name": "Bash", "input": {"command": command}}


class TestLinesBack:
    @pytest.mark.parametrize("block", [1, 3, 7, 4096])
    def test_every_complete_line_with_where_it_starts_newest_first(self, block):
        body = b"one\ntwo and more\n\nfour\nstill being wri"
        found = list(lines_back(_File(body), block_size=block))
        assert [line for _, line in found] == [b"four", b"", b"two and more", b"one"]
        assert all(body[at:at + len(line)] == line for at, line in found)

    def test_it_reads_no_more_than_its_budget(self):
        body = b"".join(b"line %02d\n" % n for n in range(50))
        found = list(lines_back(_File(body), block_size=8, budget=40))
        assert [line for _, line in found] == [b"line 49", b"line 48", b"line 47", b"line 46"]

    def test_it_starts_where_it_is_told(self):
        body = b"one\ntwo\nthree\n"
        assert [line for _, line in lines_back(_File(body), end=8)] == [b"two", b"one"]

    @pytest.mark.parametrize("body", [b"", b"no line is finished"])
    def test_no_finished_line_is_nothing(self, body):
        assert list(lines_back(_File(body))) == []


class _File(io.BytesIO):
    """Bytes with a size a reader may ask for, as a file has."""

    def fileno(self):  # pragma: no cover - only named, never opened
        raise io.UnsupportedOperation

    @property
    def size(self):
        return len(self.getvalue())


@pytest.fixture(autouse=True)
def _sizes(monkeypatch):
    real = talk._size_of
    monkeypatch.setattr(talk, "_size_of",
                        lambda h: h.size if isinstance(h, _File) else real(h))


class TestTheKey:
    def test_each_entry_has_its_own_and_keeps_it_while_the_transcript_grows(self, tmp_path):
        records = [you("Go on", 1), claude("one", call("a"), "two", second=2)]
        path = write(tmp_path / "t.jsonl", records)
        before = [e.key for e in read_conversation(path).entries]
        assert len(set(before)) == 4 and all(before)
        write(path, [*records, claude("three", second=3)])
        assert [e.key for e in read_conversation(path).entries][:4] == before

    def test_a_command_and_its_echo_are_one_entry_with_one_key(self, tmp_path):
        plain = you("/compact", 1)
        echo = you("<command-name>/compact</command-name>", 2)
        path = write(tmp_path / "t.jsonl", [plain])
        key = read_conversation(path).entries[0].key
        write(path, [plain, echo])
        read = read_conversation(path)
        assert texts(read) == ["/compact"] and read.entries[0].key == key

    def test_it_is_no_part_of_what_an_entry_is(self):
        assert talk.Entry("user", "x", 1.0, False, key="a") == talk.Entry("user", "x", 1.0, False)


class TestWhatRunsNow:
    def test_a_call_without_a_result_is_open(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [
            claude(call("t1"), second=1), tool_result(2), claude(call("t2", "npm test"), second=3)])
        assert [(e.text, e.open) for e in read_conversation(path).entries] == [
            ("Ran ls", False), ("Ran npm test", True)]

    def test_a_search_the_service_ran_itself_is_closed_by_its_own_block(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [claude(
            {"type": "server_tool_use", "id": "s1", "name": "web_search", "input": {"query": "x"}},
            {"type": "web_search_tool_result", "tool_use_id": "s1"}, second=1)])
        assert [e.open for e in read_conversation(path).entries] == [False]


class TestFurtherBack:
    def test_forty_at_a_time_join_without_a_gap_or_a_double(self, tmp_path):
        path = write(tmp_path / "t.jsonl", many(130))
        read = read_conversation(path)
        found, steps = texts(read), 0
        while read.before is not None:
            read = read_earlier(path, read.before)
            assert len(read.entries) <= 40
            found, steps = texts(read) + found, steps + 1
        assert found == [f"turn {n}" for n in range(130)]
        assert steps == 3 and read.whole

    def test_they_join_over_a_transcript_that_grows_meanwhile(self, tmp_path):
        path = write(tmp_path / "t.jsonl", many(90))
        read = read_conversation(path)
        with path.open("a", encoding="utf-8") as handle:
            handle.write("".join(json.dumps(r) + "\n" for r in many(200, 90)))
        assert texts(read_earlier(path, read.before)) == [f"turn {n}" for n in range(10, 50)]

    def test_from_any_entry_even_one_inside_a_line(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [you("Go on", 1), claude("one", call("a"), "two",
                                                                    second=2)])
        read = read_conversation(path)
        assert texts(read_earlier(path, read.entries[3].key)) == ["Go on", "one", "Ran ls"]
        assert texts(read_earlier(path, read.entries[1].key)) == ["Go on"]
        first = read_earlier(path, read.entries[0].key)
        assert first.entries == () and first.whole and first.before is None

    def test_a_line_of_many_calls_is_cut_at_forty_and_goes_on_inside_it(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [
            claude(*(call(f"c{n}", f"step {n}") for n in range(60)), second=1), you("End", 2)])
        read = read_earlier(path, read_conversation(path).entries[-1].key)
        assert texts(read) == [f"Ran step {n}" for n in range(20, 60)]
        assert texts(read_earlier(path, read.before)) == [f"Ran step {n}" for n in range(20)]

    def test_a_command_is_not_shown_again_before_its_echo(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [
            claude("older", second=1), you("/compact", 2),
            you("<command-name>/compact</command-name>", 3), *many(39)])
        read = read_conversation(path)
        assert texts(read)[0] == "/compact"
        assert texts(read_earlier(path, read.before)) == ["older"]

    def test_a_shape_it_does_not_know_ends_it_and_says_so(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [
            claude("oldest", second=1), "garbage", claude("older", second=2), *many(40)])
        read = read_earlier(path, read_conversation(path).before)
        assert texts(read) == ["older"]
        assert read.unreadable.reason == "an entry that is not JSON" and read.before is None

    def test_the_budget_ends_it_at_a_place_it_goes_on_from(self, tmp_path):
        noise = [{"type": "system", "content": "x" * 900} for _ in range(20)]
        path = write(tmp_path / "t.jsonl", [claude("oldest", second=1), *noise, you("now", 2)])
        read = read_conversation(path, budget=4096)
        assert texts(read) == ["now"] and read.before is not None and not read.whole
        found, steps = [], 0
        while read.before is not None:
            read = read_earlier(path, read.before, budget=4096)
            found, steps = texts(read) + found, steps + 1
        assert found == ["oldest"] and steps > 2

    def test_a_line_longer_than_a_read_may_take_ends_it_unsaid_by_the_shape(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [
            claude("oldest", second=1), {"type": "system", "content": "x" * 9000}, you("now", 2)])
        read = read_earlier(path, read_conversation(path).entries[-1].key, budget=4096)
        assert (read.entries, read.before, read.whole, read.unreadable) == ((), None, False, None)

    def test_the_text_a_read_may_hold_ends_it_before_the_entry_that_passes_it(self, tmp_path):
        path = write(tmp_path / "t.jsonl", [claude("a" * 60, second=1), claude("b" * 60, second=2),
                                            you("now", 3)])
        read = read_earlier(path, read_conversation(path).entries[-1].key, text_bytes=100)
        assert texts(read) == ["b" * 60]
        assert texts(read_earlier(path, read.before, text_bytes=100)) == ["a" * 60]

    @pytest.mark.parametrize("key", ["", "x", "0", "0.0", "-1.0.00000000", "0.0.00000000",
                                     "ffffff.0.00000000", "1.0.00000000", "0.x.00000000", None])
    def test_a_key_of_nothing_there_finds_nothing(self, tmp_path, key):
        path = write(tmp_path / "t.jsonl", many(3))
        assert read_earlier(path, key) is None

    def test_a_transcript_written_anew_knows_no_old_key(self, tmp_path):
        path = write(tmp_path / "t.jsonl", many(80))
        key = read_conversation(path).before
        write(path, [claude(f"another {n}", second=1) for n in range(80)])
        assert read_earlier(path, key) is None

    def test_no_file_finds_nothing(self, tmp_path):
        assert read_earlier(tmp_path / "gone.jsonl", "0.0.00000000") is None


class TestTheSeam:
    def test_it_reads_further_back_in_the_windows_own_transcript(self, tmp_path):
        transcript(tmp_path, HOST, many(60))
        reader = ClaudeCodeTalk(home=tmp_path)
        read = reader.conversation(Host(HOST))
        assert texts(reader.earlier(Host(HOST), read.before)) == [f"turn {n}" for n in range(20)]
        assert reader.earlier(Host("nobody"), read.before) is None
        assert reader.earlier(Host("../x"), read.before) is None

    def test_the_commands_it_names_are_sent_and_open_no_menu(self, tmp_path):
        reader = ClaudeCodeTalk(home=tmp_path)
        named = reader.commands(Host(HOST))
        assert [command for command, _ in named] == ["/compact", "/clear"]
        assert all(does and reader.refuses("message", command) is None for command, does in named)

    def test_a_prompt_says_what_it_wants_without_a_programs_name(self):
        assert set(talk.PERMISSION_WANTS) == set(talk.PERMISSION_FIELDS)
        screen = talk.PermissionScreen("Bash command", "npm test", "Do you want to proceed?",
                                       ("Yes", "No"), 0)
        found = talk.permission_prompt([talk.Call("c", "Bash", {"command": "npm test"})], screen)
        assert found.wants == "use the terminal"


def test_a_read_of_nothing_is_whole(tmp_path):
    read = read_conversation(write(tmp_path / "t.jsonl", []))
    assert read.whole and read.before is None and at(1)
