"""How much is free, and what is measured, kept, alerted and told of it (ADR-051 D8, D9, I1).

Nothing here asks this machine how much is free, starts a program or looks at a folder
the test did not make itself.
"""

from __future__ import annotations

import builtins
import io
import json
import os
import subprocess
import time
from itertools import pairwise
from pathlib import Path

import pytest
from test_oracle_scan import NOW, make_project
from test_oracle_watcher import make_watcher

from invariant.cli import space_wiring
from invariant.core import home, space
from invariant.core.space import DAY, GB, STARTS, WARN, Limits, Said, Size, Space
from invariant.domains import largetasks
from invariant.domains.largetasks import LargeTasks, Own
from invariant.hosts.claude_code_folders import ClaudeCodeFolders, users_folder
from invariant.hosts.claude_code_launch import HostProcessRecord, ProcessFacts
from invariant.hosts.disk import HomeDisk
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.spacestep import LOOK_SECONDS, SHORTEST_SECONDS, SpaceStep
from invariant.oracle.watcher import LEDGER_FILE

#: Taken before the suite's own guard puts another in its place.
REAL_LOOK = space_wiring.FolderLook.__call__


def free(gb: float | None, **limits) -> Space:
    return Space(None if gb is None else int(gb * GB), Limits(**limits))


def the_real_look():
    """``FolderLook`` as it is: the suite's own has none begin a program."""
    return type("FolderLook", (space_wiring.FolderLook,), {"__call__": REAL_LOOK})


class Going:
    """A program that goes for ``lasts`` seconds, and ends at once when it is told to, or never. Waiting
    for it fails the test."""

    def __init__(self, begun, killed, now, lasts, dies=True) -> None:
        begun.append(now())
        self.killed, self.now, self.ends, self.dies, self.told = killed, now, now() + lasts, dies, False

    def poll(self):
        return 0 if self.now() >= self.ends or (self.told and self.now() > self.killed[-1]) else None

    def kill(self) -> None:
        self.killed.append(self.now())
        self.told = self.dies

    def wait(self, timeout=None):
        raise AssertionError("a step of the watcher waited for a program")


# -- how it stands ----------------------------------------------------------------------


class TestASpace:
    @pytest.mark.parametrize("gb, low, starts, runs", [
        (101, False, False, False), (100, False, False, False), (99.9, True, False, False),
        (50, True, False, False), (49.9, True, True, False), (20, True, True, False),
        (19.9, True, True, True), (0, True, True, True), (None, False, False, False)])
    def test_each_side_of_each_limit(self, gb, low, starts, runs):
        found = free(gb)
        assert (found.low, found.holds_starts, found.holds_runs) == (low, starts, runs)

    def test_what_is_said_is_never_more_than_there_is(self):
        assert (free(49.99).gb, free(0.5).gb, free(None).gb) == (49, 0, None)

    def test_not_known_says_and_holds_nothing(self):
        assert space.no_room_to_run(free(None)) is None and space.at_the_start(free(None)) is None

    def test_the_limits_are_the_users(self):
        assert free(60, starts_from=70, warn_below=80).holds_starts
        assert not free(60, starts_from=60).holds_starts


class TestWhenAnAlertIsOwed:
    """The state machine of D9, walked with a free space and a clock of its own."""

    def walk(self, *steps):
        said, out = {}, []
        for hours, gb in steps:
            now = 1e9 + hours * 3600
            said = space.cleared(free(gb), said)
            name = space.owed(free(gb), said, now)
            if name is not None:
                said = space.sent(said, name, now)
            out.append(name)
        return out

    @pytest.mark.parametrize("steps, alerts", [
        ([(0, 120), (1, 99), (2, 98)], [None, WARN, None]),
        ([(0, 99), (1, 49), (2, 48)], [WARN, STARTS, None]),
        ([(0, 49), (1, 48)], [STARTS, None]),                       # straight under 50: that one alone
        ([(0, 49), (1, 50), (2, 70)], [STARTS, None, None]),        # and none on the way back up
        ([(0, None), (1, 30), (2, None)], [None, STARTS, None]),
    ])
    def test_on_the_way_down(self, steps, alerts):
        assert self.walk(*steps) == alerts

    def test_to_and_fro_around_a_limit_is_one_alert(self):
        steps = [(n, 99 if n % 2 else 101) for n in range(80)]
        assert [name for name in self.walk(*steps) if name] == [WARN]
        steps = [(n, 49 if n % 2 else 51) for n in range(1, 80)]
        assert [name for name in self.walk(*steps) if name] == [STARTS]

    def test_it_is_owed_anew_once_the_space_was_clearly_back(self):
        assert self.walk((0, 99), (30, 109.9), (31, 99)) == [WARN, None, None]
        assert self.walk((0, 99), (30, 110), (31, 99)) == [WARN, None, WARN]
        assert self.walk((0, 44), (30, 55), (31, 44)) == [STARTS, None, STARTS]

    def test_and_not_twice_within_a_day(self):
        assert self.walk((0, 99), (2, 120), (3, 99), (23.9, 99), (24, 99)) == [
            WARN, None, None, None, WARN]

    def test_a_clock_that_went_back_holds_no_alert_for_ever(self):
        assert space.owed(free(99), {WARN: Said(1e9 + 10 * DAY, clear=True)}, 1e9) == WARN


