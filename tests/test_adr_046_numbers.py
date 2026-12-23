"""ADR-046 increment 2: a number is given once, whichever worktree asks (D11), and
invariant's own backlog writes leave its main checkout clean (D12).

``numbers.json`` in the state root all worktrees share holds the last number given of
each kind. ``item new`` and ``docs decision new`` take theirs from it: one past the
highest of that line, this checkout's files and the main checkout's; every worktree's
the first time. A counter that cannot be trusted is refused, never begun again.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from invariant.cli.main import main
from invariant.core import git as core_git
from invariant.core.errors import StateError
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.domains import docs as docs_domain
from invariant.domains.workitem import WorkItemDomain

REPO = Path(__file__).resolve().parents[1]
INDEX = "Decisions\n=========\n"


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def settings(root: Path, **items) -> None:
    write(root / MANIFEST_RELPATH, yaml.safe_dump({
        "version": 1,
        "project": {"name": "toy", "ecosystems": ["python"]},
        "paths": {"docs": "docs/architecture"},
        "docs": {"needs": {"srcdir": "docs"}},
        "items": {"backend": "markdown", "path": "docs/backlog", **items},
    }))


@pytest.fixture
def main_checkout(tmp_path):
    root = tmp_path / "main"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    settings(root)
    write(root / "docs/conf.py", "extensions = ['sphinx_needs']\n")
    write(root / "docs/architecture/overview.rst", "Overview\n========\n")
    write(root / "docs/decisions/index.rst", INDEX)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "start")
    return root


def worktree(root: Path, name: str) -> Path:
    path = root.parent / name
    git(root, "worktree", "add", "-q", "-b", name, str(path))
    return path


def file_in(root: Path, title: str = "Something", kind: str = "bug", **fields) -> str:
    return WorkItemDomain(Manifest.locate(root)).new(kind, title, fields=fields).id


def record_in(root: Path, title: str = "A choice", **options):
    return docs_domain.new_decision(Manifest.locate(root), title, **options)


def page(root: Path, item_id: str) -> Path:
    return root / "docs/backlog" / f"{item_id}.md"


def by_hand(root: Path, item_id: str) -> None:
    write(page(root, item_id), f"---\nid: {item_id}\ntype: bug\ntitle: By hand\n"
                               "status: filed\n---\n\n")


def counter(root: Path) -> Path:
    return Manifest.locate(root).state_root / "numbers.json"


def lines(root: Path) -> dict:
    return json.loads(counter(root).read_text(encoding="utf-8"))


def backlog(root: Path) -> list[str]:
    folder = root / "docs/backlog"
    return sorted(p.name for p in folder.glob("*")) if folder.is_dir() else []


# -- one number, one entry ------------------------------------------------


class TestAcrossWorktrees:
    def test_twenty_processes_in_two_worktrees_take_twenty_numbers(self, main_checkout):
        trees = [worktree(main_checkout, "one"), worktree(main_checkout, "two")]
        code = (
            "import sys; from pathlib import Path\n"
            "from invariant.core.manifest import Manifest\n"
            "from invariant.domains.workitem import WorkItemDomain\n"
            "print(WorkItemDomain(Manifest.locate(Path(sys.argv[1]))).new('bug', 'x').id)\n"
        )
        env = {**os.environ, "PYTHONPATH": str(REPO / "src")}
        running = [
            subprocess.Popen([sys.executable, "-c", code, str(trees[n % 2])], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for n in range(20)
        ]
        said = [process.communicate(timeout=300) for process in running]
        assert [process.returncode for process in running] == [0] * 20, said
        ids = sorted(out.strip() for out, _err in said)
        assert ids == [f"BUG_{n:03d}" for n in range(1, 21)]
        assert sorted(backlog(trees[0]) + backlog(trees[1])) == [f"{i}.md" for i in ids]

    def test_from_one_commit_two_worktrees_get_two_numbers(self, main_checkout):
        # The shape BUG_113 asks for.
        by_hand(main_checkout, "BUG_006")
        git(main_checkout, "add", "-A")
        git(main_checkout, "commit", "-qm", "six")
        one, two = worktree(main_checkout, "one"), worktree(main_checkout, "two")
        assert (file_in(one), file_in(two), file_in(main_checkout)) == (
            "BUG_007", "BUG_008", "BUG_009")

    def test_a_number_on_an_unlanded_branch_counts_the_first_time(self, main_checkout):
        one, two = worktree(main_checkout, "one"), worktree(main_checkout, "two")
        by_hand(one, "BUG_041")
        git(one, "add", "-A")
        git(one, "commit", "-qm", "not landed")
        assert not counter(main_checkout).exists()
        assert file_in(two) == "BUG_042"

    def test_it_is_not_given_again_once_its_worktree_is_gone(self, main_checkout):
        one = worktree(main_checkout, "one")
        assert file_in(one) == "BUG_001"
        git(main_checkout, "worktree", "remove", "--force", str(one))
        assert file_in(main_checkout) == "BUG_002"

    def test_an_entry_in_the_main_checkout_counts_before_it_is_committed(self, main_checkout):
        one = worktree(main_checkout, "one")
        assert file_in(one) == "BUG_001"
        by_hand(main_checkout, "BUG_030")
        assert file_in(one) == "BUG_031"

    def test_a_retired_number_of_the_main_checkout_counts(self, main_checkout):
        settings(main_checkout, closed_path="docs/closed")
        write(main_checkout / "docs/closed/BUG_050.md", "---\nid: BUG_050\n---\n\n")
        one = worktree(main_checkout, "one")
        settings(one, closed_path="docs/closed")
        (one / "docs/closed").mkdir(parents=True)
        assert file_in(one) == "BUG_051"

    def test_a_worktree_whose_folder_is_gone_is_passed_over(self, main_checkout):
        one = worktree(main_checkout, "one")
        one.rename(one.with_name("moved"))
        assert file_in(main_checkout) == "BUG_001"

    def test_decision_records_have_one_counter_too(self, main_checkout):
        one, two = worktree(main_checkout, "one"), worktree(main_checkout, "two")
        write(one / "docs/decisions/ADR-004-old.rst", "Old\n===\n")
        ids = [record_in(tree).need_id for tree in (two, one, main_checkout)]
        assert ids == ["DEC_ADR_005", "DEC_ADR_006", "DEC_ADR_007"]
        assert (main_checkout / "docs/decisions/ADR-007-a-choice.rst").is_file()

    def test_each_kind_has_a_line_with_the_projects_prefix(self, main_checkout):
        settings(main_checkout, id_prefix="TOY_")
        assert file_in(main_checkout) == "TOY_BUG_001"
        assert file_in(main_checkout, kind="idea") == "TOY_IDEA_001"
        assert file_in(main_checkout) == "TOY_BUG_002"
        record_in(main_checkout)
        assert lines(main_checkout) == {"DEC_ADR": 1, "TOY_BUG": 2, "TOY_IDEA": 1}


# -- what takes no number, and what leaves a gap -----------------------------


class TestWhatIsNotTaken:
    def test_a_dry_run_says_the_number_and_takes_none(self, main_checkout):
        assert record_in(main_checkout, dry_run=True).number == 1
        assert not counter(main_checkout).exists()
        assert record_in(main_checkout).number == 1
        before = counter(main_checkout).read_bytes()
        assert record_in(main_checkout, dry_run=True).number == 2
        assert record_in(main_checkout, dry_run=True).number == 2
        assert counter(main_checkout).read_bytes() == before

    def test_a_failed_write_leaves_a_gap(self, main_checkout, monkeypatch):
        items = WorkItemDomain(Manifest.locate(main_checkout))
        with monkeypatch.context() as patched:
            patched.setattr(items.backend, "add", _full_disk)
            with pytest.raises(OSError, match="full"):
                items.new("bug", "Lost")
        assert backlog(main_checkout) == []
        assert items.new("bug", "Kept").id == "BUG_002"

    def test_the_lock_is_free_while_the_entry_is_written(self, main_checkout, monkeypatch):
        items = WorkItemDomain(Manifest.locate(main_checkout))
        added, others = items.backend.add, []

        def adding(item, **placed):
            others.append(file_in(main_checkout, "Meanwhile"))
            added(item, **placed)

        monkeypatch.setattr(items.backend, "add", adding)
        assert items.new("bug", "First").id == "BUG_001"
        assert others == ["BUG_002"]

    def test_an_id_made_from_a_title_is_untouched(self, main_checkout):
        settings(main_checkout, id_strategy="slug")
        assert file_in(main_checkout, "Drain stalls") == "BUG_DRAIN_STALLS"
        assert file_in(main_checkout, "Drain stalls") == "BUG_DRAIN_STALLS_2"
        assert not counter(main_checkout).exists()

    def test_an_id_given_by_hand_takes_none_and_is_counted_past(self, main_checkout):
        assert file_in(main_checkout, id="BUG_012") == "BUG_012"
        assert not counter(main_checkout).exists()
        assert file_in(main_checkout) == "BUG_013"

    def test_reading_the_backlog_makes_no_counter(self, main_checkout):
        WorkItemDomain(Manifest.locate(main_checkout)).list()
        assert not counter(main_checkout).exists()


def _full_disk(*_args, **_named):
    raise OSError("the disk is full")


# -- a counter that cannot be trusted ----------------------------------------


class TestADamagedCounter:
    @pytest.mark.parametrize("text", [
        "", "{", "[]", "7", '{"BUG": "7"}', '{"BUG": -1}', '{"BUG": true}',
        '{"BUG": null}', '{"BUG": 1.5}',
    ])
    def test_it_is_refused_and_nothing_is_written(self, main_checkout, text):
        by_hand(main_checkout, "BUG_003")
        write(counter(main_checkout), text)
        with pytest.raises(StateError) as refused:
            file_in(main_checkout)
        assert "numbers.json" in str(refused.value)
        assert "no number was taken" in str(refused.value)
        assert backlog(main_checkout) == ["BUG_003.md"]
        assert counter(main_checkout).read_text(encoding="utf-8") == text

    def test_a_dry_run_refuses_it_too(self, main_checkout):
        write(counter(main_checkout), "{")
        with pytest.raises(StateError, match="no number was taken"):
            record_in(main_checkout, dry_run=True)

    @pytest.mark.skipif(os.geteuid() == 0, reason="root opens every file")
    def test_one_that_cannot_be_opened_is_refused(self, main_checkout):
        assert file_in(main_checkout) == "BUG_001"
        counter(main_checkout).chmod(0)
        try:
            with pytest.raises(StateError, match="no number was taken"):
                file_in(main_checkout)
        finally:
            counter(main_checkout).chmod(0o600)
        assert file_in(main_checkout) == "BUG_002"

    def test_a_damaged_line_stops_its_own_kind_only(self, main_checkout):
        write(counter(main_checkout), '{"BUG": "x", "IDEA": 4}')
        assert file_in(main_checkout, kind="idea") == "IDEA_005"
        with pytest.raises(StateError, match="BUG"):
            file_in(main_checkout)

    def test_removed_by_hand_every_worktree_is_read_again(self, main_checkout):
        one = worktree(main_checkout, "one")
        assert [file_in(one), file_in(one)] == ["BUG_001", "BUG_002"]
        counter(main_checkout).unlink()
        assert file_in(main_checkout) == "BUG_003"

    def test_one_that_goes_away_while_a_number_is_taken_is_refused(self, main_checkout):
        from invariant.core import numbers

        write(counter(main_checkout), '{"BUG": 9}')
        by_hand(main_checkout, "BUG_009")
        one = worktree(main_checkout, "one")

        def spent(_path):
            counter(main_checkout).unlink()
            return [1]

        kind = numbers.Kind("BUG", "backlog", 0, (one / "docs/backlog",), spent)
        with pytest.raises(StateError, match="went away"):
            numbers.take(Manifest.locate(one), kind)
        assert not counter(main_checkout).exists()

    def test_a_worktree_that_cannot_be_read_is_refused_by_name(self, main_checkout):
        settings(main_checkout, backend="json", path="docs/items.json")
        git(main_checkout, "commit", "-qam", "json")
        one, two = worktree(main_checkout, "one"), worktree(main_checkout, "two")
        write(one / "docs/items.json", "{ half")
        with pytest.raises(StateError, match="items.json") as refused:
            file_in(two)
        assert "no number was taken" in str(refused.value)
        assert not counter(main_checkout).exists()

    def test_worktrees_git_cannot_list_are_refused(self, main_checkout, monkeypatch):
        monkeypatch.setattr(core_git, "worktrees", lambda _cwd: [])
        with pytest.raises(StateError, match="worktrees"):
            file_in(main_checkout)
        assert backlog(main_checkout) == []

    def test_the_command_says_it_and_files_nothing(self, main_checkout, monkeypatch, capsys):
        write(counter(main_checkout), "{")
        monkeypatch.chdir(main_checkout)
        assert main(["item", "new", "bug", "--title", "x"]) != 0
        assert str(counter(main_checkout)) in capsys.readouterr().err
        assert backlog(main_checkout) == []


# -- where the counter lies ---------------------------------------------------


def in_store(root: Path, store: Path) -> Manifest:
    return Manifest.from_raw(
        {
            "version": 1,
            "project": {"name": root.name, "ecosystems": ["python"]},
            "records": {"backlog": "store"},
            "items": {"backend": "markdown", "path": f"{root.name}/backlog"},
        },
        root=root, path=root / "m.yaml", env={}, store_root=store,
    )


class TestWhereItLies:
    def test_a_store_keeps_its_own_for_every_repository(self, tmp_path):
        made = []
        for name in ("store", "first", "second"):
            made.append(tmp_path / name)
            made[-1].mkdir()
            git(made[-1], "init", "-q", "-b", "main")
        store, first, second = made
        ids = [WorkItemDomain(in_store(root, store)).new("bug", "x").id
               for root in (first, second, first)]
        assert ids == ["BUG_001", "BUG_002", "BUG_003"]
        assert json.loads((store / ".git/invariant/numbers.json").read_text()) == {"BUG": 3}
        assert (store / ".git/invariant/locks/numbers.lock").is_file()
        assert not (in_store(first, store).state_root / "numbers.json").exists()

    def test_a_project_outside_git_counts_its_own_files(self, tmp_path):
        settings(tmp_path)
        by_hand(tmp_path, "BUG_004")
        assert file_in(tmp_path) == "BUG_005"
        assert lines(tmp_path) == {"BUG": 5}


# -- D12: the backlog's own commits -------------------------------------------


class TestTheMainCheckoutStaysClean:
    def test_a_write_to_the_backlog_leaves_it_clean(self, main_checkout, monkeypatch, capsys):
        settings(main_checkout, commit_on_write=True)
        git(main_checkout, "commit", "-qam", "the switch")
        one = worktree(main_checkout, "one")
        assert file_in(one) == "BUG_001"
        monkeypatch.chdir(main_checkout)
        assert main(["item", "new", "bug", "--title", "Filed here"]) == 0
        assert main(["item", "residue", "BUG_002", "--add", "a check"]) == 0
        assert main(["item", "residue", "BUG_002", "--clear", "a check"]) == 0
        assert git(main_checkout, "status", "--porcelain", "--untracked-files=all") == ""
        assert git(main_checkout, "log", "--format=%s", "-3").splitlines() == [
            "Backlog: residue BUG_002", "Backlog: residue BUG_002", "Backlog: new BUG_002"]
        assert "not committed" not in capsys.readouterr().err

    def test_this_project_has_the_switch_on(self):
        raw = yaml.safe_load((REPO / MANIFEST_RELPATH).read_text(encoding="utf-8"))
        assert raw["items"]["commit_on_write"] is True
