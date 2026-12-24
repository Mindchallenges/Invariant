"""ADR-046 increment 7: a file two tasks need, and a task that says its files first
(D13, D14, D15, D22, I7).

Over real repositories, real worktrees and invariant's own commands and hook. The one
thing said by the test and not by a command is that a batch is on (increment 8 builds
the command). ``tests/test_patch_between_copies.py`` holds what a patch may not be, and
``tests/test_adr_046_locks.py`` the order of the locks.
"""

from __future__ import annotations

import itertools
import json
import random
import threading

import pytest
from batch_project import BODY, Batch, changed_in, with_line
from test_adr_046_landing import STATUS, SYNC, Project, _judged, git
from test_bug_205_repro import OURS, STABLE, _line

from invariant.core import sharing as record
from invariant.core.errors import UsageError
from invariant.core.sharing import Sharing, Sign
from invariant.domains.landing import Window

SHARED = "shared.py"
A_LINE, B_LINE = "a's own line", "b's own line"
OF_A = with_line(BODY, 2, A_LINE)
OF_B = with_line(BODY, 15, B_LINE)
BOTH = with_line(OF_A, 16, B_LINE)


@pytest.fixture
def batch(tmp_path, monkeypatch):
    return Batch(tmp_path, monkeypatch)


@pytest.fixture
def two(batch):
    """A changed the file first, B needs it too."""
    a, b = batch.task("numbers", "numbers.py"), batch.task("parts", "parts.py")
    batch.edits(a, SHARED, OF_A)
    return batch, a, b


def offered(batch, b, *tests) -> str:
    [asked] = batch.ask(b, SHARED)
    batch.edits(b, SHARED, OF_B)
    for name in tests:
        batch.write(b, name, "def test_b(): pass\n")
    batch.patched(b, "offer", *(["--tests", *tests] if tests else []))
    return asked["id"]


# -- who holds a file ------------------------------------------------------------------


def test_the_first_to_change_a_file_holds_it(two):
    batch, a, b = two
    refused = batch.tries(b, SHARED)
    assert "session.shared_file_asked" in refused
    assert 'belongs to another running task, "numbers"' in refused
    assert f'invariant session patch ask {SHARED} --why "<one line>"' in refused
    assert batch.tries(a, SHARED) is None and batch.tries(b, "other.py") is None


def test_a_declared_part_is_held_before_it_is_changed(batch):
    batch.task("numbers", "src/numbers/")
    b = batch.task("parts", "parts.py")
    assert batch.tries(b, "src/numbers/count.py")
    assert batch.tries(b, "SRC/Numbers/Count.py")
    assert batch.tries(b, "src/numbers.py") is None


def test_a_session_started_by_hand_is_under_the_same_guard(batch):
    a, hand = batch.task("numbers", "numbers.py"), batch.by_hand("hand")
    batch.edits(hand, SHARED, OF_B)
    assert batch.tries(a, SHARED) and batch.tries(hand, "numbers.py")


def test_what_a_session_by_hand_had_changed_is_its_own_when_the_batch_begins(tmp_path, monkeypatch):
    batch = Batch(tmp_path, monkeypatch, on=False)
    hand = batch.by_hand("hand")
    batch.write(hand, SHARED, OF_A)
    batch.commit(hand, "in a commit")
    batch.write(hand, "other.py", OF_A)
    batch.write(hand, "new.py", "n = 1\n")
    batch.ctx.sharing.switch_on()
    b = batch.task("parts", "parts.py")
    assert all(batch.tries(b, name) for name in (SHARED, "other.py", "new.py"))


def test_the_running_tasks_of_the_queue_are_taken_in_with_their_parts(tmp_path, monkeypatch):
    batch = Batch(tmp_path, monkeypatch, on=False)
    a = batch.task("numbers", "numbers.py")
    says_nothing = batch.task("look")
    batch.write(says_nothing, SHARED, OF_A)
    batch.ctx.sharing.switch_on()
    shared = batch.ctx.sharing.look()
    entries = batch.entries()
    by_ref = {e.ref: e.id for e in entries.values()}
    assert shared.tasks[by_ref["numbers"]].parts == ("numbers.py",)
    assert shared.tasks[by_ref["look"]].by_itself
    assert shared.holder(SHARED).key == by_ref["look"]
    assert "nobody has said which files" in "".join(
        batch.ctx.sharing.turn_lines(batch.sid(says_nothing)))
    with pytest.raises(UsageError, match="side by side already"):
        batch.ctx.sharing.switch_on()
    assert batch.tries(a, SHARED)


def test_a_project_in_a_folder_of_its_repository(tmp_path, monkeypatch):
    batch = InFolder(tmp_path, monkeypatch)
    a, b = batch.task("numbers", "numbers.py"), batch.task("parts", "parts.py")
    batch.edits(a, SHARED, OF_A)
    assert batch.record["batch"]["folder"] == "app"
    patch = offered(batch, b)
    assert batch.standing(patch)["files"] == [SHARED]
    batch.patched(a, "apply", patch)
    assert (a / SHARED).read_text() == BOTH
    assert f"app/{SHARED}" in batch.session_record(batch.sid(a)).files
    # What lies beside the project's folder is nobody's here.
    assert batch.tries(b, "../beside.txt") is None
    batch.write(b, "third.py", OF_A)
    batch.tries(a, "third.py")
    batch.commit(b, "the work of b")
    assert "third.py, which" in batch.holds(b) and "app/third.py" not in batch.holds(b)


class InFolder(Batch):
    """The same project one folder down in its repository."""

    def __init__(self, root, monkeypatch) -> None:
        super().__init__(root, monkeypatch, on=False)
        git(self.root, "rm", "-rq", "--cached", ".")
        (self.root / "app").mkdir()
        for path in list(self.root.iterdir()):
            if path.name not in (".git", "app"):
                path.rename(self.root / "app" / path.name)
        self.root = self.root / "app"
        self.commit(self.root.parent, "one folder down")
        self.ctx.sharing.switch_on()

    def isolated(self, sid):
        self.must(self.root, "session", "isolate", "--execute", "--id", sid)
        [tree] = [type(self.root)(p) / "app" for p in self.worktrees() if p.endswith(f"-{sid}")]
        self.must(tree, "session", "transition", "working")
        self.must(tree, "pipeline", "start", "--task", sid)
        return tree

    def sid(self, tree):
        return super().sid(tree.parent)


