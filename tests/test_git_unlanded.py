"""How much in a folder never landed (``core/git.unlanded``, ADR-045 I26B): the commits another
branch has neither as they are nor as the same change, and the files nobody committed."""

from __future__ import annotations

import pytest
from test_git import repo, sh, write  # noqa: F401 - the fixture is used by its name

from invariant.core import git


def _commit(root, rel, text, message="on the branch"):
    write(root, rel, text)
    sh(root, "add", rel)
    sh(root, "commit", "-qm", message)


class TestUnlanded:
    def test_a_branch_with_nothing_of_its_own_has_none(self, repo):  # noqa: F811
        assert git.unlanded(repo, "master") == 0

    def test_a_commit_the_other_branch_lacks_counts(self, repo):  # noqa: F811
        _commit(repo, "one.py", "1\n")
        _commit(repo, "two.py", "2\n")
        assert git.unlanded(repo, "master") == 2

    def test_one_that_landed_as_it_is_does_not(self, repo):  # noqa: F811
        _commit(repo, "one.py", "1\n")
        sh(repo, "checkout", "-q", "master")
        sh(repo, "merge", "-q", "--ff-only", "work")
        sh(repo, "checkout", "-q", "work")
        assert git.unlanded(repo, "master") == 0

    def test_nor_one_that_landed_as_the_same_change_under_another_id(self, repo):  # noqa: F811
        _commit(repo, "one.py", "1\n")
        sh(repo, "checkout", "-q", "master")
        _commit(repo, "between.py", "0\n", "the base moved on")
        sh(repo, "cherry-pick", "work")
        landed = sh(repo, "rev-parse", "HEAD")
        sh(repo, "checkout", "-q", "work")
        assert landed != sh(repo, "rev-parse", "HEAD")
        assert git.unlanded(repo, "master") == 0
        _commit(repo, "two.py", "2\n")
        assert git.unlanded(repo, "master") == 1

    def test_each_file_nobody_committed_counts(self, repo):  # noqa: F811
        _commit(repo, "one.py", "1\n")
        write(repo, "app.py", "a = 2\n")
        write(repo, "new.py", "n\n")
        assert git.unlanded(repo, "master") == 3

    @pytest.mark.parametrize("base", ["", "no-such-branch", "-v"])
    def test_a_branch_that_is_not_there_is_no_answer(self, repo, base):  # noqa: F811
        assert git.unlanded(repo, base) is None

    def test_nor_is_a_folder_git_knows_nothing_of(self, tmp_path):
        assert git.unlanded(tmp_path, "master") is None
        assert git.unlanded(tmp_path / "gone", "master") is None

    def test_files_that_cannot_be_counted_are_no_answer(self, repo, monkeypatch):  # noqa: F811
        monkeypatch.setattr(git, "uncommitted_count", lambda cwd: None)
        assert git.unlanded(repo, "master") is None

    def test_it_takes_no_lock_in_a_folder_somebody_may_work_in(self, repo, monkeypatch):  # noqa: F811
        asked, real = [], git._run

        def run(args, cwd, timeout=30):
            asked.append((args[0], git._NO_OPTIONAL_LOCKS.get()))
            return real(args, cwd, timeout)

        monkeypatch.setattr(git, "_run", run)
        assert git.unlanded(repo, "master") == 0
        assert asked == [("cherry", True), ("status", True)]
        assert git._NO_OPTIONAL_LOCKS.get() is False
