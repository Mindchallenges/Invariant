"""What many commits changed, asked of git once (DEC_ADR_050_I3): it says of each what ``commit_paths``
says of one, and leaves out what git cannot read.
"""

from __future__ import annotations

import subprocess

import pytest

from invariant.core import git


@pytest.fixture
def repo(tmp_path):
    """Commits of every kind: ``sh`` runs git there, ``commit`` changes files and gives the commit's id."""
    def sh(*args, given=None):
        return subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True, text=True,
                              input=given).stdout.strip()

    def commit(message="x", **files):
        for name, text in files.items():
            path = tmp_path / name.replace("__", "/")
            path.parent.mkdir(parents=True, exist_ok=True)
            if text is None:
                path.unlink()
            else:
                path.write_text(text, encoding="utf-8")
        sh("add", "-A")
        sh("commit", "-qm", message, "--allow-empty")
        return sh("rev-parse", "HEAD")

    tmp_path.mkdir(exist_ok=True)
    sh("init", "-q", "-b", "main")
    sh("config", "user.email", "t@example.invalid")
    sh("config", "user.name", "T")
    sh("config", "commit.gpgsign", "false")
    return type("Repo", (), {"root": tmp_path, "sh": staticmethod(sh), "commit": staticmethod(commit)})


@pytest.fixture
def programs(monkeypatch):
    started, run = [], subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda argv, *a, **k: started.append(argv[1]) or run(argv, *a, **k))
    return started


def every_kind(repo):
    first = repo.commit(docs__a="1", docs__b="1", src__x="1")
    changed = repo.commit(docs__a="2", src__x="2")
    empty = repo.commit("nothing at all")
    renamed = repo.commit(docs__a=None, docs__c="2")
    deleted = repo.commit(docs__b=None)
    (repo.root / "docs" / "über und\ttab").write_text("1", encoding="utf-8")
    (repo.root / "docs" / "two\nlines").write_text("1", encoding="utf-8")
    odd = repo.commit()
    repo.sh("checkout", "-q", "-b", "side", first)
    side = repo.commit(docs__side="1")
    repo.sh("checkout", "-q", "main")
    repo.sh("merge", "-q", "--no-ff", "-m", "both", "side")
    merge = repo.sh("rev-parse", "HEAD")
    # A file that is named as one of the commits is, in the top folder.
    (repo.root / changed).write_text("1", encoding="utf-8")
    named = repo.commit()
    return [first, changed, empty, renamed, deleted, odd, side, merge, named]


def test_each_is_said_as_it_is_when_asked_alone(repo):
    commits = every_kind(repo)
    alone = {commit: git.commit_paths(repo.root, commit) for commit in commits}
    assert alone[commits[2]] == [] and alone[commits[4]] == [] and alone[commits[7]] == ["docs/side"]
    assert commits[1] in alone[commits[-1]]
    assert git.paths_of_commits(repo.root, commits) == alone
    # In any order, and each once however often it is named.
    assert git.paths_of_commits(repo.root, [*reversed(commits), *commits]) == alone


def test_one_program_is_started_for_all_of_them(repo, programs):
    commits = [repo.commit(**{f"f{n}": "1"}) for n in range(5)]
    programs.clear()
    assert len(git.paths_of_commits(repo.root, [*commits, "0" * 40, "1" * 40])) == 5
    assert programs == ["diff-tree"]
    programs.clear()
    assert git.paths_of_commits(repo.root, []) == {} and programs == []


def test_what_git_does_not_have_is_left_out(repo):
    first = repo.commit(a="1")
    tree, blob = repo.sh("rev-parse", "HEAD^{tree}"), repo.sh("rev-parse", "HEAD:a")
    assert git.paths_of_commits(repo.root, ["0" * 40, first, tree, blob, "f" * 40]) == {first: ["a"]}


def test_the_users_own_settings_of_git_change_nothing(repo):
    commits = every_kind(repo)
    before = git.paths_of_commits(repo.root, commits)
    for key, value in (("diff.renames", "copies"), ("log.showRoot", "false"), ("core.quotePath", "true"),
                       ("diff.noprefix", "true"), ("log.diffMerges", "combined"), ("diff.relative", "true"),
                       ("log.showSignature", "true"), ("color.ui", "always")):
        repo.sh("config", key, value)
    assert git.paths_of_commits(repo.root, commits) == before


@pytest.mark.parametrize("name", ["main", "-x", "", "abc", "f" * 64, "main\nmain"])
def test_a_name_that_is_no_whole_id_is_asked_about_alone(repo, name):
    """A program that reads names line by line says such a one back, or takes it for something else."""
    first = repo.commit(a="1")
    alone = git.commit_paths(repo.root, name)
    assert git.paths_of_commits(repo.root, [first, name]) == {
        first: ["a"], **({name: alone} if alone is not None else {})}


def test_a_commit_that_is_damaged_takes_no_other_with_it(repo):
    first, middle, last = (repo.commit(**{f"f{n}__g": "1"}) for n in range(3))
    tree = repo.sh("rev-parse", f"{middle}^{{tree}}")
    (repo.root / ".git/objects" / tree[:2] / tree[2:]).unlink()
    said = git.paths_of_commits(repo.root, [first, middle, last])
    assert said[first] == ["f0/g"] and middle not in said
    assert said.get(last) == git.commit_paths(repo.root, last)


def test_a_git_that_does_not_answer_says_nothing_and_is_not_asked_one_by_one(repo, monkeypatch, tmp_path):
    first = repo.commit(a="1")
    asked = []

    def silent(argv, *_, **__):
        asked.append(argv)
        raise subprocess.TimeoutExpired(argv, 30)

    monkeypatch.setattr(subprocess, "run", silent)
    assert git.paths_of_commits(repo.root, [first, "0" * 40]) == {} and len(asked) == 1


def test_a_folder_that_is_no_repository(tmp_path):
    assert git.paths_of_commits(tmp_path, ["0" * 40]) == {}


@pytest.mark.parametrize("raw", [b"M\0docs/a\0", b"{first}\0M\0", b"{first}\0docs/a\0docs/b\0"])
def test_an_answer_that_does_not_read_as_one_is_not_believed(repo, monkeypatch, raw):
    """Each is asked alone then, so a git that answers otherwise takes time and nothing else."""
    first = repo.commit(a="1")
    run = git._run_bytes
    monkeypatch.setattr(git, "_run_bytes", lambda args, *a: (
        (0, raw.replace(b"{first}", first.encode())) if args[0] == "diff-tree" else run(args, *a)))
    assert git.paths_of_commits(repo.root, [first]) == {first: ["a"]}