def test_a_common_file_is_held_by_nobody(tmp_path, monkeypatch):
    batch = Batch(tmp_path, monkeypatch, oracle={"chain": {"common_files": [SHARED]}})
    a, b = batch.task("numbers", "numbers.py"), batch.task("parts", "parts.py")
    batch.edits(a, SHARED, OF_A)
    assert batch.tries(b, SHARED) is None
    said = batch.patched(b, "ask", SHARED, "--why", "a line")
    assert said["patches"] == [] and "common file" in said["told"][0]


def test_of_two_who_reach_for_a_free_file_at_once_one_gets_it(batch):
    a, b = batch.task("numbers", "numbers.py"), batch.task("parts", "parts.py")
    reached = [batch.ctx.sharing.reach(batch.session_record(batch.sid(t)), t / SHARED)
               for t in (a, b)]
    assert [r.kind for r in reached] == ["own", "held"]


def test_of_many_who_reach_for_it_in_the_same_moment_one_gets_it(batch):
    trees = [batch.task(ref, f"{ref}.py") for ref in ("aa", "bb", "cc")]
    ready, found = threading.Barrier(6), []

    def reach(tree):
        sharing, session = batch.ctx.sharing, batch.session_record(batch.sid(tree))
        ready.wait()
        found.append((sharing.reach(session, tree / SHARED).kind, batch.sid(tree)))

    threads = [threading.Thread(target=reach, args=(t,)) for t in trees * 2]
    [t.start() for t in threads], [t.join() for t in threads]
    assert len({sid for kind, sid in found if kind == "own"}) == 1
    assert sorted(kind for kind, _ in found) == ["held"] * 4 + ["own"] * 2


@pytest.mark.parametrize("end", ["lands", "ends"])
def test_a_file_is_free_again_when_its_holder_has_landed_or_ended(two, end):
    batch, a, b = two
    if end == "lands":
        batch.commit(a, "the work of a")
        batch.tested(a)
        batch.lands(a)
    else:
        batch.must(a, "session", "transition", "abandoned", "--reason", "dropped")
    assert batch.tries(b, SHARED) is None


def test_a_start_whose_part_is_taken_does_not_happen(two):
    batch, _a, _b = two
    entry = batch.queued("look", SHARED)
    before = batch.record
    with pytest.raises(UsageError, match=r"shared\.py.*numbers"):
        batch.ctx.sharing.start(entry)
    assert batch.record == before


# -- every move of the drawing ----------------------------------------------------------


def test_a_change_of_two_tasks_lands_once_in_the_first_ones_commit(two):
    batch, a, b = two
    patch = offered(batch, b, "tests/test_b.py")
    assert batch.standing(patch)["state"] == "offered"
    taken = batch.patched(a, "apply", patch)
    assert taken["patch"]["state"] == "applied"
    assert (a / SHARED).read_text() == BOTH
    assert (a / "tests/test_b.py").is_file()
    assert {SHARED, "tests/test_b.py"} <= set(batch.session_record(batch.sid(a)).files)

    batch.commit(a, "the work of a, with a change of parts")
    batch.tested(a, "tests/test_app.py", "tests/test_b.py")
    batch.write(b, "parts.py", "p = 1\n")
    batch.commit(b, "the work of b")
    batch.tested(b)
    assert "lands after" in batch.holds(b)
    batch.lands(a)
    assert batch.standing(patch)["state"] == "landed"

    batch.lands(b)
    main = batch.root
    assert (main / SHARED).read_text() == BOTH
    assert git(main, "log", "--format=%s", "-2").splitlines() == [
        "the work of b", "the work of a, with a change of parts"]
    assert changed_in(main) == {"parts.py"}
    assert changed_in(main, "HEAD~1") == {SHARED, "tests/test_b.py"}


def test_the_sender_may_send_a_newer_version_until_it_is_taken(two):
    batch, a, b = two
    patch = offered(batch, b)
    batch.edits(b, SHARED, with_line(OF_B, 16, "and one more"))
    batch.patched(b, "offer", patch)
    batch.patched(a, "apply", patch)
    assert "and one more" in (a / SHARED).read_text()
    assert batch.patch(b, "offer", patch).code == 2
    # What it changes from here on it lands itself.
    assert batch.tries(b, SHARED) is None


def test_the_holder_declines_and_the_other_lands_it_itself(two):
    batch, a, b = two
    patch = offered(batch, b)
    batch.patched(a, "decline", patch, "--why", "it does not fit what I am doing")
    assert batch.standing(patch)["reason"] == "it does not fit what I am doing"
    assert batch.tries(b, SHARED) is None
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    batch.commit(b, "the work of b")
    batch.tested(b)
    batch.lands(b)
    assert (batch.root / SHARED).read_text() == BOTH
    assert changed_in(batch.root) == {SHARED}


def test_the_holder_makes_the_same_change_in_its_own_words(two):
    batch, a, b = two
    patch = offered(batch, b)
    batch.write(a, SHARED, with_line(OF_A, 16, "b's line, in a's words"))
    assert batch.patched(a, "apply", patch, "--adapted")["patch"]["adapted"] is True
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    batch.commit(b, "the work of b")
    batch.tested(b)
    batch.must(b, "session", "turn")
    said = batch.run(b, "session", "sync")
    assert said.code == 2 and "shared with another task" in said.err
    git(b, "checkout", "-q", "HEAD~1", "--", SHARED)
    batch.write(b, "parts.py", "p = 1\n")
    git(b, "add", "-A")
    git(b, "commit", "-q", "--amend", "--no-edit")
    batch.lands(b)
    assert "b's line, in a's words" in (batch.root / SHARED).read_text()


