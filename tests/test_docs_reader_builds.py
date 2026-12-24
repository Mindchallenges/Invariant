"""When documents are built, from what, and by what steps (ADR-045 I20).

Billing is a small real git repository. Its environment's Python is a script
that writes what the driver would, so the steps, the queue and the copies are
the real ones and no Sphinx is needed; ``test_docs_reader_driver.py`` has that.
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

import pytest
from conftest import write_manifest

from invariant.oracle.documents import builds, sources
from invariant.oracle.documents.builds import Builds, Project
from invariant.oracle.documents.looked import Looked
from invariant.oracle.documents.running import LowPriority, Ran
from invariant.oracle.documents.search import find
from invariant.oracle.documents.sources import NotReadable
from invariant.oracle.documents.why import SENTENCES

#: Stands in for the project's Python: it is handed the driver, the copy and the
#: folder to fill, and makes one page of the text beside ``conf.py``.
STAND_IN = f"""#!{sys.executable}
import json, os, pathlib, sys, time
driver, src, out, drawings = sys.argv[1:]
src, out, drawings = map(pathlib.Path, (src, out, drawings))
text = (src / "index.rst").read_text()
if "HANG" in text:
    time.sleep(600)
if "DIE" in text:
    sys.exit("it broke at " + str(src))
(out / "pages").mkdir()
if text.startswith("DRAW"):
    (out / "images").mkdir()
    (out / "images" / f"drawn-{{text.split()[1]}}.png").write_text("x")
    (out / "images" / "once-x.png").write_text("x")
    text += " (" + ",".join(sorted(p.name for p in drawings.iterdir())) + ")" if drawings.is_dir() else ""
(src / "_left_behind").write_text("x")
body = "<p>" + text + "|" + os.environ.get("SECRET_KEY", "no key") + "</p>"
(out / "pages/1.json").write_text(json.dumps(dict(name="index", address="index.html", title="Billing",
    body=body, contents="", before=None, after=None, source="index.rst")))
(out / "book.json").write_text(json.dumps(dict(title="Billing", front="index", images="_images",
    pages=[dict(name="index", title="Billing", depth=0, part=None, loose=False, file=1)])))
(out / "said.json").write_text(json.dumps(dict(format=1, count=0, warnings=[],
    error="ConfigError: no theme" if "WRONG" in text else None)))
