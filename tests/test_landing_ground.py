"""What a moved base branch does to a session's change and to its verdicts.

The parts under ADR-046 increment 6 (DEC_ADR_046_D17, DEC_ADR_046_I6): ``core/git``
measures, ``core/verdicts`` says which verdicts still stand on the same ground.
``tests/test_adr_046_landing.py`` holds what a session sees of it.
"""

from __future__ import annotations

import subprocess

import pytest

from invariant.core import git, verdicts
from invariant.core.verdicts import Ground


def run(cwd, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)
    return done.stdout.strip()


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    run(root, "init", "-q", "-b", "main")
    run(root, "config", "user.name", "example")
    run(root, "config", "user.email", "example")
    commit(root, {"a.py": "1\n2\n3\n4\n5\n6\n", "b.bin": b"\0one", "gone.py": "g\n"})
    return root


def commit(root, files) -> str:
    for name, text in files.items():
        path = root / name
        if text is None:
            path.unlink()
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode())
    run(root, "add", "-A")
    run(root, "commit", "-qm", "c")
    return run(root, "rev-parse", "HEAD")


# -- what a change does to each file --------------------------------------------------


def test_a_change_is_the_lines_it_removes_and_adds_in_their_order(repo):
    start = run(repo, "rev-parse", "HEAD")
    end = commit(repo, {"a.py": "1\nTWO\n3\n4\n5\n6\n--- a\n", "new é.py": "n\n", "gone.py": None})
    change = git.own_change(repo, start, end)
    assert set(change) == {"a.py", "new é.py", "gone.py"}
    assert change["a.py"][1:] == ("-2", "+TWO", "+--- a")
    assert change["gone.py"][1:] == ("-g",) and change["new é.py"][1:] == ("+n",)


def test_a_change_moved_by_others_is_the_same_change(repo):
    start = run(repo, "rev-parse", "HEAD")
    run(repo, "checkout", "-qb", "ours")
    ours = commit(repo, {"a.py": "1\n2\n3\n4\n5\nSIX\n", "b.bin": b"\0two"})
    run(repo, "checkout", "-q", "main")
    onto = commit(repo, {"a.py": "0\n1\n2\n3\n4\n5\n6\n"})
    before = git.own_change(repo, start, ours)
    run(repo, "checkout", "-q", "ours")
    done = git.replay(repo, "main")
    assert done.ok and done.met == ()
    after = git.own_change(repo, onto, "HEAD")
    assert after == before


def test_a_file_without_lines_is_told_apart_by_its_content(repo):
    start = run(repo, "rev-parse", "HEAD")
    one = commit(repo, {"b.bin": b"\0two"})
    two = commit(repo, {"b.bin": b"\0three"})
    assert git.own_change(repo, start, one)["b.bin"] != git.own_change(repo, start, two)["b.bin"]


def test_what_git_cannot_read_is_no_answer(repo, tmp_path):
    head = run(repo, "rev-parse", "HEAD")
    assert git.own_change(repo, "0" * 40, head) is None
    assert git.changed_blobs(repo, "-x", head) is None
    assert git.line_moves(repo, "0" * 40, head, ["a.py"]) is None
    assert git.uncommitted_blobs(tmp_path) is None


def test_a_rebase_that_stops_is_undone_and_names_the_files(repo):
    run(repo, "checkout", "-qb", "ours")
    ours = commit(repo, {"a.py": "1\nours\n3\n4\n5\n6\n"})
    run(repo, "checkout", "-q", "main")
    commit(repo, {"a.py": "1\ntheirs\n3\n4\n5\n6\n"})
    run(repo, "checkout", "-q", "ours")
    done = git.replay(repo, "main")
    assert not done.ok and done.undone and done.met == ("a.py",) and done.said
    assert run(repo, "rev-parse", "HEAD") == ours and run(repo, "status", "--porcelain") == ""
    assert git.rebase(repo, "main")[0] is False


