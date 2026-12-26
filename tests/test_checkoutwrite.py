"""ADR-045 I19B: files written and committed in the checkouts they lie in, or put back."""

from __future__ import annotations

import pytest
from settings_projects import git, make

from invariant.cli.main import CheckoutCommitter
from invariant.core.errors import InvariantError
from invariant.domains.checkoutwrite import blocked, checkouts, written


@pytest.fixture
def billing(tmp_path):
    root = make(tmp_path / "billing", "Billing")
    (root / "docs").mkdir()
    for name in ("rules", "page"):
        (root / "docs" / name).write_text(f"{name}\r\n", newline="")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "docs")
    return root


@pytest.fixture
def copy(billing, tmp_path):
    git(billing, "worktree", "add", "-q", str(tmp_path / "copy"), "-b", "work")
    return tmp_path / "copy"


def refuse(root):
    hook = root / ".git" / "hooks" / "pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho 'not on my watch' >&2\nexit 1\n")
    hook.chmod(0o755)


class TestWhyNot:
    def test_nothing_is_in_the_way(self, billing):
        assert blocked([billing / "docs" / "rules", billing / "docs" / "new"]) is None

    def test_changes_nobody_has_kept(self, billing):
        (billing / "docs" / "page").write_text("mine")
        assert blocked([billing / "docs" / "rules"]) is None
        assert blocked([billing / "docs" / "rules", billing / "docs" / "page"]) == "unsaved"

    @pytest.mark.parametrize("name", ["MERGE_HEAD", "index.lock"])
    def test_something_else_is_under_way(self, billing, name):
        (billing / ".git" / name).write_text("x")
        assert blocked([billing / "docs" / "rules"]) == "under-way"

    def test_a_tasks_own_copy(self, billing, copy):
        assert blocked([billing / "docs" / "rules", copy / "docs" / "rules"]) == "worktree"

    def test_no_history_at_all(self, tmp_path):
        assert blocked([tmp_path / "plain" / "rules"]) == "unanswered"

    def test_git_gives_no_answer(self, billing, monkeypatch):
        monkeypatch.setattr("invariant.core.git.changed_under", lambda top, paths: None)
        assert blocked([billing / "docs" / "rules"]) == "unanswered"

    def test_somebody_has_the_documents(self, billing):
        asked = []

        def admit(paths):
            asked.append(paths)
            raise InvariantError("task 1a2b holds them")

        assert blocked([billing / "docs" / "rules"], admit) == "held"
        assert asked == [[billing / "docs" / "rules"]]
        assert blocked([billing / "docs" / "rules"], lambda paths: None) is None


def test_git_is_asked_about_a_folder_once(billing, monkeypatch):
    from invariant.domains import checkoutwrite

    asked, real = [], checkoutwrite.git.toplevel
    monkeypatch.setattr(checkoutwrite.git, "toplevel", lambda at: asked.append(at) or real(at))
    pages = [billing / "docs" / f"page-{n}" for n in range(30)]
    assert blocked([*pages, billing / "docs" / "rules", billing / "AGENTS"]) is None
    assert len(asked) == 2


def test_the_checkouts_are_in_the_order_of_their_paths(billing, copy, tmp_path):
    website = make(tmp_path / "website", "Website")
    found = checkouts([website / "b", billing / "docs" / "rules", copy / "a", website / "new" / "a",
                       tmp_path / "plain"])
    assert list(found.items()) == [
        (website.resolve(), ["b", "new/a"]), (billing.resolve(), ["docs/rules"])]


class TestWriting:
    def files(self, root):
        return {root / "docs" / "rules": "new\r\n", root / "docs" / "parts" / "one": "one\n",
                root / "docs" / "page": None}

    def test_they_are_one_commit_and_nothing_else_is_in_it(self, billing):
        (billing / "docs" / "other").write_text("somebody's")
        assert written(self.files(billing), "Rules: one", CheckoutCommitter) is None
        assert git(billing, "log", "-1", "--format=%s") == "Rules: one"
        assert git(billing, "show", "--name-status", "--format=", "HEAD").split() == [
            "D", "docs/page", "A", "docs/parts/one", "M", "docs/rules"]
        assert (billing / "docs" / "rules").read_bytes() == b"new\r\n"
        assert git(billing, "status", "--porcelain") == "?? docs/other"

    def test_a_refused_commit_leaves_nothing_of_it(self, billing):
        refuse(billing)
        head = git(billing, "rev-parse", "HEAD")
        assert "not on my watch" in written(self.files(billing), "Rules: one", CheckoutCommitter)
        assert (billing / "docs" / "rules").read_bytes() == b"rules\r\n"
        assert (billing / "docs" / "page").exists() and not (billing / "docs" / "parts").exists()
        assert git(billing, "status", "--porcelain") == ""
        assert git(billing, "rev-parse", "HEAD") == head
        # So the next one is not refused for what the first one left.
        assert blocked(self.files(billing)) is None

    def test_what_one_repository_took_is_taken_back_where_another_refuses(self, billing, tmp_path):
        website = make(tmp_path / "website", "Website")
        refuse(website)
        files = {**self.files(billing), website / "AGENTS": "x"}
        assert "not on my watch" in written(files, "Rules: one", CheckoutCommitter)
        assert git(billing, "log", "-2", "--format=%s").splitlines() == [
            "Taken back: Rules: one", "Rules: one"]
        assert (billing / "docs" / "rules").read_bytes() == b"rules\r\n"
        for root in (billing, website):
            assert git(root, "status", "--porcelain") == ""

    def test_a_fault_on_the_way_puts_them_back_too(self, billing):
        class Broken:
            def __init__(self, root):
                pass

            def commit(self, paths, message):
                raise OSError("no more room")

        with pytest.raises(OSError, match="room"):
            written(self.files(billing), "Rules: one", Broken)
        assert git(billing, "status", "--porcelain") == ""