def test_the_sender_does_not_need_it_after_all(two):
    batch, a, b = two
    patch = offered(batch, b)
    batch.patched(b, "withdraw", patch)
    assert batch.standing(patch)["state"] == "withdrawn"
    assert batch.holds(a) == "" and batch.tries(b, SHARED)
    assert batch.patch(a, "apply", patch).code == 2


def test_who_took_its_need_back_lands_when_it_likes(two):
    batch, _a, b = two
    [asked] = batch.ask(b, SHARED)
    batch.write(b, "parts.py", "p = 1\n")
    batch.commit(b, "the work of b")
    batch.tested(b)
    assert "lands after" in batch.holds(b)
    batch.patched(b, "withdraw", asked["id"])
    assert batch.holds(b) == ""
    batch.lands(b)


def test_a_need_that_was_only_asked_does_not_hold_the_holder(two):
    batch, a, b = two
    [asked] = batch.ask(b, SHARED)
    assert batch.holds(a) == ""
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    standing = batch.standing(asked["id"])
    assert (standing["state"], standing["reason"]) == ("declined", "numbers landed first")
    assert batch.holds(b) == "" and batch.tries(b, SHARED) is None


def test_an_offer_holds_the_holders_landing_until_it_is_answered(two):
    batch, a, b = two
    patch = offered(batch, b)
    batch.commit(a, "the work of a")
    batch.tested(a)
    held = batch.holds(a)
    assert patch in held and f"invariant session patch show {patch}" in held
    assert batch.run(a, "session", "review").code == 1


@pytest.mark.parametrize("answer", ["asked", "offered", "applied"])
def test_a_holder_that_ends_leaves_the_other_able_to_land(two, answer):
    batch, a, b = two
    patch = offered(batch, b) if answer != "asked" else batch.ask(b, SHARED)[0]["id"]
    if answer == "asked":
        batch.edits(b, SHARED, OF_B)
    if answer == "applied":
        batch.patched(a, "apply", patch)
    batch.must(a, "session", "transition", "abandoned", "--reason", "dropped")
    standing = batch.standing(patch)
    assert standing["state"] == "declined" and "ended without landing" in standing["reason"]
    # It holds the file now, and waits for nobody.
    third = batch.task("look", "look.py")
    assert batch.tries(third, SHARED)
    batch.commit(b, "the work of b")
    batch.tested(b)
    batch.lands(b)
    assert changed_in(batch.root) == {SHARED}


def test_an_offer_to_one_who_is_landing_already_is_declined_at_once(two):
    batch, a, b = two
    [asked] = batch.ask(b, SHARED)
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.must(a, "session", "turn")
    batch.edits(b, SHARED, OF_B)
    said = batch.patched(b, "offer")
    assert (said["patch"]["state"], said["patch"]["reason"]) == ("declined", "already landing")
    batch.lands(a)
    batch.commit(b, "the work of b")
    batch.tested(b)
    batch.lands(b)
    assert (batch.root / SHARED).read_text() == BOTH
    assert asked["id"] == said["patch"]["id"]


def test_no_move_beside_the_drawings():
    """Each command in each state: legal exactly where the drawing has an arrow."""
    arrows = {"asked": {"offer", "withdraw"}, "offered": {"offer", "apply", "decline", "withdraw"},
              "applied": set(), "declined": set(), "landed": set(), "withdrawn": set()}
    for state, legal in arrows.items():
        for move in ("offer", "apply", "decline", "withdraw"):
            shared = _record({"A": ["a.py"], "B": ["b.py"]})
            [patch] = shared.ask("B", ["a.py"], "why", 1.0).patches
            _bring_to(shared, patch.id, state)
            assert shared.patches[patch.id].state == state
            how = _moves(shared, patch.id)[move]
            if move in legal:
                how()
            else:
                with pytest.raises(UsageError):
                    how()


def _moves(shared, patch):
    return {"offer": lambda: shared.offer("B", patch, tests=(), run=None, landing=False, now=2.0),
            "apply": lambda: shared.apply("A", patch, adapted=False, runs=0, now=2.0),
            "decline": lambda: shared.decline("A", patch, "no"),
            "withdraw": lambda: shared.withdraw("B", patch)}


def _bring_to(shared, patch, state):
    moves = _moves(shared, patch)
    for move in {"offered": ["offer"], "applied": ["offer", "apply"],
                 "declined": ["offer", "decline"], "withdrawn": ["withdraw"],
                 "landed": ["offer", "apply"]}.get(state, []):
        moves[move]()
    if state == "landed":
        shared.over("A", landed=True)


def test_only_the_two_sides_of_a_patch_may_move_it(two):
    batch, a, b = two
    third = batch.task("look", "look.py")
    patch = offered(batch, b)
    for tree, argv in ((b, ("apply", patch)), (b, ("decline", patch, "--why", "x")),
                       (a, ("offer", patch)), (a, ("withdraw", patch)), (third, ("apply", patch))):
        said = batch.patch(tree, *argv)
        assert said.code == 2, (argv, said)
    assert batch.standing(patch)["state"] == "offered"


# -- the holder's pipeline ----------------------------------------------------------------


def test_in_review_the_holder_goes_back_to_its_build_state(two):
    batch, a, b = two
    patch = offered(batch, b)
    batch.must(a, "pipeline", "start", "--methodology", "chore", "--task", "a")
    batch.must(a, "pipeline", "advance", "reviewing")
    said = batch.patched(a, "apply", patch)
    assert said["pipeline"] == "doing"
    assert "doing" in batch.must(a, "pipeline", "status").out


