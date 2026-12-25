"""The git queries the cochange kind needs (IDEA_031 A3 increment 4).

ADR-012 D12: `core/rules` makes every git call the guidelines family needs, and
`core/findings` stays pure. Four thin queries serve the `cochange` kind:

- `merge_base`, the commit the branch left its base at;
- `exists_at`, which keeps "the path was absent at that revision" apart from
  "the revision could not be read", the two answers `file_at` merges;
- `blob_at`, a path's exact bytes at a revision, unstripped;
- `changed_lines`, the lines added from the merge base to the working tree,
  each file keyed by its path, untracked files counted whole.

Every one answers `None` when git cannot, and `None` relaxes nothing.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from invariant.core import git


def sh(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    sh(root, "init", "-q", "-b", "master")
    sh(root, "config", "user.email", "tests")
    sh(root, "config", "user.name", "T")
    write(root, "app.py", "a = 1\nb = 2\nc = 3\n")
    write(root, "gone.py", "x = 1\n")
    write(root, "docs/notes.md", "one\n")
    sh(root, "add", "-A")
    sh(root, "commit", "-qm", "base")
    sh(root, "checkout", "-q", "-b", "work")
    return root


# -- merge_base ---------------------------------------------------------------------


class TestMergeBase:
    def test_it_is_the_commit_the_branch_left_its_base_at(self, repo):
        base = sh(repo, "rev-parse", "master")
        write(repo, "app.py", "a = 1\n")
        sh(repo, "commit", "-qam", "on the branch")
        sh(repo, "checkout", "-q", "master")
        write(repo, "docs/notes.md", "two\n")
        sh(repo, "commit", "-qam", "the base moved on")
        sh(repo, "checkout", "-q", "work")
        assert git.merge_base(repo, "master") == base

    @pytest.mark.parametrize("base", ["", "no-such-branch", "-p"])
    def test_an_unreadable_base_is_none(self, repo, base):
        assert git.merge_base(repo, base) is None

    def test_outside_a_repository_it_is_none(self, tmp_path):
        assert git.merge_base(tmp_path, "master") is None


# -- what a commit holds is asked once ------------------------------------------------


@pytest.fixture
def asked(monkeypatch):
    """Every call of git, counted. What an earlier test asked is forgotten first."""
    calls: list[list[str]] = []
    for name in ("_run", "_run_bytes"):
        real = getattr(git, name)
        monkeypatch.setattr(git, name, lambda args, cwd, *more, _real=real, **kw: (
            calls.append(list(args)), _real(args, cwd, *more, **kw))[1])
    git.forget()
    yield calls
    git.forget()


class TestWhatACommitHoldsIsAskedOnce:
    def test_a_whole_id_is_asked_of_git_once(self, repo, asked):
        at = git.merge_base(repo, "master", "HEAD")
        asked.clear()
        first = [git.exists_at(repo, at, "app.py"), git.exists_at(repo, at, "no.py"),
                 git.blob_at(repo, at, "app.py")]
        assert first == [True, False, b"a = 1\nb = 2\nc = 3\n"]
        once = len(asked)
        for _ in range(20):
            assert [git.exists_at(repo, at, "app.py"), git.exists_at(repo, at, "no.py"),
                    git.blob_at(repo, at, "app.py")] == first
        assert len(asked) == once

    def test_a_name_that_can_move_is_asked_every_time(self, repo, asked):
        assert git.exists_at(repo, "HEAD", "late.py") is False
        assert git.blob_at(repo, "HEAD", "app.py") == b"a = 1\nb = 2\nc = 3\n"
        write(repo, "late.py", "x = 1\n")
        write(repo, "app.py", "a = 2\n")
        sh(repo, "add", "-A")
        sh(repo, "commit", "-qm", "later")
        assert git.exists_at(repo, "HEAD", "late.py") is True
        assert git.blob_at(repo, "HEAD", "app.py") == b"a = 2\n"

    def test_what_git_could_not_say_is_asked_again(self, repo, tmp_path, asked):
        """A commit that is not here yet may be fetched, so ``None`` is no answer to keep."""
        other = tmp_path / "other"
        sh(tmp_path, "clone", "-q", str(repo), str(other))
        write(repo, "late.py", "x = 1\n")
        sh(repo, "add", "-A")
        sh(repo, "commit", "-qm", "later")
        at = git.merge_base(repo, "HEAD", "HEAD")
        assert git.exists_at(other, at, "late.py") is None
        assert git.blob_at(other, at, "late.py") is None
        sh(other, "fetch", "-q")
        assert git.exists_at(other, at, "late.py") is True
        assert git.blob_at(other, at, "late.py") == b"x = 1\n"

    def test_a_file_that_was_not_there_has_no_bytes_and_says_so_again(self, repo, asked):
        at = git.merge_base(repo, "master", "HEAD")
        assert git.blob_at(repo, at, "no.py") is None
        assert git.blob_at(repo, at, "no.py") is None

    def test_no_more_is_kept_than_there_is_room_for(self, repo, asked, monkeypatch):
        at = git.merge_base(repo, "master", "HEAD")
        monkeypatch.setattr(git, "_KEPT_IN_ALL", 30)
        monkeypatch.setattr(git, "_KEPT_ANSWERS", 3)
        for _ in range(3):
            assert git.blob_at(repo, at, "app.py") == b"a = 1\nb = 2\nc = 3\n"
            assert git.blob_at(repo, at, "docs/notes.md")
            for name in ("a", "b", "c", "d"):
                assert git.exists_at(repo, at, name) is False
        assert len(git._answers) <= 3 and git._kept_bytes <= 30
        assert git._kept_bytes == sum(
            len(said) for said in git._answers.values() if isinstance(said, bytes))

    def test_a_folder_is_known_by_where_it_is(self, repo, tmp_path, asked, monkeypatch):
        other = tmp_path / "other" / "repo"
        other.mkdir(parents=True)
        sh(other, "init", "-q")
        at = git.merge_base(repo, "master", "HEAD")
        monkeypatch.chdir(repo.parent)
        assert git.exists_at(Path("repo"), at, "app.py") is True
        monkeypatch.chdir(other.parent)
        assert git.exists_at(Path("repo"), at, "app.py") is None

    def test_two_repositories_are_told_apart(self, repo, tmp_path, asked):
        bare = tmp_path / "empty"
        bare.mkdir()
        sh(bare, "init", "-q")
        at = git.merge_base(repo, "master", "HEAD")
        assert git.exists_at(repo, at, "app.py") is True
        assert git.exists_at(bare, at, "app.py") is None


# -- exists_at ----------------------------------------------------------------------


class TestExistsAt:
    def test_a_path_committed_at_the_revision_exists(self, repo):
        assert git.exists_at(repo, "master", "app.py") is True
        assert git.exists_at(repo, "master", "docs/notes.md") is True

    def test_a_path_absent_at_the_revision_is_false_not_none(self, repo):
        assert git.exists_at(repo, "master", "new.py") is False

    def test_a_directory_is_not_a_file(self, repo):
        assert git.exists_at(repo, "master", "docs") is False

    def test_a_glob_is_read_literally(self, repo):
        assert git.exists_at(repo, "master", "*.py") is False

    def test_a_path_added_later_did_not_exist_at_the_base(self, repo):
        write(repo, "new.py", "n = 1\n")
        sh(repo, "add", "new.py")
        sh(repo, "commit", "-qm", "new")
        assert git.exists_at(repo, "master", "new.py") is False
        assert git.exists_at(repo, "HEAD", "new.py") is True

    @pytest.mark.parametrize("rev", ["", "no-such-ref", "-p"])
    def test_an_unreadable_revision_is_none(self, repo, rev):
        assert git.exists_at(repo, rev, "app.py") is None

    def test_outside_a_repository_it_is_none(self, tmp_path):
        assert git.exists_at(tmp_path, "HEAD", "app.py") is None


# -- blob_at ------------------------------------------------------------------------


class TestBlobAt:
    def test_it_is_the_exact_bytes_unstripped(self, repo):
        write(repo, "app.py", "\n  a = 1\n\n")
        sh(repo, "commit", "-qam", "layout")
        assert git.blob_at(repo, "HEAD", "app.py") == b"\n  a = 1\n\n"

    def test_an_absent_path_is_none(self, repo):
        assert git.blob_at(repo, "master", "new.py") is None

    @pytest.mark.parametrize("rev", ["", "-p"])
    def test_an_unreadable_revision_is_none(self, repo, rev):
        assert git.blob_at(repo, rev, "app.py") is None


# -- changed_lines ------------------------------------------------------------------


class TestChangedLines:
    def test_a_branch_with_no_change_has_no_lines(self, repo):
        assert git.changed_lines(repo, "master") == {}

    def test_committed_staged_and_unstaged_additions_are_counted(self, repo):
        write(repo, "app.py", "a = 1\nb = 20\nc = 3\nd = 4\n")
        sh(repo, "commit", "-qam", "edit")
        write(repo, "app.py", "zero = 0\na = 1\nb = 20\nc = 3\nd = 4\n")
        lines = git.changed_lines(repo, "master")
        assert set(lines) == {"app.py"}
        assert lines["app.py"].lines == frozenset({1, 3, 5})
        assert not lines["app.py"].whole

    def test_line_numbers_are_the_working_tree_s(self, repo):
        write(repo, "app.py", "new\na = 1\nb = 2\nc = 3\nalso\n")
        added = git.changed_lines(repo, "master")["app.py"]
        assert 1 in added and 5 in added
        assert 2 not in added and 4 not in added

    def test_a_deletion_only_file_is_changed_with_no_added_line(self, repo):
        write(repo, "app.py", "a = 1\nc = 3\n")
        lines = git.changed_lines(repo, "master")
        assert lines["app.py"].lines == frozenset()

    def test_a_deleted_file_is_changed_with_no_added_line(self, repo):
        (repo / "gone.py").unlink()
        lines = git.changed_lines(repo, "master")
        assert "gone.py" in lines
        assert lines["gone.py"].lines == frozenset()

    def test_a_new_tracked_file_has_every_line_added(self, repo):
        write(repo, "new.py", "n = 1\nm = 2\n")
        sh(repo, "add", "new.py")
        assert git.changed_lines(repo, "master")["new.py"].lines == frozenset({1, 2})

    def test_an_untracked_file_is_counted_whole(self, repo):
        write(repo, "tests/test_app.py", "def test(): pass\n")
        added = git.changed_lines(repo, "master")["tests/test_app.py"]
        assert added.whole
        assert 1 in added and 4000 in added

    def test_an_ignored_file_is_not_counted(self, repo):
        write(repo, ".gitignore", "build/\n")
        write(repo, "build/out.py", "x = 1\n")
        lines = git.changed_lines(repo, "master")
        assert "build/out.py" not in lines
        assert ".gitignore" in lines

    def test_a_rename_counts_every_line_of_the_new_path(self, repo):
        sh(repo, "mv", "app.py", "renamed.py")
        lines = git.changed_lines(repo, "master")
        assert lines["renamed.py"].lines == frozenset({1, 2, 3})
        assert lines["app.py"].lines == frozenset()

    def test_a_binary_file_is_changed_with_no_line(self, repo):
        (repo / "blob.bin").write_bytes(b"\x00\x01\x02")
        sh(repo, "add", "blob.bin")
        lines = git.changed_lines(repo, "master")
        assert lines["blob.bin"].lines == frozenset()

    def test_an_added_line_that_looks_like_a_header_is_content(self, repo):
        write(repo, "app.py", "a = 1\nb = 2\nc = 3\n++ b/elsewhere.py\n")
        lines = git.changed_lines(repo, "master")
        assert set(lines) == {"app.py"}
        assert lines["app.py"].lines == frozenset({4})

    @pytest.mark.parametrize("name", ['we"ird.py', "back\\slash.py", "tab\there.py", "é.py"])
    def test_a_path_git_quotes_is_read_back_unquoted(self, repo, name):
        write(repo, name, "q = 1\n")
        sh(repo, "add", "--", name)
        assert git.changed_lines(repo, "master")[name].lines == frozenset({1})

    def test_a_change_made_on_the_base_after_the_branch_left_is_not_counted(self, repo):
        sh(repo, "checkout", "-q", "master")
        write(repo, "docs/notes.md", "one\ntwo\n")
        sh(repo, "commit", "-qam", "the base moved on")
        sh(repo, "checkout", "-q", "work")
        assert git.changed_lines(repo, "master") == {}

    def test_it_answers_from_a_subdirectory_with_top_level_paths(self, repo):
        write(repo, "docs/notes.md", "one\ntwo\n")
        write(repo, "docs/extra.md", "x\n")
        lines = git.changed_lines(repo / "docs", "master")
        assert set(lines) == {"docs/notes.md", "docs/extra.md"}

    @pytest.mark.parametrize("base", ["", "no-such-branch", "-p"])
    def test_an_unreadable_base_is_none(self, repo, base):
        assert git.changed_lines(repo, base) is None

    def test_outside_a_repository_it_is_none(self, tmp_path):
        assert git.changed_lines(tmp_path, "master") is None


class TestAddedLines:
    def test_membership_reads_the_lines_or_the_whole_file(self):
        assert 2 in git.AddedLines(lines=frozenset({2}))
        assert 3 not in git.AddedLines(lines=frozenset({2}))
        assert 3 in git.AddedLines(whole=True)
        assert 1 not in git.AddedLines()


class TestThePatchReader:
    """The zero-context patch is read by header state, and a header this
    reader cannot spell answers ``None`` rather than lines under a wrong name."""

    def test_hunks_are_filed_under_their_header(self):
        patch = (
            b"diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n"
            b"@@ -1 +1,2 @@\n-old\n+new\n+more\n"
            b"diff --git a/y.py b/y.py\n--- a/y.py\n+++ /dev/null\n@@ -1 +0,0 @@\n-gone\n"
        )
        assert git._added_by_patch(patch) == {"x.py": {1, 2}}

    def test_a_header_with_no_b_prefix_is_unreadable(self):
        assert git._added_by_patch(b"diff --git a/x b/x\n+++ x.py\n@@ -0,0 +1 @@\n+a\n") is None

    @pytest.mark.parametrize(
        ("quoted", "plain"),
        [
            ('"b/we\\"ird.py"', "b/we\"ird.py"),
            ('"b/tab\\there.py"', "b/tab\there.py"),
            ('"b/\\303\\251.py"', "b/é.py"),
            ('"b/back\\\\slash.py"', "b/back\\slash.py"),
        ],
    )
    def test_git_quoting_is_undone(self, quoted, plain):
        assert git._unquote(quoted) == plain

    @pytest.mark.parametrize("bad", ['"', '"b/open', '"b/\\q.py"', '"b/\\12.py"'])
    def test_quoting_it_cannot_read_is_none(self, bad):
        assert git._unquote(bad) is None

    def test_a_quoted_header_it_cannot_read_is_unreadable(self):
        assert git._patch_path(b'"b/\\q.py"') is False
        assert git._patch_path(b'"b/ok.py"') == "ok.py"
        assert git._patch_path(b"/dev/null") is None


class TestAFailingLeg:
    """Each git call ``changed_lines`` makes must answer, or it answers
    ``None``: a partial answer would read as fewer changed files."""

    @pytest.mark.parametrize("leg", ["--name-only", "-U0", "ls-files"])
    def test_any_leg_failing_is_none(self, repo, monkeypatch, leg):
        real = git._run_bytes

        def failing(args, cwd):
            return (1, b"") if leg in args else real(args, cwd)

        monkeypatch.setattr(git, "_run_bytes", failing)
        assert git.changed_lines(repo, "master") is None

    def test_an_unreadable_patch_header_is_none(self, repo, monkeypatch):
        write(repo, "app.py", "a = 1\nb = 2\nc = 3\nd = 4\n")
        real = git._run_bytes

        def odd(args, cwd):
            if "-U0" in args:
                return 0, b"diff --git a/app.py b/app.py\n+++ app.py\n@@ -3,0 +4 @@\n+d = 4\n"
            return real(args, cwd)

        monkeypatch.setattr(git, "_run_bytes", odd)
        assert git.changed_lines(repo, "master") is None

    def test_exists_at_a_failing_listing_is_none(self, repo, monkeypatch):
        monkeypatch.setattr(git, "_run_bytes", lambda args, cwd: (1, b""))
        assert git.exists_at(repo, "master", "app.py") is None

    def test_merge_base_with_no_common_history_is_none(self, repo):
        sh(repo, "checkout", "-q", "--orphan", "island")
        sh(repo, "commit", "-qm", "alone")
        assert git.merge_base(repo, "master") is None


# -- tracked_files (A3 increment 5) ----------------------------------------------------


class TestTrackedFiles:
    """Every file `guidelines baseline --record` scans: the index's, from the top."""

    def test_it_lists_every_tracked_file_from_the_top_of_the_tree(self, repo):
        assert sorted(git.tracked_files(repo)) == ["app.py", "docs/notes.md", "gone.py"]

    def test_it_answers_the_same_from_a_subdirectory(self, repo):
        assert sorted(git.tracked_files(repo / "docs")) == ["app.py", "docs/notes.md", "gone.py"]

    def test_a_staged_new_file_counts_and_an_untracked_one_does_not(self, repo):
        write(repo, "staged.py", "s = 1\n")
        write(repo, "loose.py", "l = 1\n")
        sh(repo, "add", "staged.py")
        files = git.tracked_files(repo)
        assert "staged.py" in files and "loose.py" not in files

    def test_a_path_with_spaces_and_unicode_is_spelled_as_it_is(self, repo):
        write(repo, "odd dir/café file.py", "c = 1\n")
        sh(repo, "add", "-A")
        assert "odd dir/café file.py" in git.tracked_files(repo)

    def test_outside_a_repository_it_is_none(self, tmp_path):
        assert git.tracked_files(tmp_path) is None

    def test_a_listing_git_cannot_give_is_none(self, repo, monkeypatch):
        monkeypatch.setattr(git, "_run_bytes", lambda args, cwd: (128, b""))
        assert git.tracked_files(repo) is None


