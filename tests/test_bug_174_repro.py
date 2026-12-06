"""Repro for BUG_174 — see the work-item entry.

Failed while the defect was live; the fix deleted the expected-failure
wrapper and left the assertion unchanged.

The symptom is the SUITE's: run under a caller that exports GIT_DIR (git
bisect run, a git hook, rebase --exec), the tests' own throwaway repositories
write into the caller's repository. The caller's
environment exists before any fixture runs, so this test cannot set the
variables in its own process and expect conftest to see them first: it builds
a scratch "caller" repository in tmp_path, exports GIT_DIR at it (through
monkeypatch, to this test only), and runs a one-test inner pytest session that
loads the suite's real conftest and calls the suite's real helper
(``new_repo`` from test_adr_014_migrate: git init + commit "init" in its own
temporary directory). The assertion is on the scratch repository afterwards.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parent

INNER = '''
from test_adr_014_migrate import new_repo


def test_a_throwaway_repository(tmp_path, monkeypatch):
    for key in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(key, "T")
    for key in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(key, "t@example.invalid")
    new_repo(tmp_path / "throwaway")
'''

IDENTITY = {
    "GIT_AUTHOR_NAME": "T",
    "GIT_AUTHOR_EMAIL": "t@example.invalid",
    "GIT_COMMITTER_NAME": "T",
    "GIT_COMMITTER_EMAIL": "t@example.invalid",
}


def _clean_env() -> dict[str, str]:
    """This process's environment minus every GIT_* variable, plus an author."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return {**env, **IDENTITY}


def _scratch_state(scratch: Path) -> tuple[list[str], str]:
    env = _clean_env()
    subjects = subprocess.run(
        ["git", "log", "--all", "--format=%s"],
        cwd=scratch, env=env, capture_output=True, text=True, check=True,
    ).stdout.split("\n")
    bare = subprocess.run(
        ["git", "config", "--local", "core.bare"],
        cwd=scratch, env=env, capture_output=True, text=True, check=False,
    ).stdout.strip()
    return [s for s in subjects if s], bare


def test_BUG_174_suite_git_helpers_never_write_into_the_callers_repository(
    tmp_path, monkeypatch
):
    # The "caller's" repository: one commit, a normal (non-bare) checkout.
    scratch = tmp_path / "caller"
    scratch.mkdir()
    env = _clean_env()
    for args in (
        ["init", "-q", "-b", "main"],
        ["commit", "-q", "--allow-empty", "-m", "seed"],
    ):
        subprocess.run(["git", *args], cwd=scratch, env=env, check=True,
                       capture_output=True)
    before = _scratch_state(scratch)
    assert before == (["seed"], "false")

    inner_dir = tmp_path / "inner"
    inner_dir.mkdir()
    (inner_dir / "test_inner_probe.py").write_text(INNER, encoding="utf-8")

    # What git bisect run / a git hook hands its child: set for this test only.
    # GIT_DIR alone, as the entry's probe names it: with GIT_WORK_TREE also
    # set, ``git add -A`` stages the caller's (clean) work tree, the helper's
    # commit finds nothing to commit, and the leak — a re-init of the caller's
    # repository — leaves no trace this test could read.
    monkeypatch.setenv("GIT_DIR", str(scratch / ".git"))
    monkeypatch.delenv("GIT_WORK_TREE", raising=False)
    monkeypatch.setenv(
        "PYTHONPATH", os.pathsep.join(filter(None, [str(TESTS), os.environ.get("PYTHONPATH")]))
    )
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)

    inner = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q",
            "-p", "no:cacheprovider", "-p", "no:xdist", "-p", "conftest",
            "--rootdir", str(inner_dir), "-c", os.devnull,
            "--basetemp", str(tmp_path / "inner-tmp"),
            str(inner_dir / "test_inner_probe.py"),
        ],
        cwd=inner_dir, capture_output=True, text=True, timeout=120, check=False,
    )
    assert "1 passed" in inner.stdout or "1 failed" in inner.stdout, (
        "inner session did not run its one test:\n" + inner.stdout + inner.stderr
    )

    subjects, bare = _scratch_state(scratch)
    assert (subjects, bare) == (["seed"], "false"), (
        "the suite's throwaway-repository helper wrote into the caller's "
        f"repository: commits now {subjects!r}, core.bare={bare!r} "
        f"(was ['seed'], 'false')"
    )