def test_in_its_landing_state_the_holder_takes_no_more(two):
    batch, a, b = two
    batch.ask(b, SHARED)
    batch.edits(b, SHARED, OF_B)
    batch.commit(a, "the work of a")
    batch.must(a, "pipeline", "start", "--methodology", "chore", "--task", "a")
    batch.must(a, "pipeline", "advance", "reviewing")
    batch.tested(a)
    batch.must(a, "pipeline", "advance", "committed", "--force", "--reason", "no agents here")
    batch.must(a, "session", "plan", "add", "the next one")
    # Between two deliverables it is not landing.
    assert batch.patched(b, "offer")["patch"]["state"] == "offered"
    batch.must(a, "session", "plan", "done", "1")
    said = batch.patched(b, "offer")["patch"]
    assert (said["state"], said["reason"]) == ("declined", "already landing")


def test_a_patch_is_tested_before_it_lands(two):
    batch, a, b = two
    batch.tested(a)
    patch = offered(batch, b, "tests/test_b.py")
    batch.patched(a, "apply", patch)
    batch.commit(a, "the work of a")
    assert "since it was taken" in batch.holds(a)
    batch.tested(a)
    held = batch.holds(a)
    assert "tests/test_b.py" in held and "--selector tests/test_b.py" in held
    batch.tested(a, "tests/test_b.py", "tests/test_app.py")
    assert batch.holds(a) == ""


# -- the order never turns round ------------------------------------------------------------


def test_the_one_ahead_takes_over_a_file_of_the_one_behind(two):
    batch, a, b = two
    batch.edits(b, "other.py", OF_B)
    batch.ask(b, SHARED)
    [turned] = batch.ask(a, "other.py")
    assert turned["asker"] == batch.key(b) and turned["holder"] == batch.key(a)
    assert batch.tries(a, "other.py") is None
    assert "send your change" in batch.edits(b, "parts.py", "p = 1\n")
    batch.patched(b, "offer", turned["id"])
    batch.patched(a, "apply", turned["id"])
    assert (a / "other.py").read_text() == OF_B
    assert batch.holds(a) == ""


def test_the_one_ahead_never_waits_for_a_change_that_does_not_come(two):
    batch, a, b = two
    batch.edits(b, "other.py", OF_B)
    batch.ask(b, SHARED)
    batch.ask(a, "other.py")
    batch.edits(a, "other.py", OF_A)
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    assert (batch.root / "other.py").read_text() == OF_A


def test_with_three_the_file_goes_to_the_one_ahead_and_the_middle_is_not_asked(batch):
    a, b, c = (batch.task(ref, f"{ref}.py") for ref in ("aa", "bb", "cc"))
    batch.edits(a, SHARED, OF_A)
    batch.edits(b, "other.py", OF_A)
    batch.edits(c, "third.py", OF_A)
    batch.ask(b, SHARED)
    batch.ask(c, "other.py")
    [turned] = batch.ask(a, "third.py")
    assert (turned["asker"], turned["holder"]) == (batch.key(c), batch.key(a))
    assert "bb" not in json.dumps(turned)


def test_a_file_taken_over_through_a_third_keeps_its_order_when_that_one_ends():
    shared = _record({k: [f"{k.lower()}.py"] for k in "ABC"})
    shared.ask("B", ["a.py"], "why", 1.0)
    shared.ask("C", ["b.py"], "why", 1.0)
    shared.ask("A", ["c.py"], "why", 1.0)
    shared.over("B", landed=False)
    assert [t.key for t in shared.before("C")] == ["A"] and not shared.before("A")
    assert shared.holder("c.py").key == "A"
    shared.over("A", landed=True)
    assert shared.holder("c.py").key == "C" and not shared.before("C")


def _record(tasks: dict[str, list[str] | None]) -> Sharing:
    shared = Sharing.begun(now=0.0)
    for place, (key, parts) in enumerate(tasks.items(), 1):
        shared.start(key, name=key.lower(), parts=parts, place=place, looking=False, now=0.0)
        shared.bound(key, f"s-{key}")
    return shared


def _circle(shared: Sharing) -> bool:
    left = set(shared.tasks)
    while left:
        first = [k for k in left if not {t.key for t in shared.before(k)} & left]
        if not first:
            return True
        left -= set(first)
    return False


FOUR = {k: [f"{k.lower()}.py"] for k in "ABCD"}
ASKS = [(s, h) for s in FOUR for h in FOUR if s != h]


def test_no_order_of_three_requests_among_four_tasks_makes_a_circle():
    for asks in itertools.product(ASKS, repeat=3):
        shared = _record(FOUR)
        for who, whose in asks:
            shared.ask(who, [f"{whose.lower()}.py"], "why", 1.0)
        assert not _circle(shared), asks
        assert any(not shared.before(k) for k in shared.tasks), asks


@pytest.mark.parametrize("seed", range(40))
def test_no_order_of_anything_leaves_nobody_able_to_land(seed):
    """Requests, answers, ends and landings in any order, over many files."""
    choose = random.Random(seed)
    shared = _record(FOUR)
    files = [f"{k.lower()}.py" for k in FOUR] + ["free1.py", "free2.py"]
    while shared.tasks:
        key = choose.choice(sorted(shared.tasks))
        what = choose.choice(["ask", "ask", "reach", "offer", "apply", "decline", "withdraw", "land", "end"])
        try:
            if what == "ask":
                shared.ask(key, choose.sample(files, choose.randint(1, 3)), "why", 1.0)
            elif what == "reach":
                shared.reach(key, choose.choice(files))
            elif what == "end" and choose.random() < 0.2:
                shared.over(key, landed=False)
            elif what == "land" and not shared.before(key) and not shared.owed_by(key):
                shared.over(key, landed=True)
            elif shared.patches:
                patch = choose.choice(sorted(shared.patches))
                _moves_of(shared, key, patch)[what]() if what in _MOVES else None
        except UsageError:
            pass
        assert not _circle(shared)
        # Nobody waits for a task it needs nothing of any more.
        assert all(any(p.asker == later and p.holder == earlier and p.state != "withdrawn"
                       for p in shared.patches.values()) for later, earlier in shared.after)
        for file in files:
            holder = shared.holder(file)
            assert holder is None or holder.key in shared.tasks
        if shared.tasks:
            ahead = [k for k in shared.tasks if not shared.before(k)]
            assert ahead
            # What holds one of those is its own to answer.
            assert all(p.holder == k for k in ahead for p in shared.owed_by(k))