# -- renamed_files (A3 increment 6) ----------------------------------------------------


class TestRenamedFiles:
    """The renames a baseline entry follows (ADR-012 DN-7): git's own detection,
    from the merge base to the working tree, old path to new."""

    def test_no_rename_is_an_empty_answer(self, repo):
        write(repo, "app.py", "a = 2\n")
        assert git.renamed_files(repo, "master") == {}

    def test_a_committed_rename_is_detected(self, repo):
        sh(repo, "mv", "app.py", "moved.py")
        sh(repo, "commit", "-qm", "move")
        assert git.renamed_files(repo, "master") == {"app.py": "moved.py"}

    def test_a_staged_rename_is_detected(self, repo):
        sh(repo, "mv", "app.py", "moved.py")
        assert git.renamed_files(repo, "master") == {"app.py": "moved.py"}

    def test_a_rename_with_an_edit_is_still_a_rename(self, repo):
        sh(repo, "mv", "app.py", "moved.py")
        write(repo, "moved.py", "a = 1\nb = 2\nc = 3\nd = 4\n")
        assert git.renamed_files(repo, "master") == {"app.py": "moved.py"}

    def test_a_deletion_is_not_a_rename(self, repo):
        sh(repo, "rm", "-q", "gone.py")
        assert git.renamed_files(repo, "master") == {}

    def test_an_untracked_destination_is_not_detected(self, repo):
        (repo / "app.py").rename(repo / "loose.py")
        assert git.renamed_files(repo, "master") == {}

    def test_a_rename_on_the_base_after_the_branch_left_is_not_the_change_s(self, repo):
        sh(repo, "checkout", "-q", "master")
        sh(repo, "mv", "gone.py", "kept.py")
        sh(repo, "commit", "-qm", "the base moved a file")
        sh(repo, "checkout", "-q", "work")
        assert git.renamed_files(repo, "master") == {}

    @pytest.mark.parametrize("name", ['we"ird.py', "tab\there.py", "é.py", "sp ace.py"])
    def test_a_path_git_would_quote_is_spelled_as_it_is(self, repo, name):
        sh(repo, "mv", "app.py", name)
        assert git.renamed_files(repo, "master") == {"app.py": name}

    def test_it_answers_from_a_subdirectory_with_top_level_paths(self, repo):
        sh(repo, "mv", "docs/notes.md", "docs/moved.md")
        assert git.renamed_files(repo / "docs", "master") == {"docs/notes.md": "docs/moved.md"}

    def test_it_detects_renames_whatever_diff_renames_says(self, repo):
        sh(repo, "config", "diff.renames", "false")
        sh(repo, "mv", "app.py", "moved.py")
        assert git.renamed_files(repo, "master") == {"app.py": "moved.py"}

    @pytest.mark.parametrize("base", ["", "no-such-branch", "-p"])
    def test_an_unreadable_base_is_none(self, repo, base):
        assert git.renamed_files(repo, base) is None

    def test_outside_a_repository_it_is_none(self, tmp_path):
        assert git.renamed_files(tmp_path, "master") is None

    def test_a_diff_git_cannot_give_is_none(self, repo, monkeypatch):
        real = git._run_bytes

        def failing(args, cwd):
            return (1, b"") if "--name-status" in args else real(args, cwd)

        monkeypatch.setattr(git, "_run_bytes", failing)
        assert git.renamed_files(repo, "master") is None

    def test_a_listing_it_cannot_read_is_none(self, repo, monkeypatch):
        real = git._run_bytes

        def odd(args, cwd):
            if "--name-status" in args:
                return 0, b"R100\0only-one-path\0"
            return real(args, cwd)

        monkeypatch.setattr(git, "_run_bytes", odd)
        assert git.renamed_files(repo, "master") is None