class TestHowOftenATaskIsTold:
    @pytest.mark.parametrize("gb, steps", [(0, 0), (9.9, 0), (10, 0), (10.1, 1), (20, 1), (20.1, 2),
                                           (31, 3)])
    def test_over_each_further_limit(self, gb, steps):
        assert space.steps_over(int(gb * GB), 10) == steps

    def test_a_size_says_whether_the_look_was_finished(self):
        assert Size(12 * GB).said == "about 12 GB" and Size(12 * GB, whole=False).said == "at least 12 GB"


# -- the disk ---------------------------------------------------------------------------


class TestTheDisk:
    def test_it_asks_the_system_once_and_opens_nothing(self, tmp_path, monkeypatch):
        asked = []
        monkeypatch.setattr("shutil.disk_usage", lambda path: asked.append(Path(path)) or (
            type("Usage", (), {"free": 7})()))
        monkeypatch.setattr(builtins, "open", None)
        monkeypatch.setattr(subprocess, "Popen", None)
        assert HomeDisk(tmp_path).free() == 7 and asked == [tmp_path]

    def test_one_that_does_not_answer_is_not_known(self, tmp_path):
        assert HomeDisk(tmp_path / "gone").free() is None

    def test_a_real_one_answers_with_a_number(self, tmp_path):
        assert HomeDisk(tmp_path).free() > 0

    def folder(self, tmp_path) -> Path:
        made = tmp_path / "folder"
        (made / "deep" / "er").mkdir(parents=True)
        (made / "one").write_bytes(b"x" * 300_000)
        (made / "deep" / "er" / "two").write_bytes(b"x" * 500_000)
        return made

    def test_what_the_files_take_up(self, tmp_path):
        found = HomeDisk().measured([self.folder(tmp_path)], 60)
        assert found.whole and 800_000 <= found.bytes < 1_200_000

    def test_a_file_with_two_names_is_counted_once(self, tmp_path):
        made = self.folder(tmp_path)
        before = HomeDisk().measured([made], 60).bytes
        os.link(made / "one", made / "again")
        assert HomeDisk().measured([made], 60).bytes == before

    def test_a_link_is_not_followed(self, tmp_path):
        made, outside = self.folder(tmp_path), tmp_path / "outside"
        outside.mkdir()
        (outside / "big").write_bytes(b"x" * 5_000_000)
        (made / "link").symlink_to(outside)
        assert HomeDisk().measured([made], 60).bytes < 1_200_000

    def test_another_volume_is_left_out(self, tmp_path, monkeypatch):
        made = self.folder(tmp_path)
        real = os.lstat
        monkeypatch.setattr(os, "lstat", lambda path: type("Stat", (), {"st_dev": -1})()
                            if str(path) == str(made) else real(path))
        assert HomeDisk().measured([made], 60).bytes == 0

    def test_it_stops_when_its_time_is_over_and_says_so(self, tmp_path):
        ticks = iter(range(100))
        found = HomeDisk(clock=lambda: next(ticks)).measured([self.folder(tmp_path)], 2)
        assert not found.whole

    def many(self, tmp_path, make) -> tuple[Path, list[int]]:
        """A folder of 300 entries ``make`` made, and how often each was looked at."""
        made, asked = tmp_path / "many", [0]
        made.mkdir()
        for n in range(300):
            make(made, n)
        return made, asked

    @pytest.mark.parametrize("what", ["further names of a file", "what cannot be read", "what is gone",
                                      "what lies elsewhere"])
    def test_the_clock_is_asked_at_every_entry_whatever_it_is(self, tmp_path, monkeypatch, what):
        """A build folder can have a hundred thousand names of files that are counted already."""
        first = tmp_path / "first"
        first.write_bytes(b"x")
        made, asked = self.many(tmp_path, lambda made, n: os.link(first, made / f"{n}"))
        real = os.scandir

        class Entry:
            def __init__(self, entry) -> None:
                self.path, self.entry = entry.path, entry

            def stat(self, follow_symlinks):
                asked[0] += 1
                if what == "what cannot be read":
                    raise PermissionError
                if what == "what is gone":
                    raise FileNotFoundError
                found = self.entry.stat(follow_symlinks=follow_symlinks)
                return found if what != "what lies elsewhere" else type(
                    "Stat", (), {"st_dev": -1, "st_nlink": 1, "st_mode": found.st_mode, "st_blocks": 1})()

        class Inside:
            def __init__(self, folder) -> None:
                self.found = real(folder)

            def __enter__(self):
                return map(Entry, self.found)

            def __exit__(self, *_):
                self.found.close()

        monkeypatch.setattr(os, "scandir", Inside)
        found = HomeDisk(clock=lambda: float(asked[0])).measured([made], 10)
        assert not found.whole and asked[0] <= 11

    def test_with_no_time_left_nothing_is_looked_at(self, tmp_path):
        assert HomeDisk(clock=lambda: 7.0).measured([self.folder(tmp_path)], 0) == Size(0, whole=False)

    @pytest.mark.skipif(os.getuid() == 0, reason="nothing is closed to root")
    def test_what_cannot_be_read_makes_it_at_least(self, tmp_path):
        made = self.folder(tmp_path)
        (made / "deep").chmod(0)
        try:
            assert not HomeDisk().measured([made], 60).whole
        finally:
            (made / "deep").chmod(0o700)

    def test_a_folder_that_is_gone_is_nothing(self, tmp_path):
        assert HomeDisk().measured([tmp_path / "gone"], 60) == Size(0)


