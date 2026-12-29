"""``core/kept``: kept by the text, kept by the stamp, never by a clock (DEC_ADR_050_D7)."""

from __future__ import annotations

import json
import os
import threading

import pytest

from invariant.core import kept
from invariant.core.errors import StateError
from invariant.core.kept import Kept, KeptStore, KeptStores, settled, stamp
from invariant.core.store import InertStore, JsonStore


class TestKept:
    def made(self, **more):
        asked = []

        def make(text):
            asked.append(text)
            if text == "bad":
                raise ValueError("no")
            return {"of": text, "list": [1]}

        return Kept(make, **more), asked

    def test_a_text_is_made_into_something_once_and_another_text_is_another(self):
        keep, asked = self.made()
        assert [keep.of("a")["of"], keep.of("b")["of"], keep.of("a")["of"]] == ["a", "b", "a"]
        assert asked == ["a", "b"]

    def test_nobody_can_change_what_the_next_one_gets(self):
        keep, _ = self.made()
        for _ in range(3):
            found = keep.of("a")
            assert found == {"of": "a", "list": [1]}
            found["list"].append(2)
            found["mine"] = True

    def test_an_error_is_not_kept(self):
        keep, asked = self.made()
        for _ in range(2):
            with pytest.raises(ValueError, match="no"):
                keep.of("bad")
        assert asked == ["bad", "bad"]

    def test_what_cannot_be_packed_is_made_each_time(self):
        made = []
        keep = Kept(lambda text: made.append(text) or threading.Lock())
        assert keep.of("a") is not keep.of("a")
        assert made == ["a", "a"]

    def test_it_lets_go_of_what_was_not_asked_for_longest(self):
        keep, asked = self.made(texts=2)
        for text in ("a", "b", "a", "c", "a", "b"):
            keep.of(text)
        assert asked == ["a", "b", "c", "b"]

    def test_it_holds_no_more_characters_than_it_may(self):
        keep, asked = self.made(characters=5000)
        for text in ("a" * 4000, "b" * 4000, "a" * 4000, "c" * 6000, "c" * 6000):
            keep.of(text)
        assert [text[0] for text in asked] == ["a", "b", "a", "c", "c"]

    def test_it_lets_go_of_what_many_askings_did_not_want(self):
        keep, asked = self.made(wanted=3)
        keep.of("gone")
        for _ in range(4):
            keep.of("a")
        assert len(keep) == 1
        keep.of("gone")
        assert asked == ["gone", "a", "gone"]

    def test_several_threads_ask_at_once(self):
        keep, _ = self.made(texts=8)
        wrong = []

        def ask(n):
            for turn in range(300):
                text = f"t{(n + turn) % 12}"
                if keep.of(text)["of"] != text:
                    wrong.append(text)

        threads = [threading.Thread(target=ask, args=(n,)) for n in range(6)]
        [one.start() for one in threads]
        [one.join() for one in threads]
        assert wrong == [] and len(keep) <= 8


class TestStamp:
    def test_none_where_there_is_no_file(self, tmp_path):
        assert stamp(tmp_path / "none") is None
        assert stamp(tmp_path) is None
        (tmp_path / "a").write_text("")
        assert stamp(tmp_path / "a" / "b") is None

    def test_a_write_of_the_same_size_that_keeps_the_old_time_is_seen(self, tmp_path):
        path = tmp_path / "a"
        path.write_text("one")
        os.utime(path, (1_000_000, 1_000_000))
        before = stamp(path)
        path.write_text("two")
        os.utime(path, (1_000_000, 1_000_000))
        assert path.stat().st_mtime == 1_000_000 and stamp(path) != before

    def test_another_file_put_in_its_place_with_its_time_is_seen(self, tmp_path):
        path, other = tmp_path / "a", tmp_path / "b"
        for one, text in ((path, "one"), (other, "two")):
            one.write_text(text)
            os.utime(one, (1_000_000, 1_000_000))
        before = stamp(path)
        os.replace(other, path)
        assert stamp(path) != before

    def test_a_file_that_just_changed_or_will_change_is_not_settled(self, tmp_path):
        path = tmp_path / "a"
        path.write_text("one")
        now = path.stat().st_ctime
        assert not settled(stamp(path), now + 1)
        assert settled(stamp(path), now + 3)
        assert not settled(stamp(path), now - 10)


@pytest.fixture(params=[InertStore, KeptStore])
def pair(request, tmp_path):
    """A store that writes, and one that reads what it wrote, by either way."""
    return JsonStore(tmp_path), request.param(tmp_path)