_MOVES = {"offer", "apply", "decline", "withdraw"}


def _moves_of(shared, key, patch):
    return {"offer": lambda: shared.offer(key, patch, tests=(), run=None, landing=False, now=2.0),
            "apply": lambda: shared.apply(key, patch, adapted=False, runs=0, now=2.0),
            "decline": lambda: shared.decline(key, patch, "no"),
            "withdraw": lambda: shared.withdraw(key, patch)}


@pytest.mark.parametrize("seed", range(30))
def test_a_session_that_is_bound_late_brings_what_it_asked_and_no_circle(seed):
    """A session heard of under its own name before the step has seen which entry it runs."""
    choose = random.Random(seed)
    shared = _record({k: FOUR[k] for k in "ABC"})
    shared.start("D", name="d", parts=["d.py"], place=4, looking=False, now=0.0)
    shared.joined("s-D", "somebody", 1.0)
    keys = ["A", "B", "C", "s-D"]
    for _ in range(6):
        whose = choose.choice("abcd") + ".py"
        shared.ask(choose.choice(keys), [whose, "free.py"], "why", 1.0)
    theirs = {p.id for p in shared.patches.values() if "s-D" in (p.asker, p.holder)}
    shared.bound("D", "s-D")
    assert "s-D" not in shared.tasks and shared.task_of("s-D").key == "D"
    assert "s-D" not in json.dumps(shared.to_dict()["patches"])
    assert theirs <= {p.id for p in shared.patches.values() if "D" in (p.asker, p.holder)}
    assert not _circle(shared) and "s-D" not in shared.files.values()
    assert not any(p.asker == p.holder and p.open for p in shared.patches.values())


def test_a_citation_of_a_change_that_landed_with_another_task_is_dropped(tmp_path):
    """D17: the sender's verdict on the shared file falls away, what it cites elsewhere stays."""
    cited = _line(OURS, "return 42")
    done = _judged(
        tmp_path / "both", {"app.py": OURS}, SYNC, STATUS, ours={"helper.txt": "h = 1\n"},
        verdict=("guidelines", "verdict", STABLE, "--status", "pass",
                 "--cite", "app.py", cited, cited, "--cite", "helper.txt", "1", "1"))
    assert done["sync"].document["verdicts"] == {"carried": [STABLE], "judge_again": []}
    row = done["status"].document["evidence"]["verdicts"][-1]
    assert [c["path"] for c in row["citations"]] == ["helper.txt"]


def test_a_verdict_that_cites_only_what_landed_with_another_task_is_judged_again(tmp_path):
    cited = _line(OURS, "return 42")
    done = _judged(
        tmp_path / "one", {"app.py": OURS}, SYNC, ours={"helper.txt": "h = 1\n"},
        verdict=("guidelines", "verdict", STABLE, "--status", "pass",
                 "--cite", "app.py", cited, cited))
    assert done["sync"].document["verdicts"] == {"carried": [], "judge_again": [STABLE]}


def test_a_continuation_keeps_its_task_and_does_not_look_again(two):
    batch, _a, b = two
    batch.ask(b, SHARED)
    before = batch.ctx.sharing.look()
    batch.ctx.sharing.follow({"Q99": batch.sid(b)})
    after = batch.ctx.sharing.look()
    assert after.tasks.keys() == before.tasks.keys() and after.after == before.after


def test_session_status_says_whom_it_waits_for_and_what_for(two):
    batch, a, b = two
    batch.ask(b, SHARED)
    batch.must(a, "session", "report", "--outcome", "needs-user")
    said = batch.must(b, "session", "status").out
    assert "lands after  numbers, which waits for you" in said
    assert batch.must(b, "session", "status", "--json").json["sharing"]["after"] == ["numbers"]


def test_a_session_that_lands_after_another_joins_no_line(two):
    batch, a, b = two
    batch.write(b, "parts.py", "p = 1\n")
    batch.commit(b, "the work of b")
    batch.must(b, "session", "turn")
    batch.ask(b, SHARED)
    said = batch.run(b, "session", "turn", "--json")
    assert said.code == 1 and said.json["after"] == ["numbers"] and "numbers" in said.err
    assert "its place is kept" not in said.err and "it has no place yet" in said.err
    assert "once that task has landed: invariant session turn --wait 9" in said.err
    # It gave up the place it had, and blocks nobody.
    assert batch.landing().show().holder is None
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    assert batch.must(b, "session", "turn", "--json").json["after"] == []


def test_one_that_lands_after_two_is_told_to_wait_for_both():
    from types import SimpleNamespace

    from invariant.cli.commands.session import turn_command
    from invariant.domains.landing import Turn

    said = []
    landing = SimpleNamespace(wait=lambda session, minutes: Turn(after=("numbers", "parts")))
    args = SimpleNamespace(wait=None, show=False, give_back=False)
    assert turn_command(args, session=None, landing=landing, emit=lambda *_: 0, say=said.append,
                        refuse=UsageError) == 1
    assert "lands after numbers and parts" in said[0]
    assert "it has no place yet. Run it again once those tasks have landed" in said[0]


# -- what the hook does not see -----------------------------------------------------------------


def test_a_change_through_the_shell_is_found_at_the_landing(two):
    batch, _a, b = two
    batch.write(b, SHARED, OF_B)
    batch.commit(b, "the work of b")
    batch.tested(b)
    held = batch.holds(b)
    assert SHARED in held and f"patch ask {SHARED}" in held
    batch.ask(b, SHARED)
    assert "patch ask" not in batch.holds(b)


def test_a_record_that_cannot_be_read_lets_the_edit_through_and_holds_the_landing(two):
    batch, _a, b = two
    (batch.store.root / "sharing.json").write_text("{half a rec")
    out = batch.hook("pre-tool-use", b, SHARED)
    assert out.get("permissionDecision") != "deny"
    assert "sharing.json" in out["additionalContext"]
    batch.write(b, "parts.py", "p = 1\n")
    batch.commit(b, "the work of b")
    assert "cannot be read" in batch.holds(b)
    assert batch.run(b, "session", "review").code == 1