# -- whose a folder is ------------------------------------------------------------------


class Probe:
    """Claude Code's own record of its programs, as a test says it."""

    def __init__(self, *records, facts=None) -> None:
        self.records, self.facts = records, facts or {}

    def host_processes(self):
        if isinstance(self.records[0] if self.records else None, Exception):
            raise self.records[0]
        return list(self.records)

    def process_facts(self, pid):
        return self.facts.get(pid)


class TestWhoseAFolderIs:
    @pytest.fixture
    def machine(self, tmp_path):
        root, host = tmp_path / "tmp" / "claude-7", tmp_path / "host"
        (root / "-work-shop" / "aaa" / "scratchpad").mkdir(parents=True)
        for number in ("111111111111", "222222222222", "333333333333"):
            (root / "s" / number / "scratchpad").mkdir(parents=True)
        (host / "projects" / "-work-shop").mkdir(parents=True)
        return root, host

    def record(self, host, *entries, conversation="aaa"):
        (host / "projects" / "-work-shop" / f"{conversation}.jsonl").write_text(
            "\n".join(json.dumps(one) if isinstance(one, dict) else one for one in entries))

    def own(self, root, number) -> dict:
        return {"type": "attachment", "attachment": {"type": "environment", "snapshot": {
            "scratchpadDirectory": str(root / "s" / number / "scratchpad")}}}

    def found(self, machine, conversation="aaa"):
        root, host = machine
        own = ClaudeCodeFolders(root, host, Probe()).folders_of(conversation, 60)
        assert own.whole
        return [str(one.relative_to(root.resolve())) for one in own.folders]

    def test_both_kinds_are_its_own(self, machine):
        root, host = machine
        self.record(host, {"type": "user"}, self.own(root, "111111111111"),
                    self.own(root, "111111111111"))
        assert self.found(machine) == ["-work-shop/aaa", "s/111111111111"]

    def test_that_a_text_names_a_folder_is_no_proof(self, machine):
        root, host = machine
        said = f'"scratchpadDirectory" is {root}/s/222222222222/scratchpad'
        self.record(host, {"type": "user", "message": {"content": said}},
                    {"type": "user", "attachment": self.own(root, "222222222222")["attachment"]},
                    {"type": "attachment", "attachment": {"type": "note", "snapshot": {
                        "scratchpadDirectory": str(root / "s" / "333333333333")}}},
                    '{"scratchpadDirectory": torn')
        assert self.found(machine) == ["-work-shop/aaa"]

    @pytest.mark.parametrize("where", ["/etc", "{root}/s", "{root}/other/9", "{root}/s/abc/scratchpad"])
    def test_an_entry_that_names_another_place_is_none(self, machine, where):
        root, host = machine
        entry = self.own(root, "1")
        entry["attachment"]["snapshot"]["scratchpadDirectory"] = where.format(root=root)
        self.record(host, entry)
        assert self.found(machine) == ["-work-shop/aaa"]

    def test_a_link_in_its_place_is_none(self, machine, tmp_path):
        root, _host = machine
        (tmp_path / "elsewhere").mkdir()
        (root / "-work-shop" / "bbb").symlink_to(tmp_path / "elsewhere")
        assert self.found(machine, "bbb") == []

    def test_a_folder_that_belongs_to_somebody_else_is_none(self, machine, monkeypatch):
        """The folder all users share is one anybody can make a folder in."""
        root, host = machine
        self.record(host, self.own(root, "111111111111"))
        assert len(self.found(machine)) == 2
        another = os.getuid() + 1
        monkeypatch.setattr(os, "getuid", lambda: another)
        assert self.found(machine) == []

    def test_a_long_record_is_read_no_longer_than_it_may(self, machine):
        """The numbered folders are named in the conversation's record, which can be very long."""
        root, host = machine
        self.record(host, *({"type": "user"} for _ in range(500)), self.own(root, "111111111111"))
        ticks = iter(range(10_000))
        own = ClaudeCodeFolders(root, host, Probe(), clock=lambda: next(ticks)).folders_of("aaa", 100)
        assert not own.whole and [one.name for one in own.folders] == ["aaa"]
        assert next(ticks) < 110

    @pytest.mark.parametrize("name", ["", "..", "../aaa", "nobody"])
    def test_a_name_that_is_no_conversation_has_none(self, machine, name):
        assert self.found(machine, name) == []

    def test_which_are_open(self, tmp_path):
        def one(name, pid, start="t1"):
            return HostProcessRecord(name, pid, start=start)

        facts = {1: ProcessFacts(True, "t1"), 2: ProcessFacts(True, "t2"), 3: ProcessFacts(False),
                 5: ProcessFacts(True, None)}
        probe = Probe(one("a", 1), one("a", 1), one("other-program", 2), one("shell", 3), one("gone", 4),
                      one("b", 5), facts=facts)
        assert ClaudeCodeFolders(tmp_path, tmp_path, probe).open_conversations() == ["a", "b"]

    def test_where_the_record_cannot_be_read_none_is_known_to_be_open(self, tmp_path):
        for wrong in (FileNotFoundError(), ValueError()):
            assert ClaudeCodeFolders(tmp_path, tmp_path, Probe(wrong)).open_conversations() == []

    def test_where_the_folders_are(self, monkeypatch, tmp_path):
        monkeypatch.setenv("CLAUDE_CODE_TMPDIR", str(tmp_path))
        assert users_folder() == tmp_path / f"claude-{os.getuid()}"
        monkeypatch.delenv("CLAUDE_CODE_TMPDIR")
        assert users_folder().parent == Path("/tmp")


