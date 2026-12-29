"""``core/onelook``: a question is asked once in a look, and again in the next (DEC_ADR_050_D9)."""

from __future__ import annotations

import subprocess
import threading
import time
from contextvars import copy_context

import pytest

from invariant.core import git, onelook
from invariant.core.manifest import MANIFEST_RELPATH


def counting():
    asked = []
    return asked, lambda: asked.append(1) or [len(asked)]


class TestOnce:
    def test_without_a_look_it_is_asked_each_time(self):
        _, ask = counting()
        assert [onelook.once("a", ask), onelook.once("a", ask)] == [[1], [2]]

    def test_in_a_look_once_and_in_the_next_again(self):
        _, ask = counting()
        with onelook.look():
            assert [onelook.once("a", ask), onelook.once("a", ask), onelook.once("b", ask)] == [
                [1], [1], [2]]
        with onelook.look():
            assert onelook.once("a", ask) == [3]
        assert onelook.once("a", ask) == [4]

    def test_a_look_inside_a_look_is_a_new_one(self):
        _, ask = counting()
        with onelook.look():
            onelook.once("a", ask)
            with onelook.look():
                assert onelook.once("a", ask) == [2]
            assert onelook.once("a", ask) == [1]

    def test_the_same_look_is_joined_where_one_is_open(self):
        _, ask = counting()
        with onelook.same_look():
            onelook.once("a", ask)
            with onelook.same_look():
                assert onelook.once("a", ask) == [1]
        assert onelook.once("a", ask) == [2]

    def test_an_error_is_not_kept(self):
        answers = [OSError("no"), 7]

        def ask():
            found = answers.pop(0)
            if isinstance(found, Exception):
                raise found
            return found

        with onelook.look():
            with pytest.raises(OSError, match="no"):
                onelook.once("a", ask)
            assert onelook.once("a", ask) == 7

    @pytest.mark.parametrize("handed_on", [False, True])
    def test_another_thread_has_no_part_in_it_though_it_is_handed_the_context(self, handed_on):
        """A free-threaded Python hands it on by itself (``-X thread_inherit_context``)."""
        _, ask = counting()
        found = []

        def other():
            found.extend([onelook.is_open(), onelook.once("a", ask), onelook.once("a", ask)])
            onelook.ahead([lambda: pytest.fail("begun for a look it is not in")])
            with onelook.same_look():
                found.extend([onelook.is_open(), onelook.once("b", ask), onelook.once("b", ask)])

        with onelook.look():
            onelook.once("a", ask)
            run = copy_context().run if handed_on else lambda work: work()
            thread = threading.Thread(target=run, args=(other,))
            thread.start()
            thread.join()
            assert onelook.once("a", ask) == [1]
        assert found == [False, [2], [3], True, [4], [4]]

    def test_a_helper_is_in_the_look_and_so_is_what_it_asks(self):
        _, ask = counting()
        with onelook.look():
            onelook.ahead([lambda: onelook.once("a", lambda: (onelook.is_open(), onelook.once("b", ask)))])
            time.sleep(0.03)
            assert onelook.once("a", lambda: None) == (True, [1]) and onelook.once("b", ask) == [1]

    def test_another_thread_has_no_part_in_it(self):
        _, ask = counting()
        found = []
        with onelook.look():
            onelook.once("a", ask)
            other = threading.Thread(target=lambda: found.append(onelook.once("a", ask)))
            other.start()
            other.join()
        assert found == [[2]]


    def test_no_later_thread_gets_into_a_look_that_is_over(self, monkeypatch):
        """A thread's number is given again once it has ended, so a look keeps none beyond itself."""
        _, ask = counting()
        with onelook.look():
            handed = copy_context()                     # what a thread that is started here is given
            onelook.ahead([lambda: onelook.once("a", ask)])
        assert handed.run(onelook.is_open) is False
        assert handed.run(lambda: onelook.once("a", ask)) == [2]

    def test_nor_where_the_look_was_left_by_an_error(self):
        with pytest.raises(OSError), onelook.look():
            handed = copy_context()
            raise OSError("no")
        assert handed.run(onelook.is_open) is False