class TestReadsAsAnyStore:
    """The contract, which the kept store has whole."""

    def test_what_is_there_and_what_is_not(self, pair):
        writes, reads = pair
        writes.write("sessions/a.json", {"id": "a", "é": [1, 2.5, None, True]})
        for _ in range(2):
            assert reads.read("sessions/a.json") == {"id": "a", "é": [1, 2.5, None, True]}
            assert reads.read("sessions/b.json") is None
            assert reads.read("sessions/b.json", {"d": 1}) == {"d": 1}
            assert reads.read("sessions", "a folder") == "a folder"
            assert reads.list_ids("sessions") == ["a"]

    def test_a_record_of_nothing_is_no_missing_one(self, pair):
        writes, reads = pair
        writes.write("a.json", None)
        assert [reads.read("a.json", 7), reads.read("a.json", 7)] == [None, None]

    def test_what_is_made_of_a_record(self, pair):
        writes, reads = pair
        writes.write("a.json", {"n": 1})
        for _ in range(2):
            assert reads.made("a.json", "n", lambda found: found["n"]) == 1
            assert reads.made("b.json", "n", lambda found: found) is None
            with pytest.raises(KeyError):
                reads.made("a.json", "other", lambda found: found["other"])

    def test_a_broken_one_says_so_each_time_until_it_is_mended(self, pair, tmp_path):
        writes, reads = pair
        (tmp_path / "a.json").write_text("{")
        for _ in range(2):
            with pytest.raises(StateError, match=r"a.json is not valid JSON .* 'invariant state repair'"):
                reads.read("a.json")
        writes.write("a.json", [1])
        assert reads.read("a.json") == [1]

    def test_outside_of_the_root_is_refused(self, pair):
        with pytest.raises(StateError, match="escapes"):
            pair[1].read("../a.json")

    def test_a_change_and_an_end_are_seen_at_once(self, pair):
        writes, reads = pair
        for n in range(20):                                 # faster than a disk's clock may tick
            writes.write("a.json", {"n": n})
            assert reads.read("a.json") == {"n": n}
        writes.delete("a.json")
        assert reads.read("a.json") is None

    def test_it_is_a_store_also_while_it_holds_nothing(self, pair):
        """A domain makes a store that writes where it is handed none."""
        assert pair[1]

    def test_it_writes_nothing(self, pair, tmp_path):
        pair[1].write("a.json", {})
        assert list(tmp_path.iterdir()) == []


class TestKeptStore:
    def opened(self, monkeypatch):
        seen, loads = [], json.load
        monkeypatch.setattr(json, "load", lambda handle: seen.append(handle.name) or loads(handle))
        return seen

    def later(self, seconds=10.0):
        import time

        return lambda: time.time() + seconds

    def test_an_unchanged_record_is_opened_once(self, tmp_path, monkeypatch):
        JsonStore(tmp_path).write("a.json", {"n": [1]})
        reads, seen = KeptStore(tmp_path, clock=self.later()), self.opened(monkeypatch)
        for _ in range(3):
            found = reads.read("a.json")
            assert found == {"n": [1]}
            found["n"].append(2)
        assert len(seen) == 1

    def test_what_was_made_of_a_record_is_kept_by_its_stamp_too(self, tmp_path, monkeypatch):
        writes = JsonStore(tmp_path)
        writes.write("a.json", {"n": 1, "much": "more"})
        reads, seen = KeptStore(tmp_path, clock=self.later()), self.opened(monkeypatch)
        for _ in range(3):
            assert reads.made("a.json", "n", lambda found: found["n"]) == 1
            assert reads.made("a.json", "both", lambda found: (found["n"], found["much"])) == (1, "more")
        assert len(seen) == 2 and reads.held == 2
        writes.write("a.json", {"n": 2, "much": "more"})
        assert reads.made("a.json", "n", lambda found: found["n"]) == 2

    def test_one_that_just_changed_is_opened_each_time(self, tmp_path, monkeypatch):
        JsonStore(tmp_path).write("a.json", 1)
        reads, seen = KeptStore(tmp_path), self.opened(monkeypatch)
        assert [reads.read("a.json"), reads.read("a.json")] == [1, 1]
        assert len(seen) == 2

    def test_what_is_written_while_it_is_read_is_read_the_next_time(self, tmp_path, monkeypatch):
        writes = JsonStore(tmp_path)
        writes.write("a.json", "old")
        reads, loads = KeptStore(tmp_path, clock=self.later()), json.load

        def overtaken(handle):
            found = loads(handle)
            monkeypatch.setattr(json, "load", loads)
            writes.write("a.json", "new")
            return found

        monkeypatch.setattr(json, "load", overtaken)
        assert [reads.read("a.json"), reads.read("a.json")] == ["old", "new"]

    def test_it_lets_go_of_what_two_looks_did_not_ask_for(self, tmp_path, monkeypatch):
        writes = JsonStore(tmp_path)
        for name in "ab":
            writes.write(f"{name}.json", name)
        reads, seen = KeptStore(tmp_path, clock=self.later()), self.opened(monkeypatch)
        reads.read("a.json"), reads.read("b.json")
        for _ in range(3):
            reads.looked()
            reads.read("a.json")
        assert reads.held == 1 and len(seen) == 2


class TestKeptStores:
    def test_one_for_each_root_until_nobody_asks_for_it(self, tmp_path):
        stores = KeptStores()
        a, b = stores.of(tmp_path / "a"), stores.of(tmp_path / "b")
        assert stores.of(tmp_path / "a") is a and a is not b
        for _ in range(3):
            stores.looked()
            assert stores.of(tmp_path / "a") is a
        assert stores.of(tmp_path / "b") is not b

    def test_a_look_ends_for_each_of_them(self, tmp_path):
        JsonStore(tmp_path).write("a.json", 1)
        stores = KeptStores(clock=TestKeptStore().later())
        stores.of(tmp_path).read("a.json")
        for _ in range(3):
            stores.looked()
            stores.of(tmp_path)
        assert stores.of(tmp_path).held == 0


def test_no_command_and_no_gate_is_handed_a_kept_store():
    """What decides reads its records itself: only Oracle's long-lived readers are handed one."""
    from pathlib import Path

    package = Path(kept.__file__).parents[1]
    named = {path.relative_to(package).as_posix() for path in package.rglob("*.py")
             if "KeptStore" in path.read_text("utf-8")}
    assert named == {"core/kept.py", "oracle/scan.py", "cli/main.py"}
    text = (package / "cli" / "main.py").read_text("utf-8")
    assert text.count("KeptStores()") == 1