# -- a large task is told ---------------------------------------------------------------


class Folders:
    def __init__(self, *names) -> None:
        self.names = names

    def open_conversations(self):
        return self.names

    def folders_of(self, name, seconds):
        return Own((Path(name),))


class Scales:
    def __init__(self, **sizes) -> None:
        self.sizes, self.asked = sizes, []

    def measured(self, folders, seconds):
        (folder,) = folders
        self.asked.append((str(folder), seconds))
        size = self.sizes[str(folder)]
        return size if isinstance(size, Size) else Size(int(size * GB))


class TestALargeTask:
    @pytest.fixture
    def tasks(self, tmp_path):
        return LargeTasks(tmp_path / "own")

    def look(self, tasks, limit=10, **sizes):
        scales = Scales(**sizes)
        tasks.look(Folders(*sizes), scales, limit)
        return scales

    def test_it_is_told_once_and_the_small_one_is_not(self, tasks):
        self.look(tasks, big=Size(12 * GB, whole=False), small=3)
        assert tasks.news("big") == [("your temporary folder holds at least 12 GB. Delete what you no "
                                      "longer need there: nobody does it for you.")]
        assert tasks.news("big") == [] and tasks.news("small") == []

    def test_again_after_each_further_limit(self, tasks):
        told = []
        for size in (12, 15, 20, 20.5, 29, 31, 45):
            self.look(tasks, big=size)
            told.append(bool(tasks.news("big")))
        assert told == [True, False, False, True, False, True, True]

    def test_one_that_tidied_up_is_told_when_it_has_grown_again(self, tasks):
        told = []
        for size in (25, 12, 22, 4, 11):
            self.look(tasks, big=size)
            told.append(bool(tasks.news("big")))
        assert told == [True, False, True, False, True]

    def test_nobody_is_told_before_a_look_nor_without_a_name(self, tasks):
        assert tasks.news("big") == [] and tasks.news(None) == []

    def test_what_is_kept_has_no_path_and_is_the_users_alone(self, tasks, tmp_path):
        self.look(tasks, big=12)
        path = tmp_path / "own" / largetasks.FILE
        assert json.loads(path.read_text()) == {"version": 1, "limit": 10, "conversations": {
            "big": {"bytes": 12 * GB, "whole": True, "told": 0}}}
        assert path.stat().st_mode & 0o77 == 0 and path.parent.stat().st_mode & 0o77 == 0

    @pytest.mark.parametrize("text", ["{", "[]", '{"version": 2}', '{"version": 1, "limit": 0}',
                                      '{"version": 1, "limit": 10, "conversations": {"big": 4}}'])
    def test_one_nobody_can_use_tells_nothing_and_is_written_anew(self, tasks, tmp_path, text):
        path = tmp_path / "own" / largetasks.FILE
        path.parent.mkdir(parents=True)
        path.write_text(text)
        assert tasks.news("big") == []
        self.look(tasks, big=12)
        assert tasks.news("big")

    def test_a_look_is_bounded_and_keeps_what_it_did_not_come_to(self, tasks):
        self.look(tasks, a=12, b=13)
        tasks.news("b")
        times = iter([0.0, 1.0, 1.0, 400.0])
        scales = Scales(a=14, b=99)
        tasks.look(Folders("a", "b"), scales, 10, clock=lambda: next(times))
        assert scales.asked == [("a", largetasks.ONE_SECONDS)]
        assert tasks.news("a") and tasks.news("b") == [], "it was told, and nobody looked again"

    def test_finding_the_folders_and_measuring_them_share_the_time(self, tasks):
        clock, asked = [0.0], []

        class Slow(Folders):
            def folders_of(self, name, seconds):
                asked.append(seconds)
                clock[0] += 4
                return Own((Path(name),), whole=False)

        scales = Scales(big=12)
        tasks.look(Slow("big"), scales, 10, clock=lambda: clock[0])
        assert asked == [5.0] and scales.asked == [("big", 1.0)]
        assert tasks.news("big")[0].startswith("your temporary folder holds at least 12 GB"), (
            "not all of its folders were found")

    def test_one_nothing_could_be_measured_of_keeps_what_was_known(self, tasks):
        self.look(tasks, big=25)
        assert tasks.news("big")
        self.look(tasks, big=Size(0, whole=False))
        self.look(tasks, big=25)
        assert tasks.news("big") == [], "it was told of that already"

    def test_one_look_at_a_time_whoever_began_it(self, tasks, tmp_path):
        """The watcher that begins anew does not know of the look it began before (D11)."""
        inner = Scales(big=99)

        class During(Scales):
            def measured(self, folders, seconds):
                LargeTasks(tmp_path / "own").look(Folders("big"), inner, 10)
                return super().measured(folders, seconds)

        tasks.look(Folders("big"), During(big=12), 10)
        assert inner.asked == [] and tasks.news("big")[0].startswith("your temporary folder holds about 12")
        tasks.look(Folders("big"), inner, 10)
        assert inner.asked, "it is free again afterwards"

    def test_told_by_another_step_meanwhile_it_is_not_told_twice(self, tasks, monkeypatch):
        self.look(tasks, big=12)
        real, other = tasks._store.lock, LargeTasks(tasks._home)

        def lock(name):
            monkeypatch.setattr(tasks._store, "lock", real)
            assert other.news("big")
            return real(name)

        monkeypatch.setattr(tasks._store, "lock", lock)
        assert tasks.news("big") == []

    def test_the_program_puts_the_real_parts_together(self, monkeypatch, _no_real_oracle_home):
        asked = {}
        monkeypatch.setattr(LargeTasks, "look", lambda self, folders, scales, limit: asked.update(
            folders=type(folders).__name__, limit=limit))
        space_wiring.look_at_folders()
        assert asked == {"folders": "ClaudeCodeFolders", "limit": 10}