def test_uncommitted_files_are_named_as_git_would_commit_them(repo):
    assert git.uncommitted_blobs(repo) == {}
    (repo / "a.py").write_text("changed\n")
    (repo / "new.py").write_text("n\n")
    (repo / "gone.py").unlink()
    found = git.uncommitted_blobs(repo)
    assert found["gone.py"] is None and set(found) == {"a.py", "new.py", "gone.py"}
    start = run(repo, "rev-parse", "HEAD")
    run(repo, "add", "-A")
    run(repo, "commit", "-qm", "c")
    assert {n: new for n, (_old, new) in git.changed_blobs(repo, start, "HEAD").items()} == found


# -- where cited lines went -------------------------------------------------------------


@pytest.mark.parametrize(("now", "lines", "went"), [
    ("1\n2\n3\n4\n5\n6\n", (2, 3), (2, 3)),
    ("0\n1\n2\n3\n4\n5\n6\n", (2, 3), (3, 4)),       # something came above
    ("3\n4\n5\n6\n", (3, 4), (1, 2)),                 # something above went
    ("1\n2\n3\n4\n5\n6\n7\n", (5, 6), (5, 6)),       # something came below
    ("1\n2\nnew\n3\n4\n5\n6\n", (3, 4), (4, 5)),     # right above the range
    ("1\n2\n3\nnew\n4\n5\n6\n", (2, 3), (2, 3)),     # right below it
    ("1\n2\nnew\n3\n4\n5\n6\n", (2, 3), None),       # into its middle
    ("1\n2\nTHREE\n4\n5\n6\n", (2, 3), None),        # a cited line reads otherwise
    ("1\n2\n4\n5\n6\n", (2, 3), None),                # a cited line is gone
    ("ONE\n2\n3\n4\n5\nSIX\n", (2, 5), (2, 5)),
])
def test_where_a_cited_range_went(repo, now, lines, went):
    old = run(repo, "rev-parse", "HEAD")
    new = old if now == "1\n2\n3\n4\n5\n6\n" else commit(repo, {"a.py": now})
    moves = git.line_moves(repo, old, new, ["a.py", "gone.py"])
    assert verdicts.moved_range(*lines, moves.get("a.py", ())) == went


# -- which verdicts are carried over -------------------------------------------------------


def verdict(rule="r", cites=(("a.py", 2, 3, "A"),), **more):
    return {"rule": rule, "status": "pass", "tests": [], "na_condition": None, "note": "why",
            "citations": [{"path": p, "lines": [f, n], "blob": b} for p, f, n, b in cites],
            "ruleset": "R", "state": "reviewing", "surface": "cli", "point": "P0",
            "token": "t", "agent": "judge", "change": "c", **more}


def ground(**more):
    given = {"origin": "P0", "onto": "P1", "same": frozenset({"a.py", "b.py"}),
             "changed": frozenset(), "gone": frozenset(),
             "before": {"a.py": "A", "b.py": "B"}, "after": {"a.py": "A2", "b.py": "B"},
             "moves": {"a.py": ((0, 0, 1, 2),)}, **more}
    return Ground(**given)


def test_a_carried_verdict_keeps_everything_but_its_place():
    row = verdict()
    done = verdicts.carried_over([row], ground())
    (new,) = done.records
    assert done.judge_again == () and done.carried == ("r",)
    assert new["citations"] == [{"path": "a.py", "lines": [4, 5], "blob": "A2",
                                 "was": {"lines": [2, 3], "blob": "A"}}]
    assert new["point"] == "P1" and new["carried"] == {"from": "P0", "onto": "P1"}
    kept = {k: v for k, v in row.items() if k not in ("citations", "point")}
    assert {k: new[k] for k in kept} == kept
    assert row == verdict()  # the record it stands for is not touched