# -- a task that says its files first --------------------------------------------------------------


def looking(batch, ref: str) -> tuple[str, str]:
    entry = batch.queued(ref)
    return entry, batch.started(entry)


def parts(batch, sid: str, *argv: str):
    return batch.run(batch.root, "session", "parts", "--id", sid, "--wait", "0", *argv)


def test_a_looking_session_makes_no_worktree_before_it_has_answered(batch):
    entry, sid = looking(batch, "look")
    said = batch.run(batch.root, "session", "isolate", "--execute", "--id", sid)
    assert said.code == 1 and "session.parts_declared" in said.err
    assert "invariant session parts" in said.err
    assert len(batch.worktrees()) == 1 and not git(batch.root, "branch", "--list", "session/*")
    kept = parts(batch, sid, "look.py", "--json")
    assert kept.code == 0 and kept.json["answer"] == "keep"
    assert batch.entries()[entry].parts == ["look.py"]
    tree = batch.isolated(sid)
    assert batch.tries(tree, "look.py") is None
    assert batch.tries(batch.task("numbers", "numbers.py"), "look.py")


def test_session_start_says_that_it_looks_first(batch):
    entry = batch.queued("look")
    batch.ctx.sharing.start(entry)
    cli_queue(batch).begin(entry, "look")
    said = batch.must(batch.root, "session", "start", f"look-{entry}", "--id", "sq")
    assert "says first which files it changes" in said.out


def test_a_session_whose_name_does_not_say_its_entry_says_its_files_all_the_same(batch):
    entry = batch.queued("The look, inc 7")
    batch.ctx.sharing.start(entry)
    cli_queue(batch).begin(entry, "The look, inc 7")
    batch.must(batch.root, "session", "start", "another-name", "--id", "sq")
    cli_queue(batch).mark(entry, "started", "sq")  # the chain has seen its window
    assert parts(batch, "sq", "look.py", "--json").json["answer"] == "keep"
    assert batch.ctx.sharing.look().tasks[entry].session == "sq"


def test_a_session_starts_though_the_record_cannot_be_read(batch):
    entry = batch.queued("look")
    cli_queue(batch).begin(entry, "look")
    (batch.store.root / "sharing.json").write_text("[]")
    said = batch.must(batch.root, "session", "start", f"look-{entry}", "--id", "sq")
    assert "could not be noted" in said.out and batch.session_record("sq").state == "registered"


@pytest.mark.parametrize("first", ["upper", "lower"])
def test_of_two_that_name_one_free_file_the_upper_one_is_kept(batch, first):
    upper, lower = looking(batch, "upper"), looking(batch, "lower")
    if first == "lower":
        asked = parts(batch, lower[1], SHARED, "--json")
        assert asked.code == 1 and asked.json["answer"] == "not yet"
        assert asked.json["waits_for"] == ["upper"]
        assert batch.entries()[lower[0]].parts is None
    assert parts(batch, upper[1], SHARED, "--json").json["answer"] == "keep"
    back = parts(batch, lower[1], SHARED, "--json")
    assert back.code == 1 and back.json["answer"] == "put back"
    assert back.json["taken"] == [{"part": SHARED, "by": "upper", "kept": False}]


def test_put_back_leaves_no_work_and_an_entry_whose_files_are_kept(two):
    from invariant.oracle import chain

    batch, _a, _b = two
    entry, sid = looking(batch, "look")
    batch.must(batch.root, "session", "plan", "add", "against its instructions", "--id", sid)
    assert parts(batch, sid, SHARED, "look.py").code == 1
    session = batch.session_record(sid)
    assert session.state == "abandoned" and not (session.worktree or session.branch or session.plan)
    assert chain.session_end(batch.root, sid) == chain.END_ABANDONED
    assert chain.work_free(batch.root, sid)
    assert batch.entries()[entry].parts == [SHARED, "look.py"]
    # From that same write on they are kept for it, against whatever stands below.
    below = batch.queued("below", "look.py")
    with pytest.raises(UsageError, match="kept for look"):
        batch.ctx.sharing.start(below)


def test_put_back_never_looks_twice(two):
    batch, a, _b = two
    entry, sid = looking(batch, "look")
    parts(batch, sid, SHARED)
    cli_queue(batch).requeue(entry)
    batch.must(a, "session", "transition", "abandoned", "--reason", "dropped")
    batch.ctx.sharing.start(entry)
    task = batch.ctx.sharing.look().tasks[entry]
    assert task.parts == (SHARED,) and not task.looking
    assert batch.record["kept"] == {}


def cli_queue(batch):
    from invariant.cli import main as cli

    return cli._queue_of(batch.ctx.manifest)


def test_one_that_cannot_say_runs_by_itself_only_when_no_other_works(two):
    batch, a, b = two
    entry, sid = looking(batch, "look")
    back = parts(batch, sid, "--unknown", "--why", "it renames every module", "--json")
    assert back.json["answer"] == "put back" and back.code == 1
    assert batch.entries()[entry].looked == "it renames every module"
    # Nothing below it starts until it has run.
    with pytest.raises(UsageError, match="runs by itself"):
        batch.ctx.sharing.start(batch.queued("below", "free.py"))
    # One that only waits for the user is not waited for.
    cli_queue(batch).requeue(entry)
    batch.must(a, "session", "transition", "abandoned", "--reason", "dropped")
    batch.must(b, "session", "report", "--outcome", "needs-user")
    batch.ctx.sharing.start(entry)