class TestTheHook:
    """What the host's hook adds to the next step of the conversation, and to no helper's."""

    def news(self, payload, told):
        from invariant.hosts import claude_code

        ctx = type("Ctx", (), {"folder_news": lambda self, name: told.pop(name, [])})()
        return claude_code._folder_news(payload, ctx)

    def test_the_conversation_itself(self):
        assert self.news({"session_id": "big"}, {"big": ["tidy"]}) == ["tidy"]

    def test_a_helper_is_not_told_and_uses_nothing_up(self):
        told = {"big": ["tidy"]}
        assert self.news({"session_id": "big", "agent_id": "a1"}, told) == [] and told

    def test_what_cannot_be_read_fails_no_step(self):
        from invariant.hosts import claude_code

        assert claude_code._folder_news({"session_id": "big"}, object()) == []

    def test_it_stands_behind_what_is_said_already(self):
        from invariant.hosts import claude_code

        first = claude_code._with_news({}, ["one"])
        both = claude_code._with_news(first, ["two"])
        assert both["hookSpecificOutput"]["additionalContext"] == "invariant: one\ninvariant: two"
        assert claude_code._with_news(first, []) is first

    @pytest.mark.parametrize("event, body", [
        ("post-tool-use", {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {}}),
        ("user-prompt-submit", {"prompt": "go on"})])
    def test_the_next_step_or_turn_brings_it_once(self, tmp_path, monkeypatch, capsys, event, body,
                                                  _no_real_oracle_home):
        import sys

        from invariant.cli.main import main

        root = make_project(tmp_path, "demo").root
        monkeypatch.chdir(root)
        LargeTasks(_no_real_oracle_home).look(Folders("host-1"), Scales(**{"host-1": 12}), 10)

        def step():
            monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(
                {"session_id": "host-1", "cwd": str(root), **body})))
            assert main(["hook", event]) == 0
            return capsys.readouterr().out

        assert "your temporary folder holds about 12 GB" in step()
        assert "temporary folder" not in step()


