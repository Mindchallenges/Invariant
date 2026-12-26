"""What the notes are lent of a project (``cli/note_wiring``, ADR-045 I24B): its line as the
notebook asks it, the scan for private text, what becomes of a note there, and what the two
commands are handed. Over a real repository; the stand-in of the other tests is held to the same
cases as the line itself.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from note_sorters import StandIn

from invariant.cli import main as cli
from invariant.cli import note_wiring
from invariant.cli.main import main
from invariant.core.errors import GateFailure, InvariantError, UsageError
from invariant.core.manifest import SORT_NOTES_PROMPT, Manifest
from invariant.core.queue import DONE, FAILED, QUEUED, STARTED
from invariant.oracle.documents.notebook import Notebook

#: Not a person's: the domain is one nobody can have.
PRIVATE = "somebody@example.com"


def git(root: Path, *argv: str) -> None:
    subprocess.run(["git", *argv], cwd=root, check=True, capture_output=True)


class Shop:
    """A project with a backlog and a line, and its settings."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.key = "shop"

    def set(self, **settings) -> None:
        path = Manifest.locate(self.root).path
        found = yaml.safe_load(path.read_text())
        for name, value in settings.items():
            at = found
            *way, last = name.split("__")
            for step in way:
                at = at.setdefault(step, {})
            at[last] = value
        path.write_text(yaml.safe_dump(found))

    @property
    def queue(self):
        return cli._queue_of(Manifest.locate(self.root))

    def root_of(self, project: str) -> Path:
        if project != self.key:
            raise UsageError(f"no project {project}")
        return self.root


@pytest.fixture
def shop(tmp_path, monkeypatch) -> Shop:
    root = tmp_path / "shop"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "t@example.invalid")
    git(root, "config", "user.name", "T")
    monkeypatch.chdir(root)
    assert main(["init", "--home", "repo", "--name", "shop"]) == 0
    git(root, "add", "-A")
    git(root, "commit", "-qm", "the start")
    return Shop(root)


# -- the line, and what stands in for it --------------------------------------------------------


class Real:
    """The line itself, with what the stand-in's tests do to it."""

    def __init__(self, shop: Shop) -> None:
        self.shop = shop
        self.sorter = note_wiring.LineSorter(shop.root_of, lambda root: shop.queue)

    def hand(self, project):
        return self.sorter.hand(project)

    def stands(self, project, entry):
        return self.sorter.stands(project, entry)

    def goes(self, project, entry, state):
        self.shop.queue.mark(entry, state)

    def takes_off(self, project, entry):
        self.shop.queue.remove(entry)


@pytest.fixture(params=["the line", "the stand-in"])
def line(request, shop):
    return Real(shop) if request.param == "the line" else StandIn()


class TestWhoSortsTheNotes:
    def test_two_notes_have_one_task(self, line):
        first = line.hand("shop")
        assert line.stands("shop", first) == QUEUED and line.hand("shop") == first
        line.goes("shop", first, STARTED)
        assert line.hand("shop") == first and line.stands("shop", first) == STARTED

    @pytest.mark.parametrize("over", [DONE, FAILED])
    def test_one_that_is_over_is_followed_by_another(self, line, over):
        first = line.hand("shop")
        line.goes("shop", first, over)
        second = line.hand("shop")
        assert second != first
        assert (line.stands("shop", first), line.stands("shop", second)) == (over, QUEUED)

    def test_one_that_was_taken_off(self, line):
        first = line.hand("shop")
        line.takes_off("shop", first)
        assert line.stands("shop", first) is None and line.hand("shop") != first

    def test_a_line_that_cannot_be_used_raises_what_the_notebook_expects(self, line, shop):
        if isinstance(line, StandIn):
            line.shut = True
        else:
            path = shop.queue.path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("not a line")
        for asks in (lambda: line.hand("shop"), lambda: line.stands("shop", "Q1")):
            with pytest.raises((InvariantError, OSError)):
                asks()


def test_the_task_has_the_first_prompt_with_its_own_name_in_it(shop):
    entry = Real(shop).hand("shop")
    (found,) = shop.queue.list().entries
    assert found.brief == SORT_NOTES_PROMPT.format(entry=entry)
    assert (found.ref, found.added_by, found.parts) == (
        "Sort your notes", "oracle", ["thing:notes"])