def test_one_that_runs_by_itself_says_its_files_when_it_knows_them(batch):
    batch.by_hand("hand")
    entry, sid = looking(batch, "look")
    alone = parts(batch, sid, "--unknown", "--why", "nobody knows", "--json")
    assert alone.code == 0 and alone.json["answer"] == "by itself"
    batch.edits(next(t for t in map(type(batch.root), batch.worktrees()) if "hand" in t.name),
                SHARED, OF_A)
    batch.isolated(sid)
    said = parts(batch, sid, SHARED, "look.py", "--json")
    assert said.code == 0 and said.json["answer"] == "keep"
    assert [t["part"] for t in said.json["taken"]] == [SHARED]
    assert batch.entries()[entry].parts == [SHARED, "look.py"]
    assert batch.entries()[entry].looked is None
    again = parts(batch, sid, "third.py")
    assert again.code == 2 and "said" in again.err


def test_a_look_below_one_that_cannot_say_is_put_back_with_its_files(batch):
    upper, lower = looking(batch, "upper"), looking(batch, "lower")
    assert parts(batch, upper[1], "--unknown", "--why", "nobody knows").code == 0
    back = parts(batch, lower[1], "free.py", "--json")
    assert back.json["answer"] == "put back"
    assert batch.entries()[lower[0]].parts == ["free.py"]


@pytest.mark.parametrize("why", ["late", "asks", "gone"])
def test_a_look_above_that_does_not_answer_is_not_waited_for(batch, why):
    upper, lower = looking(batch, "upper"), looking(batch, "lower")
    looks = batch.ctx.looks
    if why == "late":
        looks.sharing.clock = lambda: batch.record["tasks"][upper[0]]["since"] + 15 * 60 + 1
    elif why == "asks":
        batch.must(batch.root, "session", "report", "--outcome", "needs-user", "--id", upper[1])
    else:
        batch.must(batch.root, "session", "adopt", "host-u", "--id", upper[1])
        looks.sharing.window = lambda host: Window(gone=host == "host-u")
    answer = looks.say(batch.session_record(lower[1]), [SHARED], None, minutes=0).answer
    assert answer.kind == "keep"
    assert parts(batch, upper[1], SHARED, "--json").json["answer"] == "put back"


def test_one_that_asked_and_is_at_work_again_is_waited_for(batch):
    """A report stands on the record until the next one."""
    upper, lower = looking(batch, "upper"), looking(batch, "lower")
    batch.must(batch.root, "session", "adopt", "host-u", "--id", upper[1])
    batch.must(batch.root, "session", "report", "--outcome", "needs-user", "--id", upper[1])
    looks = batch.ctx.looks
    looks.sharing.window = lambda host: Window(working=True)
    answer = looks.say(batch.session_record(lower[1]), [SHARED], None, minutes=0).answer
    assert answer.kind == "not yet" and answer.waits_for == ("upper",)


def test_one_whose_question_is_open_asks_the_user_though_its_window_works(batch):
    """It waits for the answer in a command that runs (``invariant ask wait``)."""
    upper, lower = looking(batch, "upper"), looking(batch, "lower")
    batch.must(batch.root, "session", "adopt", "host-u", "--id", upper[1])
    looks, open_now = batch.ctx.looks, {upper[1]}
    looks.sharing.window = lambda host: Window(working=True)
    looks.sharing.asks = lambda session: session in open_now
    assert looks.sharing.look().halted(upper[0]) == "waits for you"
    assert looks.say(batch.session_record(lower[1]), [SHARED], None, minutes=0).answer.kind == "keep"
    open_now.clear()
    assert looks.sharing.look().halted(upper[0]) == ""
    open_now.add(upper[1])
    looks.sharing.window = lambda host: Window(gone=True)
    assert looks.sharing.look().halted(upper[0]) == "has lost its window"


def test_the_open_question_is_read_from_the_questions_and_none_where_they_cannot_be(
        batch, monkeypatch):
    from test_questiondraft import question

    from invariant.cli import question_desk
    from invariant.core.errors import StateError
    from invariant.core.questionstore import question_store

    entry, session = looking(batch, "asks")

    def halted():
        return batch.ctx.sharing.look().halted(entry)

    assert halted() == ""
    question_store().create(question(
        project=str(batch.ctx.manifest.state_root), session=session, state="open"), {})
    assert halted() == "waits for you"

    def torn():
        raise StateError("torn")

    monkeypatch.setattr(question_desk, "waiting_counts", torn)
    assert halted() == ""


def test_the_wait_for_a_look_above_ends_when_it_has_answered(batch):
    upper, lower = looking(batch, "upper"), looking(batch, "lower")
    looks = batch.ctx.looks
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 2:
            parts(batch, upper[1], "upper.py")

    looks.sleep = sleep
    answer = looks.say(batch.session_record(lower[1]), [SHARED], None, minutes=9).answer
    assert answer.kind == "keep" and len(slept) == 2 and min(slept) > 0


def test_a_look_that_dies_between_the_two_writes_holds_nothing(batch, monkeypatch):
    entry, sid = looking(batch, "look")
    real = type(batch.store).write

    def dies(store, rel, data):
        if rel == record.RECORD:
            raise KeyboardInterrupt
        return real(store, rel, data)

    monkeypatch.setattr(type(batch.store), "write", dies)
    with pytest.raises(KeyboardInterrupt):
        batch.ctx.looks.say(batch.session_record(sid), [SHARED], None, minutes=0)
    assert batch.entries()[entry].parts == [SHARED]
    monkeypatch.undo()
    monkeypatch.chdir(batch.root)
    assert batch.ctx.sharing.look().holder(SHARED) is None
    batch.monkeypatch = monkeypatch
    assert parts(batch, sid, SHARED, "--json").json["answer"] == "keep"
    assert batch.entries()[entry].parts == [SHARED]


def test_a_put_back_session_that_did_not_end_makes_no_worktree_and_ends_the_next_time(two):
    batch, _a, _b = two
    _entry, sid = looking(batch, "look")
    looks = batch.ctx.looks
    looks.sessions = _Refusing(looks.sessions)
    with pytest.raises(UsageError):
        looks.say(batch.session_record(sid), [SHARED], None, minutes=0)
    assert batch.session_record(sid).state == "registered"
    assert batch.run(batch.root, "session", "isolate", "--execute", "--id", sid).code == 1
    assert parts(batch, sid, SHARED).code == 1
    assert batch.session_record(sid).state == "abandoned"