# -- reset_soft, restore_paths (ADR-035 increment 4) ------------------------------


class TestCarryWrites:
    def test_reset_soft_moves_the_branch_and_leaves_the_tree(self, repo):
        base = sh(repo, "rev-parse", "HEAD")
        write(repo, "new.txt", "n\n")
        sh(repo, "add", "new.txt")
        sh(repo, "commit", "-qm", "new")
        assert git.reset_soft(repo, base) == (True, "")
        assert sh(repo, "rev-parse", "HEAD") == base
        assert (repo / "new.txt").read_text() == "n\n"
        assert git.reset_soft(repo, "--hard")[0] is False
        assert git.reset_soft(repo, "")[0] is False
        assert git.reset_soft(repo, "no-such-rev")[0] is False

    def test_restore_paths_puts_back_what_the_commit_holds_and_removes_the_rest(self, repo):
        base = sh(repo, "rev-parse", "HEAD")
        write(repo, "app.py", "changed\n")
        write(repo, "docs/later.md", "later\n")
        sh(repo, "add", "-A")
        assert git.restore_paths(repo, base, ["app.py", "docs/later.md"]) == (True, "")
        assert (repo / "app.py").read_text() == "a = 1\nb = 2\nc = 3\n"
        assert not (repo / "docs/later.md").exists()
        assert sh(repo, "status", "--porcelain") == ""

    def test_restore_paths_refuses_what_git_would_read_as_an_option(self, repo):
        assert git.restore_paths(repo, "HEAD", []) == (True, "")
        assert git.restore_paths(repo, "-x", ["app.py"])[0] is False
        assert git.restore_paths(repo, "HEAD", ["-x"])[0] is False
        assert git.restore_paths(repo, "no-such-rev", ["app.py"])[0] is False