def test_a_project_nobody_knows_has_no_line():
    with pytest.raises(InvariantError):
        note_wiring.LineSorter(lambda project: (_ for _ in ()).throw(UsageError("no")),
                               lambda root: None).hand("elsewhere")


# -- what must not be kept ----------------------------------------------------------------------


class TestPrivateText:
    def test_the_words_come_back_as_they_were_typed(self, shop):
        text = f"The first line is fine.\nWrite to {PRIVATE} about it."
        assert note_wiring.private(shop.root, text) == (PRIVATE,)

    def test_plain_words_are_kept(self, shop):
        assert note_wiring.private(shop.root, "The date 😀 is wrong; see `one`.") == ()

    def test_the_mark_that_lets_a_line_pass_is_no_way_round_it(self, shop):
        mark = "invariant: allow-privacy"
        assert note_wiring.private(shop.root, f"{PRIVATE} # {mark}") == (mark, PRIVATE)


# -- what becomes of a note ---------------------------------------------------------------------


class TestAProjectsCourse:
    def test_as_every_project_begins(self, shop):
        assert note_wiring.course(shop.root) == {
            "backlog": True, "on_the_line": True, "starts": True, "items_start": True}

    @pytest.mark.parametrize("setting, value, says", [
        ("items__backend", "none", "backlog"), ("oracle__chain__mirror", False, "on_the_line"),
        ("oracle__chain__queue", "propose", "starts"), ("oracle__chain__queue", "off", "starts"),
        ("oracle__chain__backlog", "propose", "items_start")])
    def test_each_setting_changes_one_thing(self, shop, setting, value, says):
        # A backlog kept in the documents, as init writes it, cannot be switched off alone.
        shop.set(docs__needs__state="migrating")
        before = note_wiring.course(shop.root)
        shop.set(**{setting: value})
        after = note_wiring.course(shop.root)
        assert {name for name in after if after[name] != before[name]} == {says}

    def test_of_a_project_that_cannot_be_read(self, tmp_path):
        assert note_wiring.course(tmp_path / "gone") is None


# -- what the two commands are handed -----------------------------------------------------------


@pytest.fixture
def book(tmp_path):
    """The user's notes, in a home of the test's own."""
    return Notebook(tmp_path / "home")


def keep(book: Notebook, once: str, project: str = "shop"):
    return book.keep(once, project=project, page="index", need=None, place=None, heading="Shop",
                     quote="", words=f"Words of {once}.", device="phone")


class TestTheCommandsPorts:
    @pytest.fixture(autouse=True)
    def _book(self, book):
        self.book = book

    def ports(self, shop):
        return note_wiring.command_ports(
            self.book, SimpleNamespace(key="shop", name="Shop", root=str(shop.root)),
            queue_of=lambda root: shop.queue)

    def test_which_item_has_a_notes_mark(self, shop):
        assert main(["item", "new", "idea", "--title", "From a note", "--body",
                     "The date is wrong.\n\nOracle note abcdef012345"]) == 0
        ports = self.ports(shop)
        assert ports["marked"]("abcdef012345") == "IDEA_001"
        assert ports["marked"]("abcdef01234") is None and ports["marked"]("ffffffffffff") is None
        assert ports["has_item"]("IDEA_001") and not ports["has_item"]("IDEA_9")

    def test_only_its_own_projects_notes(self, shop):
        mine, other = keep(self.book, "a"), keep(self.book, "b", "x")
        ports = self.ports(shop)
        assert ports["unsorted"]() == [mine]
        assert ports["note"](mine.id) == mine and ports["note"](other.id) is None

    def test_the_backlog_is_read_once_however_many_notes_there_are(self, shop, monkeypatch):
        from invariant.domains.workitem import WorkItemDomain

        real, reads = WorkItemDomain.list, []
        monkeypatch.setattr(WorkItemDomain, "list",
                            lambda self, *a, **more: reads.append(1) or real(self, *a, **more))
        ports = self.ports(shop)
        for number in range(20):
            assert ports["marked"](f"{number:012x}") is None
        assert not ports["has_item"]("IDEA_9") and len(reads) == 1

    def test_a_reason_is_one_plain_line(self, shop):
        ports = self.ports(shop)
        assert ports["vetted"]("  It says so already. ") == "It says so already."
        with pytest.raises(GateFailure):
            ports["vetted"](f"Ask {PRIVATE}")
        with pytest.raises(UsageError):
            ports["vetted"]("two\nlines")

    def test_an_item_is_on_the_line_at_its_place(self, shop):
        for title, priority in (("Later", "low"), ("Sooner", "high")):
            assert main(["item", "new", "idea", "--title", title, "--field",
                         f"priority={priority}"]) == 0
        ports = self.ports(shop)
        assert ports["placed"]("IDEA_001") == {"entry": "Q2", "before": 1, "why": None}
        assert ports["placed"]("IDEA_002") == {"entry": "Q1", "before": 0, "why": None}

    def test_or_why_it_is_not(self, shop):
        assert main(["item", "new", "idea", "--title", "Later"]) == 0
        ports = self.ports(shop)
        ports["placed"]("IDEA_001")
        shop.queue.remove("Q1")
        said = ports["placed"]("IDEA_001")
        assert said["entry"] is None and "taken off" in said["why"]
        shop.set(oracle__chain__mirror=False)
        assert "not put on" in self.ports(shop)["placed"]("IDEA_001")["why"]

    def test_a_line_that_cannot_be_written_is_said_and_raises_nothing(self, shop):
        class Broken:
            def mirror(self):
                raise UsageError("a landing holds it")

        ports = note_wiring.command_ports(
            self.book, SimpleNamespace(key="shop", name="Shop", root=str(shop.root)),
            queue_of=lambda root: Broken())
        said = ports["placed"]("IDEA_001")
        assert said["entry"] is None and "a landing holds it" in said["why"]