@pytest.mark.parametrize(("row", "moved"), [
    (verdict(cites=(("a.py", 2, 3, "A"),)), {"changed": frozenset({"a.py"}),
                                             "same": frozenset({"b.py"})}),
    (verdict(cites=(("a.py", 2, 3, "OLD"),)), {}),                      # stale before it
    (verdict(cites=(("a.py", 2, 3, "A"),)), {"gone": frozenset({"a.py"})}),  # none is left
    (verdict(cites=(("a.py", 2, 3, "A"), ("b.py", 1, 1, "OLD"))), {}),
    (verdict(cites=(("a.py", 2, 3, "A"),)), {"after": {"a.py": None}}),
    (verdict(cites=(), tests=["t"]), {"changed": frozenset({"b.py"})}),
    (verdict(cites=(), tests=["t"]), {"gone": frozenset({"b.py"})}),
    (verdict(cites=(), tests=["t"], point="EARLIER"), {}),
])
def test_a_verdict_whose_ground_moved_is_judged_again(row, moved):
    done = verdicts.carried_over([row], ground(**moved))
    assert done.records == () and done.judge_again == ("r",)


def test_a_citation_of_a_file_that_landed_with_another_task_is_dropped():
    row = verdict(cites=(("a.py", 2, 3, "A"), ("b.py", 1, 1, "B")))
    (new,) = verdicts.carried_over([row], ground(gone=frozenset({"a.py"}))).records
    assert [c["path"] for c in new["citations"]] == ["b.py"]


@pytest.mark.parametrize("row", [
    verdict(cites=(("b.py", 1, 1, "B"),)),       # the file reads as it did
    verdict(overturned="pass", status="fail"),   # the user's word is not the engine's to move
    verdict(cites=(), point=None),               # written before the key: read as before
    {"rule": "r", "citations": "damaged"}, {"rule": 3}, "damaged",
])
def test_a_verdict_nobody_has_to_move_is_left_alone(row):
    done = verdicts.carried_over([row], ground())
    assert done.records == () and done.judge_again == ()


def test_only_the_latest_word_on_a_rule_is_carried_and_a_fail_too():
    rows = [verdict(), verdict(status="fail", note="now")]
    (new,) = verdicts.carried_over(rows, ground()).records
    assert new["status"] == "fail" and new["note"] == "now"


def test_a_second_sync_carries_the_carried_one():
    (first,) = verdicts.carried_over([verdict()], ground()).records
    (second,) = verdicts.carried_over([verdict(), first], ground(
        origin="P1", onto="P2", before={"a.py": "A2"}, after={"a.py": "A3"})).records
    assert second["citations"][0]["lines"] == [6, 7]
    assert second["citations"][0]["was"] == {"lines": [4, 5], "blob": "A2"}


def test_the_engines_keys_are_dropped_on_the_way_back_and_refused_on_the_way_in():
    (new,) = verdicts.carried_over([verdict(after_sync="P1")], ground()).records
    again, problems = verdicts.resubmitted(new)
    assert problems == () and again.citations[0].first == 4
    for key in ("point", "after_sync", "carried"):
        assert verdicts.parse_entry({"rule": "r", "status": "pass", key: "x"})[1]
    assert verdicts.parse_entry(
        {"rule": "r", "status": "pass", "citations": new["citations"]})[1]


def test_the_files_a_carry_has_to_look_at():
    rows = [verdict(cites=(("old.py", 1, 1, "x"),)), verdict(),
            verdict(rule="s", cites=(("b.py", 1, 1, "B"), ("a.py", 1, 1, "A")))]
    assert verdicts.cited_files(rows) == ("a.py", "b.py")


def test_a_name_with_a_space_in_it_is_read_like_any_other(repo):
    start = run(repo, "rev-parse", "HEAD")
    end = commit(repo, {"a name.py": "n\n"})
    assert git.own_change(repo, start, end)["a name.py"][1:] == ("+n",)
    assert 1 in git.changed_lines(repo, start)["a name.py"]