class TestAhead:
    def test_what_is_begun_ahead_is_there_when_it_is_asked_for_and_asked_once(self):
        asked = []

        def ask():
            time.sleep(0.03)
            asked.append(threading.get_ident())
            return "found"

        with onelook.look():
            onelook.ahead([lambda: onelook.once("a", ask)])
            time.sleep(0.01)
            assert onelook.once("a", ask) == "found"
        assert len(asked) == 1 and asked != [threading.get_ident()]

    def test_what_fails_ahead_is_asked_again_by_who_needs_it(self):
        answers = [OSError("no"), 7]

        def ask():
            found = answers.pop(0)
            if isinstance(found, Exception):
                raise found
            return found

        with onelook.look():
            onelook.ahead([lambda: onelook.once("a", ask)])
            time.sleep(0.05)
            assert onelook.once("a", ask) == 7

    def test_nothing_is_at_work_once_the_look_is_over(self):
        done = []
        with onelook.look():
            onelook.ahead([lambda: (time.sleep(0.05), done.append(1))])
        assert done == [1]

    def test_without_a_look_nothing_is_begun_ahead(self):
        onelook.ahead([lambda: pytest.fail("nobody would have its answer")])


def test_the_questions_are_looked_through_once_in_a_look(tmp_path, monkeypatch):
    from invariant.core.questionstore import QuestionStore

    looked, look = [], QuestionStore._shelf
    monkeypatch.setattr(QuestionStore, "_shelf", lambda self: looked.append(1) or look(self))
    with onelook.look():
        assert QuestionStore(tmp_path).shelf() is QuestionStore(tmp_path).shelf()
        assert QuestionStore(tmp_path / "other").shelf().questions == ()
    assert len(looked) == 2
    QuestionStore(tmp_path).shelf(), QuestionStore(tmp_path).shelf()
    assert len(looked) == 4


class TestGit:
    @pytest.fixture
    def repo(self, tmp_path):
        subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path / "r")], check=True)
        return (tmp_path / "r").resolve()

    def test_where_a_folder_belongs_is_asked_once_in_a_look(self, repo, monkeypatch):
        ran, run, beside = [], git._run, git._run_beside
        monkeypatch.setattr(git, "_run", lambda args, cwd, *a: ran.append(args) or run(args, cwd, *a))
        monkeypatch.setattr(git, "_run_beside", lambda args, cwd: ran.append(args) or beside(args, cwd))

        def ask():
            return (git.toplevel(repo), git.common_dir(repo), git.main_checkout(repo),
                    [one.path for one in git.worktrees(repo)], git.current_branch(repo))

        first = ask()
        assert first[:4] == (repo, repo / ".git", repo, [repo])
        apart = len(ran)
        ran.clear()
        with onelook.look():
            assert ask() == ask() == first
        assert len(ran) == apart - 1                    # two of them are one question
        ran.clear()
        assert ask() == first and len(ran) == apart

    def test_what_changes_between_two_looks_is_seen(self, repo, tmp_path):
        with onelook.look():
            before = git.worktrees(repo)
        subprocess.run(["git", "-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-q",
                        "--allow-empty", "-m", "x"], cwd=repo, check=True)
        subprocess.run(["git", "worktree", "add", "-q", str(tmp_path / "w")], cwd=repo, check=True,
                       capture_output=True)
        with onelook.look():
            assert len(git.worktrees(repo)) == len(before) + 1


    @pytest.mark.parametrize("args", [["rev-parse", "--show-toplevel"], ["rev-parse", "--nothing-like-it"],
                                      ["worktree", "list", "--porcelain"]])
    def test_both_ways_of_starting_it_answer_alike(self, repo, tmp_path, args, monkeypatch):
        assert git._run_beside(args, repo) == git._run(args, repo)
        elsewhere = (git._run_beside(args, tmp_path / "gone"), git._run(args, tmp_path / "gone"))
        assert all(code != 0 and out == "" for code, out, _ in elsewhere)
        monkeypatch.setenv("GIT_DIR", str(tmp_path / "gone"))      # a caller's never picks the repository
        assert git._run_beside(args, repo) == git._run(args, repo)
        monkeypatch.setattr(git.shutil, "which", lambda name: None)
        assert git._run_beside(args, repo) == git._run(args, repo)


def test_what_a_command_decides_on_is_asked_in_no_look(tmp_path):
    """A gate or a landing opens none, so ``once`` asks for each."""
    from pathlib import Path

    package = Path(onelook.__file__).parents[1]
    opens = {path.relative_to(package).as_posix() for path in package.rglob("*.py")
             if any(word in path.read_text("utf-8") for word in ("onelook.look(", "same_look("))}
    assert opens == {"core/onelook.py", "oracle/scan.py", "oracle/reads.py", "oracle/chainview.py",
                     "oracle/ahead.py", "oracle/reviews.py"}
    assert MANIFEST_RELPATH