# -- the watcher's step -----------------------------------------------------------------


class Sky:
    """The free space as a test says it, and how often it was asked."""

    def __init__(self, gb, **limits) -> None:
        self.gb, self.limits, self.asked = gb, limits, 0

    def __call__(self) -> Space:
        self.asked += 1
        return free(self.gb, **self.limits)


def block() -> dict:
    return json.loads((home.invariant_home() / LEDGER_FILE).read_text())["space"]


class TestTheWatchersStep:
    @pytest.fixture
    def sky(self):
        return Sky(120)

    def watcher(self, sky, notifier=None, **more):
        return make_watcher(notifier, space=SpaceStep(sky, **more), clock=lambda: self.now,
                            log=self.logged.append)

    @pytest.fixture(autouse=True)
    def _fresh(self, tmp_path):
        self.now, self.logged = float(NOW), []
        make_project(tmp_path, "demo")

    def steps(self, watcher, sky, *gbs, every=5.0):
        for gb in gbs:
            sky.gb = gb
            self.now += every
            watcher.tick()

    def test_what_each_alert_says_and_opens(self, sky):
        told = RecordingNotifier()
        self.steps(self.watcher(sky, told), sky, 120, 86, 85, 44, 43, 60)
        assert [one.message for one in told.sent] == [
            "86 GB are free on your Mac. Under 50 GB no new task starts by itself.",
            "Only 44 GB are free on your Mac. No new task starts by itself until 50 GB are free."]
        assert {one.opens for one in told.sent} == {"/"} and all(one.sound for one in told.sent)

    def test_with_the_users_own_limits(self):
        told, sky = RecordingNotifier(), Sky(80, warn_below=90, starts_from=70)
        self.steps(self.watcher(sky, told), sky, 80, 65)
        assert ["Under 70 GB" in told.sent[0].message, "until 70 GB" in told.sent[1].message] == [
            True, True]

    def test_a_new_watcher_repeats_none(self, sky):
        told = RecordingNotifier()
        self.steps(self.watcher(sky, told), sky, 86)
        self.steps(self.watcher(sky, told), sky, 86, 85)
        assert len(told.sent) == 1
        assert block() == {"warn": {"at": self.now - 10, "clear": False}}

    def test_one_that_could_not_be_sent_stays_owed(self, sky):
        told = RecordingNotifier()
        told.fail = True
        watcher = self.watcher(sky, told)
        self.steps(watcher, sky, 86, 86)
        assert told.sent == [] and block() == {} and any("free space" in one for one in self.logged)
        told.fail = False
        self.steps(watcher, sky, 86, 86)
        assert len(told.sent) == 1

    def test_owed_and_no_longer_so_it_is_let_go(self, sky):
        told = RecordingNotifier()
        told.fail = True
        watcher = self.watcher(sky, told)
        self.steps(watcher, sky, 86)
        told.fail = False
        self.steps(watcher, sky, 130)
        assert told.sent == []

    def test_with_nobody_to_send_it_stays_owed_to_one_who_can(self, sky):
        self.steps(self.watcher(sky, None), sky, 86)
        told = RecordingNotifier()
        self.steps(self.watcher(sky, told), sky, 86)
        assert len(told.sent) == 1

    @pytest.mark.parametrize("kept", [None, [], "torn", {"warn": 4}, {"warn": {"at": True}},
                                      {"warn": {"at": "soon"}}])
    def test_a_ledger_that_says_something_else_has_said_nothing(self, sky, kept):
        path = home.invariant_home() / LEDGER_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": 1, "alerts": {}, "space": kept}))
        told = RecordingNotifier()
        self.steps(self.watcher(sky, told), sky, 86)
        assert len(told.sent) == 1

    def test_the_tick_lists_it_as_an_alert(self, sky):
        sky.gb = 86
        (found,) = self.watcher(sky, RecordingNotifier()).tick().alerts
        assert (found["project"], found["kind"], found["notified"]) == ("this Mac", "space", True)
        assert "86 GB" in found["detail"]

    def test_the_folders_are_looked_at_every_hour_and_at_once_when_it_gets_short(self, sky):
        looked = []
        watcher = self.watcher(sky, look=lambda: not looked.append(self.now))
        self.steps(watcher, sky, 120, 120, 120)
        assert len(looked) == 1
        self.steps(watcher, sky, 120, every=LOOK_SECONDS)
        assert len(looked) == 2
        self.steps(watcher, sky, 120, every=SHORTEST_SECONDS)
        self.steps(watcher, sky, 44, 44, 44)
        assert len(looked) == 3
        self.steps(watcher, sky, 80, 44)
        assert len(looked) == 3, "it was looked at just now"
        self.steps(watcher, sky, 80, 44, every=SHORTEST_SECONDS)
        assert len(looked) == 4

    def test_to_and_fro_around_the_limit_begins_few_looks_and_ends_none(self, sky):
        """Crossing 50 GB every half minute, with looks of two minutes each, for an hour."""
        begun, killed = [], []
        look = the_real_look()(lambda argv, **more: Going(begun, killed, lambda: self.now, 120),
                               clock=lambda: self.now)
        self.steps(self.watcher(sky, look=look), sky, *([49, 51] * 60), every=30.0)
        assert killed == [] and len(begun) <= 7
        assert all(later - before >= SHORTEST_SECONDS for before, later in pairwise(begun))

    def test_a_crossing_soon_after_a_look_is_made_up_once_the_ten_minutes_are_over(self, sky):
        looked = []
        watcher = self.watcher(sky, look=lambda: not looked.append(self.now))
        self.steps(watcher, sky, 120, 44)
        first = self.now - 5.0
        assert looked == [first]
        self.steps(watcher, sky, *[44] * 200)
        assert looked == [first, first + SHORTEST_SECONDS], "made up once, and at the first step it can be"

    def test_with_room_again_by_then_nothing_is_made_up(self, sky):
        looked = []
        watcher = self.watcher(sky, look=lambda: not looked.append(self.now))
        self.steps(watcher, sky, 120, 44, 80)
        self.steps(watcher, sky, *[80] * 200)
        assert len(looked) == 1

    def test_one_that_is_still_going_when_the_next_is_due_is_asked_for_again(self, sky):
        answers = [True, False, False, True, True]
        looked = []
        watcher = self.watcher(sky, look=lambda: looked.append(self.now) or answers.pop(0))
        self.steps(watcher, sky, 120)
        self.steps(watcher, sky, 120, every=LOOK_SECONDS)
        self.steps(watcher, sky, 120, 120, 120)
        assert len(looked) == 4 and answers == [True], "once it began, the next is due in an hour"

    def test_without_the_step_nothing_is_asked(self):
        assert make_watcher(None).tick().alerts == []

    def test_what_it_costs(self, sky, monkeypatch, tmp_path):
        """ADR-050: a step asks the system once, opens one file more, and starts no program."""
        monkeypatch.setattr(space_wiring, "disk", lambda: type("Disk", (), {
            "free": staticmethod(lambda: sky().free)})())
        config = home.user_config_path()
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text("storage: {warn_below: 90}\n")
        sky.gb = 86

        def opened(step) -> list[str]:
            watcher = make_watcher(RecordingNotifier(), space=step, clock=lambda: self.now)
            watcher.tick()
            seen, before = [], sky.asked
            with monkeypatch.context() as watched:
                for owner in (builtins, io):
                    watched.setattr(owner, "open", lambda file, *args, real=owner.open, **more: (
                        seen.append(str(file)), real(file, *args, **more))[1])
                watched.setattr(subprocess, "Popen", None)
                watcher.tick()
            assert sky.asked - before == (step is not None)
            return sorted(seen)

        without, with_ = opened(None), opened(SpaceStep(space_wiring.standing))
        more = [one for one in with_ if one not in without]
        assert set(more) <= {str(config)} and with_.count(str(config)) - without.count(str(config)) <= 1
        assert len(with_) - len(without) <= 1