"""


def git(cwd, *args):
    done = subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                           "-c", "commit.gpgsign=false", *args],
                          cwd=str(cwd), capture_output=True, text=True, check=True)
    return done.stdout.strip()


def write(root, name, text):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def commit(root, text="work"):
    git(root, "add", "-A")
    git(root, "commit", "-qm", text)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def billing(tmp_path):
    root = tmp_path / "billing"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    write_manifest(root, {"version": 1, "project": {"name": "Billing"}, "docs": {"format": "sphinx"}})
    write(root, ".gitignore", ".venv/\n")
    write(root, "docs/conf.py", "project = 'Billing'\n")
    write(root, "docs/index.rst", "first")
    write(root, "docs/architecture/overview.rst", "Overview\n")
    write(root, "src/pay.py", "")
    commit(root)
    python = write(root, "docs/.venv/bin/python", STAND_IN)
    python.chmod(0o755)
    write(root, "docs/.venv/invariant-requirements.sha256", "tools-1\n")
    return root


@pytest.fixture
def project(billing):
    return Project("billing-key", billing)


@pytest.fixture
def made(tmp_path, project):
    clock = iter(range(100, 200))
    built = Builds(tmp_path / "home", lambda: [project], LowPriority(), clock=lambda: next(clock))
    yield built
    built.close()


def text(standing):
    return standing.edition.part("index", 0).blocks[0].node.text


def snapshot(root):
    """Every file of the project with its bytes and its time, and what git says."""
    files = {str(p.relative_to(root)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
             for p in sorted(root.rglob("*")) if p.is_file()}
    # The status last: git itself may write its index when it is asked.
    return files, subprocess.run(["git", "--no-optional-locks", "status", "--porcelain", "--ignored"],
                                 cwd=root, capture_output=True, check=True).stdout


# -- a landed build ------------------------------------------------------------


def test_the_landed_documents_are_built_and_the_project_is_untouched(made, billing, project):
    write(billing, "docs/index.rst", "an edit nobody landed")
    write(billing, "docs/new.rst", "x")
    before = snapshot(billing)
    made.look()
    assert (made.standing(project).edition, made.standing(project).why) == (None, "making")
    assert made.step() and not made.step()
    now = made.standing(project)
    assert text(now) == "first|no key" and (now.why, now.sentence, now.since) == (None, None, 100)
    assert snapshot(billing) == before
    assert not (made.shelf(project).folder.parent / ".making").exists()


def test_a_secret_of_the_agent_is_not_told_to_a_build(made, project, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "hunter2")
    made.look()
    made.step()
    assert text(made.standing(project)) == "first|no key"


def test_it_is_built_again_only_when_something_under_the_documents_landed(made, billing, project):
    made.look()
    made.step()
    write(billing, "src/pay.py", "x = 1\n")
    new = commit(billing)
    made.look()
    assert not made.step()
    shown = made.shelf(project).record().shown
    assert shown.of == new != shown.made_of and shown.since == 100
    made.look()
    assert not made.step()
    write(billing, "docs/index.rst", "second")
    commit(billing)
    made.look()
    made.look()
    now = made.standing(project)
    assert text(now).startswith("first") and now.why == "making"
    assert made.step() and not made.step()
    assert text(made.standing(project)).startswith("second")


def test_a_failed_build_leaves_the_last_one_and_is_not_tried_again(made, billing, project):
    made.look()
    made.step()
    write(billing, "docs/index.rst", "WRONG")
    commit(billing)
    made.look()
    assert made.step()
    now = made.standing(project)
    assert text(now).startswith("first") and (now.why, now.since) == ("failed", 100)
    assert made.shelf(project).record().failed.detail == "ConfigError: no theme"
    write(billing, "src/pay.py", "x = 2\n")
    commit(billing)
    made.look()
    assert not made.step() and made.standing(project).why == "failed"
    write(billing, "docs/.venv/invariant-requirements.sha256", "tools-2\n")
    made.look()
    assert made.step()
    write(billing, "docs/index.rst", "right again")
    commit(billing)
    made.look()
    assert made.step()
    assert text(made.standing(project)).startswith("right again")
    assert made.standing(project).why is None


def test_a_build_that_breaks_says_what_it_printed_without_our_folder(made, billing, project):
    write(billing, "docs/index.rst", "DIE")
    commit(billing)
    made.look()
    made.step()
    now = made.standing(project)
    assert now.edition is None and now.why == "failed"
    assert made.shelf(project).record().failed.detail == "it broke at /copy/docs"


def test_a_build_that_hangs_is_ended_and_said(tmp_path, billing, project):
    write(billing, "docs/index.rst", "HANG")
    commit(billing)
    slow = Builds(tmp_path / "home", lambda: [project], LowPriority(), seconds=5)
    slow.look()
    slow.step()
    assert slow.standing(project).why == "too-long"
    slow.look()
    assert not slow.step()


def test_a_deleted_build_is_made_again(made, project):
    made.look()
    made.step()
    shutil.rmtree(made.shelf(project).folder / "landed")
    made.look()
    assert made.standing(project).edition is None and made.step()
    assert made.standing(project).edition is not None


def test_documents_git_is_told_to_leave_out_of_an_archive_are_read(made, billing, project):
    write(billing, ".gitattributes", "docs export-ignore\n")
    commit(billing)
    made.look()
    made.step()
    assert text(made.standing(project)).startswith("first")


def test_a_disk_that_takes_nothing_is_a_failure_and_no_loop(made, project, monkeypatch):
    def full(*_):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(sources, "unpack", full)
    made.look()
    made.step()
    assert made.standing(project).why == "unreadable"
    made.look()
    assert not made.step()


# -- why not -------------------------------------------------------------------


def test_each_project_says_why_it_has_no_documents(tmp_path, billing, capsys):
    bare = tmp_path / "bare"
    bare.mkdir()
    write_manifest(bare, {"version": 1, "project": {"name": "Website"}})
    toolless = tmp_path / "toolless"
    git(tmp_path, "clone", "-q", str(billing), str(toolless))
    unlanded = tmp_path / "unlanded"
    unlanded.mkdir()
    git(unlanded, "init", "-q", "-b", "main")
    write_manifest(unlanded, {"version": 1, "project": {"name": "Shop"}})
    commit(unlanded)
    shutil.copytree(billing / "docs", unlanded / "docs")
    no_git = tmp_path / "no-git"
    shutil.copytree(unlanded, no_git, ignore=shutil.ignore_patterns(".git"))
    roots = {"no-documents": bare, "no-tools": toolless, "unreadable": tmp_path / "nothing"}
    every = [Project(why, root) for why, root in roots.items()]
    every += [Project("unlanded", unlanded), Project("no-git", no_git), Project("fine", billing)]
    built = Builds(tmp_path / "home", lambda: every, LowPriority())
    built.look()
    whys = {p.key: built.standing(p).why for p in every}
    assert whys == {"no-documents": "no-documents", "no-tools": "no-tools",
                    "unreadable": "unreadable", "unlanded": "no-documents", "no-git": "unreadable",
                    "fine": "making"}
    assert built.standing(every[0]).sentence == SENTENCES["no-documents"]
    assert built.step() and not built.step()


def test_one_project_that_raises_does_not_keep_the_others(made, project, monkeypatch, capsys):
    real = sources.landed

    def landed(root):
        if root.name == "broken":
            raise PermissionError("no")
        return real(root)

    monkeypatch.setattr(sources, "landed", landed)
    broken = Project("broken", Path("broken"))
    made._projects = lambda: [broken, project]
    made.look()
    assert made.standing(broken).why == "unreadable" and made.step()
    assert "PermissionError" in capsys.readouterr().err


def test_every_sentence_is_plain():
    for sentence in SENTENCES.values():
        assert sentence.endswith(".") and not set(sentence) & set("/`_$") and "invariant" not in sentence


# -- drafts --------------------------------------------------------------------


@pytest.fixture
def worktree(billing):
    folder = billing.parent / "wt"
    git(billing, "worktree", "add", "-q", str(folder), "-b", "session/a")
    return folder


def test_a_draft_is_built_from_the_worktree_when_somebody_opens_it(made, project, worktree):
    write(worktree, "src/pay.py", "x = 3\n")
    assert made.draft(project, "s-1", worktree).why == "unchanged" and not made.step()
    write(worktree, "docs/index.rst", "drafted")
    write(worktree, "docs/extra.rst", "not added yet")
    before = snapshot(worktree)
    assert made.draft(project, "s-1", worktree).why == "making"
    assert made.step()
    now = made.draft(project, "s-1", worktree)
    assert text(now).startswith("drafted") and now.why is None and not made.step()
    assert snapshot(worktree) == before
    made.look()
    made.step()
    assert text(made.standing(project)).startswith("first")


def test_a_draft_is_built_again_when_its_documents_changed(made, project, worktree):
    write(worktree, "docs/index.rst", "one")
    commit(worktree)
    made.draft(project, "s-1", worktree)
    made.step()
    write(worktree, "docs/index.rst", "WRONG")
    assert made.draft(project, "s-1", worktree).why == "making"
    write(worktree, "docs/index.rst", "WRONG too")
    made.draft(project, "s-1", worktree)
    assert made.step() and not made.step()
    now = made.draft(project, "s-1", worktree)
    assert text(now).startswith("one") and now.why == "failed" and not made.step()


def test_a_draft_goes_before_what_nobody_waits_for(made, project, worktree):
    write(worktree, "docs/index.rst", "drafted")
    made.look()
    made.draft(project, "s-1", worktree)
    made.step()
    assert made.standing(project, "s-1").edition is not None
    assert made.standing(project).why == "making"


def test_documents_kept_in_a_store_have_no_draft(project, worktree, monkeypatch, billing):
    monkeypatch.setattr(sources.needs_reader, "srcdir_of", lambda m, tree=None: billing / "docs")
    with pytest.raises(NotReadable) as refused:
        sources.draft(billing, worktree)
    assert refused.value.why == "unchanged"


# -- copies --------------------------------------------------------------------


def archive(path, *members):
    with tarfile.open(path, "w") as tar:
        for name, kind, value in members:
            member = tarfile.TarInfo(name)
            member.type = kind
            data = b""
            if kind == tarfile.REGTYPE:
                data = value.encode()
                member.size = len(data)
            else:
                member.linkname = value
            tar.addfile(member, io.BytesIO(data))
    return path


def test_an_archive_writes_nothing_outside_its_folder(tmp_path):
    to = tmp_path / "in" / "copy"
    to.mkdir(parents=True)
    sources.unpack(archive(
        tmp_path / "a.tar", ("up", tarfile.SYMTYPE, ".."), ("up/stolen", tarfile.REGTYPE, "x"),
        ("../out", tarfile.REGTYPE, "x"), ("/abs", tarfile.REGTYPE, "x"), ("d", tarfile.DIRTYPE, ""),
        ("d/a", tarfile.REGTYPE, "kept"), ("d/b", tarfile.SYMTYPE, "a"),
        ("d/passwd", tarfile.SYMTYPE, "/etc/passwd"), ("dev", tarfile.FIFOTYPE, ""),
        ("hard", tarfile.LNKTYPE, "../../a.tar")), to)
    found = sorted(str(p.relative_to(tmp_path)) for p in (tmp_path / "in").rglob("*"))
    assert found == ["in/copy", "in/copy/d", "in/copy/d/a", "in/copy/d/b", "in/copy/up",
                     "in/copy/up/stolen"]
    assert (to / "d/b").read_text() == "kept" and not (to / "up").is_symlink()


def test_a_worktrees_copy_has_its_links_and_not_what_was_deleted(billing, worktree, tmp_path):
    (worktree / "docs/link.rst").symlink_to("index.rst")
    (worktree / "docs/key").symlink_to(Path.home())
    (worktree / "src/pay.py").unlink()
    write(worktree, "docs/.venv/ignored", "x")
    to = tmp_path / "copy"
    to.mkdir()
    sources.gather(sources.draft(billing, worktree), to)
    assert (to / "docs/link.rst").read_text() == "first" and (to / "docs/link.rst").is_symlink()
    assert not os.path.lexists(to / "docs/key") and not (to / "src/pay.py").exists()
    assert not (to / "docs/.venv").exists()


def test_what_git_cannot_say_counts_as_changed(billing):
    source = sources.landed(billing)
    assert sources.changed(source, "0" * 40) and not sources.changed(source, source.of)


def test_a_worktree_git_cannot_list_is_refused(billing, tmp_path):
    source = sources.landed(billing)
    with pytest.raises(NotReadable):
        list(sources._names(tmp_path))
    assert sources.archives(source) == ((source.of, "."), (f"{source.of}:docs", "docs"))


def test_documents_whose_folder_leads_elsewhere_are_refused(billing, tmp_path, monkeypatch):
    monkeypatch.setattr(sources.git, "toplevel", lambda _: tmp_path / "other")
    monkeypatch.setattr(sources.git, "resolve_commit", lambda *_: "c")
    with pytest.raises(NotReadable, match="leads out"):
        sources.landed(billing)


# -- running a program ---------------------------------------------------------


def sh(line, seconds=60.0, programs=None, cwd=Path("/")):
    return (programs or LowPriority()).run(["/bin/sh", "-c", line], cwd, dict(os.environ), seconds)


def test_a_program_steps_back_and_says_what_it_printed():
    ran = sh("ps -o nice= -p $$; echo wrong >&2; exit 3")
    assert ran.code == 3 and ran.said.split() == [str(min(os.nice(0) + 15, 20)), "wrong"]
    assert len(sh("yes | head -c 100000").said) <= 4000


def test_a_program_that_is_not_there_is_no_exception(tmp_path):
    assert LowPriority().run(["true"], tmp_path / "nowhere", {}, 5).code == 127


def gone(pid, patience=60):
    until = time.monotonic() + patience
    while time.monotonic() < until:
        state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True,
                               check=False).stdout.strip()
        if not state or state.startswith("Z"):
            return True
        time.sleep(0.1)
    return False


def test_what_hangs_is_ended_with_all_it_started(tmp_path):
    ran = sh(f"sleep 600 & echo $! > {tmp_path}/pid; wait", seconds=10)
    assert ran.code is None
    assert gone(int((tmp_path / "pid").read_text()))


def test_stopping_ends_what_runs_and_starts_nothing_more(tmp_path):
    programs = LowPriority()
    found = []
    thread = threading.Thread(target=lambda: found.append(
        sh(f"touch {tmp_path}/up; sleep 600", 600, programs)))
    thread.start()
    until = time.monotonic() + 120
    while not (tmp_path / "up").exists() and time.monotonic() < until:
        time.sleep(0.05)
    programs.stop()
    thread.join(60)
    assert found == [Ran(None)] and sh("echo no", programs=programs) == Ran(None)


# -- the agent's thread --------------------------------------------------------


def test_the_thread_builds_what_is_due_and_ends_with_the_agent(made, project):
    made.start(every=0.1)
    until = time.monotonic() + 300
    while made.standing(project).edition is None and time.monotonic() < until:
        time.sleep(0.1)
    assert made.standing(project).edition is not None
    made.close()
    assert not made._thread.is_alive() and not made.step()


def test_a_look_that_raises_is_said_and_tried_again(tmp_path, capsys):
    calls = []

    def projects():
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("the index broke")
        return []

    built = Builds(tmp_path, projects, LowPriority())
    built.start(every=0.01)
    until = time.monotonic() + 60
    while len(calls) < 3 and time.monotonic() < until:
        time.sleep(0.01)
    built.close()
    assert len(calls) >= 3 and "the index broke" in capsys.readouterr().err


def test_a_build_the_agent_ended_is_no_failure(made, project):
    made.look()
    made._programs.stop()
    made._closing = False
    made._make(builds._Job(project, sources.landed(project.root)))
    assert made.shelf(project).record().failed.why == "too-long"
    made._closing = True
    made.shelf(project).put(made_empty(made), "c", 1.0)
    made._make(builds._Job(project, sources.landed(project.root)))
    assert made.shelf(project).record().failed is None


def made_empty(built):
    folder = built._root / "empty"
    folder.mkdir()
    return folder


def test_the_folder_of_builds_is_the_users_alone(made, project):
    made.look()
    made.step()
    assert stat.S_IMODE(made._root.stat().st_mode) == 0o700


# -- what follows a landed build -----------------------------------------------


def searched(made, word):
    return [row.hits[0].page for row in find(made.index.path, word).rows]


def test_a_landed_build_can_be_searched_and_a_draft_cannot(made, billing, project, worktree):
    made.look()
    made.step()
    assert searched(made, "first") == ["index"]
    write(worktree, "docs/index.rst", "drafted")
    made.draft(project, "s-1", worktree)
    made.step()
    assert searched(made, "drafted") == [] and searched(made, "first") == ["index"]
    write(billing, "docs/index.rst", "second")
    commit(billing)
    made.look()
    made.step()
    assert searched(made, "first") == [] and searched(made, "second") == ["index"]


def test_a_lost_index_is_filled_again_without_a_build(made, project):
    made.look()
    made.step()
    since = made.standing(project).since
    made.index.path.unlink()
    made.look()
    assert made.standing(project).why is None
    assert made.step() and not made.step()
    assert searched(made, "first") == ["index"] and made.standing(project).since == since


def test_an_index_that_cannot_be_filled_is_said_and_tried_once(made, project, monkeypatch, capsys):
    real = made._programs.run
    monkeypatch.setattr(made._programs, "run", lambda argv, *rest: Ran(1, "no space") if
                        "invariant.oracle.documents.index" in argv else real(argv, *rest))
    made.look()
    made.step()
    assert text(made.standing(project)).startswith("first") and made.standing(project).why is None
    assert "no space" in capsys.readouterr().err
    made.look()
    assert not made.step()


def test_a_page_says_when_a_landed_change_last_touched_it(made, billing, project):
    environ = {**os.environ, "GIT_COMMITTER_DATE": "@1000000000 +0000"}
    write(billing, "docs/index.rst", "dated")
    git(billing, "add", "-A")
    subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c",
                    "commit.gpgsign=false", "commit", "-qm", "x"], cwd=billing, env=environ, check=True)
    write(billing, "src/pay.py", "later = 1\n")
    commit(billing)
    made.look()
    made.step()
    assert [leaf.changed for leaf in made.standing(project).edition.book().pages] == [1000000000.0]


def test_the_first_build_of_a_project_is_noted_as_seen(made, billing, project, tmp_path):
    made.look()
    made.step()
    looked = Looked(tmp_path / "home", project.key)
    assert looked.last("index") is not None
    write(billing, "docs/index.rst", "second")
    commit(billing)
    made.look()
    made.step()
    news, = looked.news(made.standing(project).edition)
    assert (news.page, news.what) == ("index", "changed") and news.when is not None


def test_drawings_are_kept_for_the_next_build_and_only_those_in_use(made, billing, project):
    write(billing, "docs/index.rst", "DRAW one")
    commit(billing)
    made.look()
    made.step()
    kept = made.shelf(project).drawings
    assert [p.name for p in kept.iterdir()] == ["drawn-one.png"]
    write(billing, "docs/index.rst", "DRAW two")
    commit(billing)
    made.look()
    made.step()
    assert [p.name for p in kept.iterdir()] == ["drawn-two.png"]
    assert text(made.standing(project)).startswith("DRAW two (drawn-one.png)")


def test_what_is_kept_of_a_project_no_longer_registered_goes(tmp_path, billing, project):
    other = tmp_path / "other"
    shutil.copytree(billing, other)
    every = [project, Project("other-key", other)]
    built = Builds(tmp_path / "home", lambda: every, LowPriority())
    built.look()
    assert built.step() and built.step()
    gone = built.shelf(every[1]).folder
    (gone.parent / "notes").mkdir()
    del every[1]
    built.look()
    assert not gone.exists() and built.shelf(project).edition() is not None
    assert (gone.parent / "notes").exists() and set(built.index.filled()) == {project.key}


def test_a_failed_or_empty_reading_of_the_projects_deletes_nothing(made, project):
    made.look()
    made.step()

    def broken():
        yield project
        raise OSError("the list cannot be read")

    made._projects = broken
    with pytest.raises(OSError, match="cannot be read"):
        made.look()
    made._projects = list
    made.look()
    assert made.shelf(project).edition() is not None and made.index.filled()