# -- the way from the command line to the notes -------------------------------------------------


def test_from_a_note_to_its_item_and_its_place(shop, capsys):
    """The two commands as the agent runs them, over the file, the backlog and the line."""
    index = cli._project_index()
    assert main(["oracle", "projects", "add", str(shop.root)]) == 0
    (entry,) = index.list()
    book = Notebook(index.home)
    first, second, third = (keep(book, once, entry.key) for once in ("a", "b", "c"))
    capsys.readouterr()

    def run(*argv: str, code: int = 0):
        assert main(["oracle", "notes", *argv, "--json"]) == code
        out = capsys.readouterr()
        return json.loads(out.out) if code == 0 else out.err

    assert main(["item", "new", "idea", "--title", "From a note", "--field", "priority=high",
                 "--body", f"The date is wrong.\n\nOracle note {first.id}"]) == 0
    capsys.readouterr()
    listed = run("list")
    assert listed["project"] == {"key": entry.key, "name": "shop", "root": str(shop.root)}
    assert [(one["id"], one["found"]) for one in listed["notes"]] == [
        (first.id, "IDEA_001"), (second.id, None), (third.id, None)]
    said = run("sorted", first.id, "--item", "IDEA_001")
    assert said["placed"] == {"entry": "Q1", "before": 0, "why": None}
    assert run("sorted", second.id, "--covered-by", "IDEA_001")["covered"] is True
    assert "has its answer already" in run("sorted", second.id, "--item", "IDEA_001", code=2)
    run("sorted", third.id, "--nothing", "It says so already.")
    assert run("sorted", first.id, "--item", "IDEA_001") == said
    assert run("list")["notes"] == [] and len(shop.queue.list().entries) == 1
    assert [(one.item, one.covered, one.nothing) for one in book.notes()] == [
        ("IDEA_001", False, None), ("IDEA_001", True, None), (None, False, "It says so already.")]


def test_the_command_reaches_the_notes_by_the_features_own_line(shop, monkeypatch, capsys):
    """Without that line this Oracle has no notes, and says so."""
    monkeypatch.setattr(cli, "_ORACLE_FEATURES", {
        name: line for name, line in cli._ORACLE_FEATURES.items() if name != "oracle-documents"})
    assert main(["oracle", "notes", "list"]) == 2
    assert "This Oracle keeps no notes." in capsys.readouterr().err


@pytest.mark.parametrize("argv", [
    ("notes", "sorted"), ("notes", "sorted", "a"), ("notes",),
    ("notes", "sorted", "a", "--item", "IDEA_1", "--covered-by", "IDEA_2"),
    ("notes", "sorted", "a", "--item", "IDEA_1", "--nothing", "why")])
def test_what_is_no_answer_is_refused_before_anything_is_read(argv, capsys):
    with pytest.raises(SystemExit) as left:
        main(["oracle", *argv])
    assert left.value.code == 2