class TestTheProgramThatLooks:
    """It is begun and left alone, one at a time (``space_wiring.FolderLook``)."""

    @pytest.fixture
    def begin(self):
        return the_real_look()

    def test_it_takes_no_argument_and_is_not_waited_for(self, begin):
        calls, program = [], Going([], [], lambda: 200.0, 0)
        look = begin(lambda argv, **more: calls.append((argv[1:], more["start_new_session"])) or program,
                     clock=lambda: 100.0)
        assert look() and look()
        assert calls == [(["-m", "invariant.cli.space_wiring"], True)] * 2 and program.killed == []

    def test_one_that_still_goes_is_left_alone_for_an_hour_and_then_ended(self, begin):
        now, begun, killed = [0.0], [], []
        look = begin(lambda argv, **more: Going(begun, killed, lambda: now[0], 1e9), clock=lambda: now[0])
        assert look() and begun == [0.0]
        for now[0] in (5.0, 600.0, 3600.0):
            assert not look(), "one is going"
        assert killed == [] and len(begun) == 1
        now[0] = 3601.0
        assert not look() and killed == [3601.0], "it is asked for again at the next step"
        now[0] = 3606.0
        assert look() and begun == [0.0, 3606.0]

    def test_one_that_does_not_end_when_it_is_told_to_holds_no_step(self, begin):
        """A program that waits for a disk that does not answer goes when that does (fault C): nobody waits."""
        now, begun, killed = [0.0], [], []
        look = begin(lambda argv, **more: Going(begun, killed, lambda: now[0], 1e9, dies=False),
                     clock=lambda: now[0])
        assert look()
        for now[0] in (4000.0, 4005.0):
            assert not look()
        assert len(begun) == 1 and killed == [4000.0, 4005.0]

    def test_one_that_cannot_be_started_is_said_and_the_next_is_due_in_an_hour(self, begin, capsys):
        def no(argv, **more):
            raise OSError("no such program")

        assert begin(no)() is True
        assert capsys.readouterr().err.count("no such program") == 1

    def test_one_that_goes_on_is_handed_to_the_watcher_that_runs_anew(self, begin, monkeypatch):
        """It is still this process's child. Nobody else could collect it, and any other child is another's."""
        monkeypatch.delenv(space_wiring.LOOK_ENV, raising=False)
        with (subprocess.Popen(["/bin/sh", "-c", "exit 3"]) as other,
              subprocess.Popen(["/bin/cat"], stdin=subprocess.PIPE) as program):
            before = begin(lambda argv, **more: program)
            assert before()
            before.hand_on()
            begun = []
            after = begin(lambda argv, **more: begun.append(argv) or Going([], [], lambda: 0.0, 1))
            assert space_wiring.LOOK_ENV not in os.environ, "nothing it begins is told the number"
            assert not after() and begun == [], "one is going, and no second beside it"
            program.stdin.close()
            until = time.monotonic() + 20
            while not after():
                assert time.monotonic() < until
                time.sleep(0.01)
            assert len(begun) == 1
            with pytest.raises(ChildProcessError):
                os.waitpid(program.pid, os.WNOHANG)
            assert other.wait() == 3, "whoever began the other one still has its exit"

    def test_one_that_had_ended_is_collected_and_not_handed_on(self, begin, monkeypatch):
        monkeypatch.delenv(space_wiring.LOOK_ENV, raising=False)
        for look in (begin(), begin(lambda argv, **more: Going([], [], lambda: 0.0, 0))):
            look() if look._start is not subprocess.Popen else None
            look.hand_on()
            assert space_wiring.LOOK_ENV not in os.environ

    @pytest.mark.parametrize("said", ["", "0", "-1", "1", "x", "999999999"])
    def test_a_number_that_is_no_look_of_its_own_holds_nothing(self, begin, monkeypatch, said):
        """0 and -1 would mean any child to the system."""
        monkeypatch.setenv(space_wiring.LOOK_ENV, said)
        begun = []
        look = begin(lambda argv, **more: begun.append(1) or Going([], [], lambda: 0.0, 1))
        assert look() and begun == [1]

    def test_a_handed_one_that_goes_for_too_long_is_ended(self, begin, monkeypatch):
        now = [0.0]
        with subprocess.Popen(["/bin/cat"], stdin=subprocess.PIPE) as program:
            monkeypatch.setenv(space_wiring.LOOK_ENV, str(program.pid))
            look = begin(lambda argv, **more: Going([], [], lambda: now[0], 1), clock=lambda: now[0])
            assert not look()
            now[0] = 3601.0
            assert not look()
            assert program.wait(20) == -9

    def test_it_ends_itself_after_an_hour_whoever_began_it(self, monkeypatch):
        """The watcher that begins anew knows no number of an earlier one's."""
        did = []
        monkeypatch.setattr(space_wiring.os, "nice", lambda by: did.append(("nice", by)))
        monkeypatch.setattr(space_wiring.signal, "alarm", lambda after: did.append(("ends", after)))
        monkeypatch.setattr(space_wiring, "look_at_folders", lambda: did.append("looks"))
        space_wiring.program()
        assert did == [("nice", 19), ("ends", 3600), "looks"]


class TestTheWiring:
    def test_what_is_free_against_the_users_limits(self, monkeypatch):
        config = home.user_config_path()
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text("storage: {starts_from: 60}\n")
        monkeypatch.setattr(space_wiring, "disk", lambda: type("D", (), {"free": lambda self: 55 * GB})())
        assert space_wiring.standing() == Space(55 * GB, Limits(starts_from=60))
        assert space_wiring.lacking() is None

    def test_a_file_nobody_can_read_leaves_the_usual_limits(self, monkeypatch):
        config = home.user_config_path()
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text("storage: [")
        assert space_wiring.limits() == Limits()

    def test_the_real_disk_is_the_users_own(self, monkeypatch):
        monkeypatch.undo()
        assert isinstance(space_wiring.disk(), HomeDisk)