class _Refusing:
    def __init__(self, sessions):
        self._sessions = sessions

    def __getattr__(self, name):
        return getattr(self._sessions, name)

    def set_aside(self, *args, **kwargs):
        raise UsageError("busy")


@pytest.mark.parametrize("argv", [
    (), ("a.py", "--unknown", "--why", "x"), ("--unknown",), ("a.py", "--why", "x"), ("**",),
    ("a.py", "--wait", "-1")])
def test_session_parts_refuses_what_makes_no_sense(batch, argv):
    entry, sid = looking(batch, "look")
    assert parts(batch, sid, *argv).code == 2
    assert batch.entries()[entry].parts is None and batch.entries()[entry].looked is None


# -- nothing switched on --------------------------------------------------------------------------


def test_with_no_batch_nothing_is_refused_and_nothing_is_written(tmp_path, monkeypatch):
    batch = Batch(tmp_path, monkeypatch, on=False)
    a, b = batch.task("numbers", SHARED), batch.task("parts", "parts.py")
    batch.edits(a, SHARED, OF_A)
    assert batch.edits(b, SHARED, OF_B) == ""
    looks = batch.started(batch.queued("look"))
    assert "says first" not in batch.must(batch.root, "session", "status", "--id", looks).out
    batch.isolated(looks)
    batch.commit(a, "the work of a")
    batch.tested(a)
    batch.lands(a)
    assert batch.holds(b) == ""
    assert not (batch.store.root / "sharing.json").exists()
    assert not (batch.store.root / "locks" / "sharing.lock").exists()
    said = batch.patch(b, "ask", SHARED, "--why", "a line")
    assert said.code == 2 and "one at a time" in said.err


@pytest.mark.parametrize("ref", ["look", "The look inc 7"])
def test_with_no_batch_session_parts_writes_the_entry_and_holds_nothing(
        tmp_path, monkeypatch, ref):
    batch = Batch(tmp_path, monkeypatch, on=False)
    entry, sid = looking(batch, ref)
    said = parts(batch, sid, SHARED, "--json")
    assert said.code == 0 and said.json["answer"] == "keep"
    assert batch.entries()[entry].parts == [SHARED]
    assert batch.record is None
    batch.by_hand("hand")
    assert parts(batch, "hand", SHARED).code == 2


def test_the_end_of_a_batch_takes_the_record_and_the_patches_away(two):
    batch, _a, b = two
    offered(batch, b)
    assert list((batch.store.root / "sharing").glob("*.patch"))
    batch.ctx.sharing.close()
    assert batch.record is None and not list((batch.store.root / "sharing").glob("*"))
    assert batch.tries(b, SHARED) is None


@pytest.mark.parametrize("profile", ["loose", "standard", "strict"])
@pytest.mark.parametrize("rule", [
    "session.shared_file_asked", "session.patches_settled", "session.parts_declared"])
def test_another_tasks_work_is_guarded_in_every_profile(tmp_path, monkeypatch, profile, rule):
    project = Project(tmp_path, monkeypatch, enforcement={"profile": profile})
    from invariant.core.manifest import Manifest

    assert Manifest.locate(project.root).rule_level(rule).value == "block"


def test_a_key_of_a_newer_build_is_kept(two):
    batch, a, _b = two
    raw = batch.record
    raw["later"] = {"kept": 1}
    raw["tasks"][batch.key(a)]["later"] = 2
    batch.store.write("sharing.json", raw)
    batch.edits(a, "third.py", OF_A)
    after = batch.record
    assert after["later"] == {"kept": 1} and after["tasks"][batch.key(a)]["later"] == 2


def test_a_session_that_was_merged_and_then_abandoned_has_landed():
    assert record.sign_of({"state": "abandoned", "history": [{"to": "merged"}]}) == Sign(landed=True)
    assert record.sign_of({"state": "abandoned", "history": []}) == Sign(ended=True)
    assert record.sign_of(None) == Sign(ended=True)
    assert record.sign_of({"state": "working", "reports": [{"outcome": "stuck"}]}) == Sign(waits="is stuck")


def test_which_queued_entry_a_session_by_hand_took_up_is_read_off_its_stored_name(batch):
    entry, other = batch.queued("Fix_It", "a.py"), batch.queued("other", "b.py")
    batch.must(batch.root, "session", "start", f"Fix_It-{entry}", "--id", "1a2b3c4d")
    sharing = batch.ctx.sharing
    name = batch.session_record("1a2b3c4d").name
    assert name == f"fix-it-{entry.lower()}-1a2b3c4d", "a stored name has small letters and the id at its end"
    [(found, by)] = sharing.taken_up().items()
    assert (found, by.session, by.name) == (entry, "1a2b3c4d", name)
    assert by.gone, "no window is known to be there"
    batch.must(batch.root, "session", "adopt", "host-1", "--id", "1a2b3c4d")
    for window, gone in ((Window(), False), (Window(working=True), False), (Window(gone=True), True)):
        sharing.window = lambda host, window=window: window
        assert sharing.taken_up()[entry].gone is gone
    # one the queue started is no session by hand, and one that ended holds nothing
    batch.started(other)
    assert set(sharing.taken_up()) == {entry}
    batch.must(batch.root, "session", "transition", "abandoned", "--reason", "x", "--id", "1a2b3c4d")
    assert sharing.taken_up() == {}


def test_the_session_a_conversation_had_is_found_when_it_is_over_too(batch):
    from invariant.oracle.chain import session_of_host

    batch.must(batch.root, "session", "start", "look", "--id", "aa")
    batch.must(batch.root, "session", "adopt", "host-1", "--id", "aa")
    assert session_of_host(batch.root, "host-1") == "aa"
    batch.must(batch.root, "session", "transition", "abandoned", "--reason", "x", "--id", "aa")
    assert session_of_host(batch.root, "host-1") == "aa"
    assert session_of_host(batch.root, "host-2") is None