# -- the cwd decides the repository (BUG_174, DEC_ADR_007_B174) ---------------------


def _plain_env() -> dict[str, str]:
    """This process's environment without a ``GIT_*`` variable a test exported."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def plain(root: Path, *args: str) -> str:
    """``sh`` with the repository-locating variables a test exported left out."""
    return subprocess.run(
        ["git", *args], cwd=root, env=_plain_env(), check=True, capture_output=True, text=True
    ).stdout.strip()


def _subjects(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "log", "--all", "--format=%s"],
        cwd=root, env=_plain_env(), check=True, capture_output=True, text=True,
    ).stdout
    return [line for line in out.splitlines() if line]


@pytest.fixture
def caller(tmp_path: Path) -> Path:
    """The repository a git hook or ``git bisect run`` would name in GIT_DIR."""
    root = tmp_path / "caller"
    root.mkdir()
    env = _plain_env()
    for args in (
        ["init", "-q", "-b", "trunk"],
        ["config", "user.email", "tests"],
        ["config", "user.name", "T"],
        ["commit", "-q", "--allow-empty", "-m", "seed"],
    ):
        subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)
    return root


class TestTheCwdDecidesTheRepository:
    def test_the_constant_holds_every_variable_git_calls_repository_local(self):
        listed = subprocess.run(
            ["git", "rev-parse", "--local-env-vars"],
            check=True, capture_output=True, text=True,
        ).stdout.split()
        carriers = {"GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}
        assert set(listed) - carriers <= set(git.REPOSITORY_ENV)
        assert not carriers & set(git.REPOSITORY_ENV)

    def test_a_read_answers_for_the_cwd_not_the_callers_git_dir(
        self, repo, caller, monkeypatch
    ):
        monkeypatch.setenv("GIT_DIR", str(caller / ".git"))
        monkeypatch.setenv("GIT_WORK_TREE", str(caller))
        assert git.current_branch(repo) == "work"

    def test_a_write_lands_in_the_cwd_not_the_callers_git_dir(
        self, repo, caller, monkeypatch
    ):
        monkeypatch.setenv("GIT_DIR", str(caller / ".git"))
        write(repo, "new.py", "n = 1\n")
        made, said = git.commit_only(repo, ["new.py"], "into the cwd")
        assert made, said
        assert _subjects(caller) == ["seed"]
        assert plain(repo, "log", "-1", "--format=%s") == "into the cwd"

    def test_a_remote_call_reaches_the_cwds_remote(self, repo, caller, tmp_path, monkeypatch):
        upstream = tmp_path / "upstream.git"
        subprocess.run(
            ["git", "clone", "-q", "--bare", str(repo), str(upstream)],
            env=_plain_env(), check=True, capture_output=True,
        )
        sh(repo, "remote", "add", "origin", str(upstream))
        monkeypatch.setenv("GIT_DIR", str(caller / ".git"))
        fetched, said = git.fetch(repo, "origin", 30)
        assert fetched, said
        assert plain(repo, "rev-parse", "origin/work") == plain(repo, "rev-parse", "work")

    def test_an_index_outside_the_cwds_git_directory_is_dropped(
        self, repo, caller, monkeypatch
    ):
        write(repo, "app.py", "changed\n")
        sh(repo, "add", "app.py")
        monkeypatch.setenv("GIT_INDEX_FILE", str(caller / ".git" / "index"))
        assert git.staged_files(repo) == [Path("app.py")]

    def test_the_environment_drops_every_locating_variable(self, repo, monkeypatch):
        for name in git.REPOSITORY_ENV:
            monkeypatch.setenv(name, "/nowhere")
        monkeypatch.setenv("GIT_AUTHOR_NAME", "kept")
        env = git.repository_env(repo)
        assert not set(git.REPOSITORY_ENV) & set(env)
        assert env["GIT_AUTHOR_NAME"] == "kept"
        assert "GIT_OPTIONAL_LOCKS" not in env
        with git.without_optional_locks():
            assert git.repository_env(repo)["GIT_OPTIONAL_LOCKS"] == "0"

    def test_an_index_in_the_cwds_git_directory_is_kept(self, repo, monkeypatch):
        index = repo / ".git" / "next-index-1.lock"
        monkeypatch.setenv("GIT_INDEX_FILE", str(index))
        assert git.repository_env(repo)["GIT_INDEX_FILE"] == str(index)

    def test_a_relative_index_is_read_from_the_cwd(self, repo, monkeypatch):
        monkeypatch.setenv("GIT_INDEX_FILE", ".git/index.lock")
        assert git.repository_env(repo)["GIT_INDEX_FILE"] == ".git/index.lock"

    def test_an_index_is_dropped_when_git_cannot_be_asked(self, repo, monkeypatch):
        monkeypatch.setenv("GIT_INDEX_FILE", str(repo / ".git" / "index.lock"))

        def missing(*args, **kwargs):
            raise OSError("no git")

        monkeypatch.setattr(git.subprocess, "run", missing)
        assert "GIT_INDEX_FILE" not in git.repository_env(repo)

    def test_an_index_is_dropped_where_the_cwd_is_no_repository(self, tmp_path, monkeypatch):
        monkeypatch.setenv("GIT_INDEX_FILE", str(tmp_path / "index"))
        assert "GIT_INDEX_FILE" not in git.repository_env(tmp_path)


HOOK = """#!{python}
import sys
sys.path.insert(0, {src!r})
from pathlib import Path
from invariant.core import git
staged = git.staged_files(Path.cwd())
Path({out!r}).write_text(
    "\\n".join(sorted(str(p) for p in staged)) if staged is not None else "NONE"
)
"""


class TestThePreCommitHookReadsItsOwnIndex:
    """git names a temporary index to pre-commit for ``commit -a`` and
    ``commit <paths>``; the hook's own read keeps it (DEC_ADR_007_B174)."""

    @pytest.fixture
    def hooked(self, repo, tmp_path):
        out = tmp_path / "staged.txt"
        src = str(Path(git.__file__).resolve().parents[2])
        hook = repo / ".git" / "hooks" / "pre-commit"
        hook.write_text(HOOK.format(python=sys.executable, src=src, out=str(out)))
        hook.chmod(0o755)
        return repo, out

    def _commit(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "commit", "-q", *args], cwd=root, env=_plain_env(),
            check=True, capture_output=True,
        )

    def test_commit_all_sees_what_it_stages(self, hooked):
        root, out = hooked
        write(root, "app.py", "changed\n")
        write(root, "staged.py", "s = 1\n")
        sh(root, "add", "staged.py")
        self._commit(root, "-a", "-m", "all")
        assert out.read_text().split() == ["app.py", "staged.py"]

    def test_commit_of_paths_sees_only_those_paths(self, hooked):
        root, out = hooked
        write(root, "app.py", "changed\n")
        write(root, "staged.py", "s = 1\n")
        sh(root, "add", "staged.py")
        self._commit(root, "-m", "one path", "app.py")
        assert out.read_text().split() == ["app.py"]

    def test_a_linked_worktree_commit_all_sees_what_it_stages(self, hooked, tmp_path):
        root, out = hooked
        linked = tmp_path / "linked"
        sh(root, "worktree", "add", "-q", str(linked), "-b", "side")
        write(linked, "app.py", "changed\n")
        self._commit(linked, "-a", "-m", "in the worktree")
        assert out.read_text().split() == ["app.py"]
