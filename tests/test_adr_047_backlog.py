"""ADR-047 D7 (ruling 6): the backlog in pages of several items.

``items.path`` may name a folder: each page is read and patched as the one page
of ``sphinx_needs`` is, ideas and bugs apart, in the order of their ids. A page
is named after its first item, so its name never changes; one that would pass
``docs.pages.max_lines`` is cut by the command that wrote it, and an item too
long for any page stands alone. ``item migrate`` moves the one page into the
folder with every line of it, and the page left behind is a signpost. The last
test moves a copy of this repository's own backlog.
"""

from __future__ import annotations

import json
import os
import random
import re
import subprocess
from collections import Counter
from pathlib import Path

import pytest
import yaml
from test_adr_018_decisions import LINKED, at_hook, edit_call, green_with, one
from test_adr_018_docs_build import (
    build,
    commit,
    ctx,
    manifest_body,
    worktree,
    write,
    write_manifest,
)
from test_adr_018_migrate_docs import FakePandoc, doc, para, raw_inline
from test_adr_018_migrate_items import Echo, items, markdown_project, project
from test_sweep_domain import (
    Suite,
    commit_change,
    proj,  # noqa: F401 - a fixture
)
from test_sweep_domain import domain as sweep_domain
from test_sweep_domain import git as git_in
from test_sweep_domain import manifest as sweep_manifest

from invariant.cli import main as cli_main
from invariant.cli.main import main
from invariant.core import items as core_items
from invariant.core import pages as core_pages
from invariant.core.errors import UsageError
from invariant.core.items import (
    INDEX_PAGE,
    Item,
    SphinxNeedsBackend,
    SphinxNeedsPages,
    backend_for,
    differences,
    index_page,
    names_folder,
    store_at,
)
from invariant.core.manifest import MANIFEST_RELPATH, Manifest
from invariant.core.rules import RuleContext, evaluate, is_exempt_path
from invariant.domains import leftpage
from invariant.domains.workitem import WorkItemDomain
from invariant.oracle.scan import ScanCache

REPO = Path(__file__).resolve().parents[1]
ITEM_TYPES = ("idea", "bug")


def make(kind: str, number: int | str, body: int = 3, **more) -> Item:
    """An item whose entry is ``4 + body`` lines: directive, id, status, blank."""
    name = f"{number:03d}" if isinstance(number, int) else number
    return Item(
        id=f"{kind.upper()}_{name}", type=kind, title=f"{kind} {number}",
        status="filed" if kind == "bug" else "proposed",
        body="\n".join(f"Line {n}." for n in range(1, body + 1)), **more,
    )


def folder(tmp_path: Path, limit: int | None = 20, **more) -> SphinxNeedsPages:
    return SphinxNeedsPages(tmp_path / "backlog", limit=limit, **more)


def texts(store) -> dict[str, str]:
    """Each item page's text by its name, the index left out."""
    return {
        p.name: p.read_bytes().decode("utf-8")
        for p in sorted(Path(store.path).glob("*.rst")) if p.name != INDEX_PAGE
    }


def layout(store) -> dict[str, list[str]]:
    """Which ids are on which page, in the order they stand there."""
    return {
        name: re.findall(r"^\s+:id: (\S+)", text, re.MULTILINE)
        for name, text in texts(store).items()
    }


def fits(store) -> None:
    """No page is over the limit unless it holds one item."""
    for name, text in texts(store).items():
        ids = layout(store)[name]
        assert core_pages.length(text) <= store.limit or len(ids) == 1, name


def grow(store, item_id: str, lines: int) -> None:
    item = store.get(item_id)
    item.body = "\n".join(f"More {n}." for n in range(1, lines + 1))
    store.save(item)


# -- which store a path names -------------------------------------------------


class TestWhichStore:
    def test_a_page_keeps_its_class(self, tmp_path):
        store = SphinxNeedsBackend.at(tmp_path / "backlog.rst")
        assert type(store) is SphinxNeedsBackend

    def test_a_path_that_is_no_page_is_a_folder(self, tmp_path):
        assert type(SphinxNeedsBackend.at(tmp_path / "backlog")) is SphinxNeedsPages

    def test_what_is_there_decides_first(self, tmp_path):
        (tmp_path / "old.rst").mkdir()
        (tmp_path / "backlog").write_text("Backlog\n", encoding="utf-8")
        assert names_folder(tmp_path / "old.rst")
        assert not names_folder(tmp_path / "backlog")

    def test_the_manifest_hands_in_the_limit(self, tmp_path):
        m = project(tmp_path, {"backend": "sphinx_needs", "path": "docs/backlog"})
        assert backend_for(m).limit == core_pages.DEFAULT_LIMIT
        m.data["docs"]["pages"] = {"max_lines": None}
        assert backend_for(m).limit is None

    @pytest.mark.parametrize("backend", ["markdown", "json"])
    def test_another_format_has_one_shape(self, tmp_path, backend):
        m = project(tmp_path, {"backend": backend, "path": "docs/backlog"})
        assert not isinstance(backend_for(m), SphinxNeedsPages)

    @pytest.mark.parametrize(
        "path, closed", [("docs/backlog", "docs/closed.rst"), ("docs/backlog.rst", "docs/closed")]
    )
    def test_the_closed_store_has_its_own_shape(self, tmp_path, path, closed):
        m = project(tmp_path, {"backend": "sphinx_needs", "path": path, "closed_path": closed})
        store_at(m, "sphinx_needs", m.root / closed).add(make("bug", 41))
        store = backend_for(m)
        store.add(make("bug", 7))
        assert store.next_id("bug") == "BUG_042"
        assert set(store.taken_ids()) == {"BUG_007", "BUG_041"}


# -- filing -------------------------------------------------------------------


class TestFiling:
    def test_the_first_item_begins_a_page_and_the_folder_its_index(self, tmp_path):
        store = folder(tmp_path)
        store.add(make("idea", 13, body=1))
        assert texts(store) == {
            "IDEA_013.rst": (
                "Ideas from IDEA_013\n===================\n\n"
                ".. idea:: idea 13\n   :id: IDEA_013\n   :status: proposed\n\n   Line 1.\n"
            )
        }
        assert (store.path / INDEX_PAGE).read_text() == (
            "Backlog\n=======\n\n.. toctree::\n   :maxdepth: 1\n   :glob:\n\n   *\n"
        )

    def test_ideas_and_bugs_are_apart_and_each_in_order_of_number(self, tmp_path):
        store = folder(tmp_path, limit=500)
        for item in (make("idea", 2), make("bug", 2), make("idea", 1), make("bug", 11)):
            store.add(item)
        store.add(make("bug", 9))
        assert layout(store) == {
            "BUG_002.rst": ["BUG_002", "BUG_009", "BUG_011"],
            "IDEA_001.rst": ["IDEA_001"],
            "IDEA_002.rst": ["IDEA_002"],
        }
        assert [i.id for i in store.load_all()] == [
            "BUG_002", "BUG_009", "BUG_011", "IDEA_001", "IDEA_002",
        ]

    def test_filing_until_the_pages_fill(self, tmp_path):
        store = folder(tmp_path, limit=20)
        for _ in range(9):
            store.add(make("bug", int(store.next_id("bug").removeprefix("BUG_"))))
        # A title and a blank line are 3, an entry 7 and a blank line between: 2 fit.
        assert layout(store) == {
            "BUG_001.rst": ["BUG_001", "BUG_002"],
            "BUG_003.rst": ["BUG_003", "BUG_004"],
            "BUG_005.rst": ["BUG_005", "BUG_006"],
            "BUG_007.rst": ["BUG_007", "BUG_008"],
            "BUG_009.rst": ["BUG_009"],
        }
        fits(store)

    def test_a_page_is_filled_to_the_last_line(self, tmp_path):
        store = folder(tmp_path, limit=18)
        store.add(make("bug", 1))
        store.add(make("bug", 2))
        assert core_pages.length(texts(store)["BUG_001.rst"]) == 18
        tight = folder(tmp_path / "tight", limit=17)
        tight.add(make("bug", 1))
        tight.add(make("bug", 2))
        assert list(layout(tight)) == ["BUG_001.rst", "BUG_002.rst"]

    @pytest.mark.parametrize("ending", ["", "\n", "\n\n\n"])
    def test_an_item_that_begins_a_page_leaves_the_full_one_alone(self, tmp_path, ending):
        store = folder(tmp_path, limit=18)
        store.add(make("bug", 1))
        store.add(make("bug", 2))
        full = store.path / "BUG_001.rst"
        full.write_text(full.read_text().rstrip("\n") + ending, encoding="utf-8")
        os.utime(full, ns=(1, 1))
        before = full.read_bytes()
        store.add(make("bug", 3))
        assert full.read_bytes() == before and full.stat().st_mtime_ns == 1
        assert layout(store)["BUG_003.rst"] == ["BUG_003"]

    @pytest.mark.parametrize("option", ["section", "after"])
    def test_a_placement_is_refused_saying_why(self, tmp_path, option):
        store = folder(tmp_path)
        store.add(make("bug", 1))
        with pytest.raises(UsageError, match="order of their ids.*Nothing was filed"):
            store.add(make("bug", 2), **{option: "BUG_001"})
        assert layout(store) == {"BUG_001.rst": ["BUG_001"]}

    def test_an_id_that_is_there_is_refused_naming_its_page(self, tmp_path):
        store = folder(tmp_path)
        store.add(make("bug", 1))
        with pytest.raises(UsageError, match="BUG_001 already exists in backlog/BUG_001.rst"):
            store.add(make("bug", 1))

    def test_the_index_is_never_written_again(self, tmp_path):
        store = folder(tmp_path)
        store.path.mkdir()
        (store.path / INDEX_PAGE).write_text("Mine\n====\n", encoding="utf-8")
        store.add(make("bug", 1))
        grow(store, "BUG_001", 30)
        assert (store.path / INDEX_PAGE).read_text() == "Mine\n====\n"

    def test_a_folder_with_pages_and_no_index_is_left_without_one(self, tmp_path):
        store = folder(tmp_path)
        store.add(make("bug", 1))
        (store.path / INDEX_PAGE).unlink()
        store.add(make("idea", 1))
        assert not (store.path / INDEX_PAGE).exists()

    def test_a_page_with_no_item_is_no_item_page(self, tmp_path):
        store = folder(tmp_path)
        write(store.path, "finished.rst", "Finished items\n==============\n\nA list.\n")
        write(store.path, INDEX_PAGE, "Backlog\n=======\n")
        store.add(make("bug", 1))
        assert store.load_all() == [make("bug", 1)]
        with pytest.raises(UsageError, match="finished.rst is there already"):
            store.add(Item(id="finished", type="idea", title="x", status="proposed"))

    def test_a_page_left_with_its_title_alone_is_begun_again(self, tmp_path):
        store = folder(tmp_path, limit=18)
        for n in (1, 2, 3):
            store.add(make("bug", n))
        page = store.path / "BUG_003.rst"
        page.write_text("Bugs from BUG_003\n=================\n", encoding="utf-8")
        assert store.next_id("bug") == "BUG_003"
        store.add(make("bug", 3))
        assert layout(store)["BUG_003.rst"] == ["BUG_003"]
        page.write_text("Bugs from BUG_003\n=================\n\n.. mine\n", encoding="utf-8")
        with pytest.raises(UsageError, match="BUG_003.rst is there already"):
            store.add(make("bug", 3))
        assert page.read_text().endswith(".. mine\n")


class TestWhereAnIdBelongs:
    def test_one_before_every_page_begins_its_own_and_none_is_renamed(self, tmp_path):
        store = folder(tmp_path, limit=500)
        store.add(make("bug", 40))
        store.add(make("bug", 12))
        store.add(make("bug", 30))
        assert layout(store) == {
            "BUG_012.rst": ["BUG_012", "BUG_030"], "BUG_040.rst": ["BUG_040"],
        }

    def test_one_in_the_middle_goes_to_its_place_and_cuts_there(self, tmp_path):
        store = folder(tmp_path, limit=26)
        for n in (10, 20, 30, 40, 50, 60):
            store.add(make("bug", n))
        assert layout(store) == {
            "BUG_010.rst": ["BUG_010", "BUG_020", "BUG_030"],
            "BUG_040.rst": ["BUG_040", "BUG_050", "BUG_060"],
        }
        store.add(make("bug", 25))
        assert layout(store) == {
            "BUG_010.rst": ["BUG_010", "BUG_020", "BUG_025"],
            "BUG_030.rst": ["BUG_030"],
            "BUG_040.rst": ["BUG_040", "BUG_050", "BUG_060"],
        }

    def test_ids_made_of_words_stand_by_letter(self, tmp_path):
        store = folder(tmp_path, limit=500, id_strategy="slug")
        for title in ("Drain stalls", "Zebra", "Alpha", "Fails twice", "Drain stalls"):
            item = make("bug", 1)
            item.id, item.title = store.next_id("bug", title), title
            store.add(item)
        assert layout(store) == {
            "BUG_ALPHA.rst": ["BUG_ALPHA"],
            "BUG_DRAIN_STALLS.rst": [
                "BUG_DRAIN_STALLS", "BUG_DRAIN_STALLS_2", "BUG_FAILS_TWICE", "BUG_ZEBRA",
            ],
        }

    def test_a_number_counts_by_its_value_and_stands_before_a_word(self, tmp_path):
        store = folder(tmp_path, limit=500)
        for name in ("001", "MINE", "1000", "999", "12"):
            store.add(make("bug", name))
        assert [i.id for i in store.load_all()] == [
            "BUG_001", "BUG_12", "BUG_999", "BUG_1000", "BUG_MINE",
        ]
        assert list(layout(store)) == ["BUG_001.rst"]

    @pytest.mark.parametrize("bad", ["index", "INDEX", "../x", "a b", ""])
    def test_an_id_that_cannot_name_a_page_is_refused(self, tmp_path, bad):
        store = folder(tmp_path)
        with pytest.raises(UsageError, match="cannot name a page|needs an id"):
            store.add(Item(id=bad, type="bug", title="x", status="filed"))
        assert not store.path.exists()

    def test_two_ids_that_differ_in_case_alone_cannot_both_begin_a_page(self, tmp_path):
        store = folder(tmp_path)
        store.add(make("bug", "B"))
        with pytest.raises(UsageError, match="BUG_B.rst is there already"):
            store.add(Item(id="bug_b", type="idea", title="x", status="proposed"))

    def test_an_id_that_ends_like_a_link_is_escaped_in_the_title(self, tmp_path):
        store = folder(tmp_path)
        store.add(make("bug", "X_"))
        assert texts(store)["BUG_X_.rst"].startswith("Bugs from BUG_X\\_\n" + "=" * 17 + "\n")


# -- growing ------------------------------------------------------------------


@pytest.fixture
def full(tmp_path) -> SphinxNeedsPages:
    """Two full pages of three bugs each."""
    store = folder(tmp_path, limit=26)
    for n in range(1, 7):
        store.add(make("bug", n))
    assert layout(store) == {
        "BUG_001.rst": ["BUG_001", "BUG_002", "BUG_003"],
        "BUG_004.rst": ["BUG_004", "BUG_005", "BUG_006"],
    }
    return store


class TestGrowing:
    def test_a_status_change_that_makes_a_page_too_long_cuts_it(self, full):
        before = {i.id: i for i in full.load_all()}
        other = texts(full)["BUG_004.rst"]
        item = full.get("BUG_001")
        item.status = "reproduced"
        item.history = [{"from": "filed", "to": "reproduced"}]
        full.save(item)
        assert layout(full) == {
            "BUG_001.rst": ["BUG_001", "BUG_002"],
            "BUG_003.rst": ["BUG_003"],
            "BUG_004.rst": ["BUG_004", "BUG_005", "BUG_006"],
        }
        fits(full)
        assert texts(full)["BUG_004.rst"] == other
        after = {i.id: i for i in full.load_all()}
        assert after.pop("BUG_001") == item
        before.pop("BUG_001")
        assert after == before

    def test_an_item_too_long_for_any_page_stands_alone(self, full):
        grow(full, "BUG_002", 40)
        assert layout(full) == {
            "BUG_001.rst": ["BUG_001"],
            "BUG_002.rst": ["BUG_002"],
            "BUG_003.rst": ["BUG_003"],
            "BUG_004.rst": ["BUG_004", "BUG_005", "BUG_006"],
        }
        fits(full)
        assert core_pages.holds_one(texts(full)["BUG_002.rst"], ITEM_TYPES)
        grow(full, "BUG_002", 60)
        assert layout(full)["BUG_002.rst"] == ["BUG_002"]

    def test_the_first_item_too_long_keeps_its_page_and_the_rest_leave_it(self, full):
        grow(full, "BUG_001", 40)
        assert layout(full)["BUG_001.rst"] == ["BUG_001"]
        assert layout(full)["BUG_002.rst"] == ["BUG_002", "BUG_003"]

    def test_a_page_that_shrinks_again_keeps_its_name_and_gets_no_neighbour(self, full):
        grow(full, "BUG_002", 40)
        grow(full, "BUG_002", 1)
        assert layout(full)["BUG_002.rst"] == ["BUG_002"]

    def test_one_in_the_middle_changes_one_page_and_only_its_own_lines(self, full):
        before = texts(full)
        item = full.get("BUG_002")
        item.status = "fixed"
        full.save(item)
        after = texts(full)
        assert [name for name in after if after[name] != before[name]] == ["BUG_001.rst"]
        was, now = (Counter(t["BUG_001.rst"].splitlines()) for t in (before, after))
        assert was - now == Counter(["   :status: filed"])
        assert now - was == Counter(["   :status: fixed"])

    def test_a_save_that_changes_nothing_writes_nothing(self, full):
        for path in full.path.iterdir():
            os.utime(path, ns=(1, 1))
        full.save(full.get("BUG_002"))
        assert {p.stat().st_mtime_ns for p in full.path.iterdir()} == {1}

    def test_the_names_of_pages_never_change(self, full):
        names = set(texts(full))
        for item_id, lines in (("BUG_005", 30), ("BUG_003", 9), ("BUG_006", 28), ("BUG_001", 12)):
            grow(full, item_id, lines)
            assert names <= set(texts(full))
            names = set(texts(full))
            for name, ids in layout(full).items():
                assert name == f"{ids[0]}.rst"
                assert f"Bugs from {ids[0]}\n" in texts(full)[name]
            fits(full)

    def test_what_a_person_wrote_between_two_items_goes_with_the_second(self, full):
        page = full.path / "BUG_001.rst"
        page.write_text(
            page.read_text().replace(
                ".. bug:: bug 3\n", ".. a note\n\nOld ones\n--------\n\n.. bug:: bug 3\n"
            ) + "\nA last word.\n",
            encoding="utf-8",
        )
        grow(full, "BUG_001", 4)
        moved = texts(full)["BUG_003.rst"]
        assert moved.startswith(
            "Bugs from BUG_003\n=================\n\n"
            ".. a note\n\nOld ones\n--------\n\n.. bug:: bug 3\n"
        )
        assert moved.endswith("\n\nA last word.\n")
        assert "Old ones" not in texts(full)["BUG_001.rst"]

    def test_an_entry_without_an_id_stays_with_the_one_before_it(self, full):
        page = full.path / "BUG_001.rst"
        page.write_text(
            page.read_text().replace(".. bug:: bug 3\n   :id: BUG_003\n", ".. bug:: bug 3\n"),
            encoding="utf-8",
        )
        grow(full, "BUG_001", 9)
        assert texts(full)["BUG_002.rst"].count(".. bug::") == 2
        assert layout(full)["BUG_001.rst"] == ["BUG_001"]

    def test_line_endings_are_the_pages_own(self, full):
        page = full.path / "BUG_001.rst"
        page.write_bytes(page.read_bytes().replace(b"\n", b"\r\n"))
        grow(full, "BUG_001", 9)
        for name in ("BUG_001.rst", "BUG_003.rst"):
            written = (full.path / name).read_bytes()
            assert written.count(b"\n") == written.count(b"\r\n") > 5, name
        assert b"\r" not in (full.path / "BUG_004.rst").read_bytes()
        full.add(make("idea", 1))
        assert b"\r\n" in (full.path / "IDEA_001.rst").read_bytes()

    def test_a_page_that_is_too_long_already_is_cut_by_the_next_save_on_it(self, tmp_path):
        store = folder(tmp_path, limit=None)
        for n in range(1, 8):
            store.add(make("bug", n))
        assert list(layout(store)) == ["BUG_001.rst"]
        store.limit = 26
        item = store.get("BUG_006")
        item.fields["severity"] = "low"
        store.save(item)
        assert layout(store) == {
            "BUG_001.rst": ["BUG_001", "BUG_002", "BUG_003"],
            "BUG_004.rst": ["BUG_004", "BUG_005"],
            "BUG_006.rst": ["BUG_006", "BUG_007"],
        }

    def test_blank_lines_at_the_end_do_not_keep_a_page_too_long(self, full):
        page = full.path / "BUG_001.rst"
        page.write_text(page.read_text() + "\n" * 9, encoding="utf-8")
        item = full.get("BUG_001")
        item.status = "fixed"
        full.save(item)
        assert layout(full)["BUG_001.rst"] == ["BUG_001", "BUG_002", "BUG_003"]
        fits(full)

    def test_no_limit_is_one_page_for_each_type(self, tmp_path):
        store = folder(tmp_path, limit=None)
        for n in range(1, 30):
            store.add(make("bug", n, body=60))
            store.add(make("idea", n))
        assert list(layout(store)) == ["BUG_001.rst", "IDEA_001.rst"]


@pytest.mark.parametrize("seed", range(6))
def test_any_run_of_writes_keeps_every_item_and_every_page(tmp_path, seed):
    """Filing, growing, shrinking and moving on, at random: the store reads as
    a plain mapping does, no page is too long, none is renamed."""
    chance = random.Random(seed)
    store = folder(tmp_path, limit=chance.choice([14, 30, 55]))
    known: dict[str, Item] = {}
    names: set[str] = set()
    for step in range(60):
        if not known or chance.random() < 0.45:
            kind = chance.choice(ITEM_TYPES)
            number = chance.randrange(1, 400)
            item = make(kind, number, body=chance.randrange(0, 14))
            if item.id in known:
                continue
            store.add(item)
        else:
            item = store.get(chance.choice(sorted(known)))
            match chance.randrange(4):
                case 0:
                    lines = range(chance.randrange(0, 40))
                    item.body = "\n".join(f"Step {step}.{n}" for n in lines)
                case 1:
                    item.history.append({"from": item.status, "to": f"s{step}", "reason": "a; b"})
                    item.status = f"s{step}"
                case 2:
                    item.residue = [f"owed; {step}"] * chance.randrange(0, 2)
                case _:
                    item.fields["area"] = f"area {step}"
            store.save(item)
        known[item.id] = item
        read = store.load_all()
        assert {i.id: i for i in read} == known and len(read) == len(known)
        for kind in ITEM_TYPES:
            numbers = [int(i.id.split("_")[1]) for i in read if i.type == kind]
            assert numbers == sorted(numbers)
        fits(store)
        assert names <= set(texts(store))
        names = set(texts(store))
        for name, ids in layout(store).items():
            assert name == f"{ids[0]}.rst" and len({i.split("_")[0] for i in ids}) == 1


# -- stopped half way, and read meanwhile --------------------------------------


class TestStoppedHalfWay:
    def test_the_new_page_is_there_before_the_old_one_is_shortened(self, full, monkeypatch):
        before = texts(full)
        replace = os.replace

        def stop(source, target):
            if Path(target).name == "BUG_001.rst":
                raise OSError("the power went")
            replace(source, target)

        monkeypatch.setattr(core_items.os, "replace", stop)
        with pytest.raises(OSError, match="the power went"):
            grow(full, "BUG_001", 14)
        monkeypatch.undo()
        assert texts(full)["BUG_001.rst"] == before["BUG_001.rst"]
        assert not [p for p in full.path.iterdir() if p.suffix != ".rst"], "a half-written file"
        with pytest.raises(UsageError) as said:
            full.load_all()
        for part in ("BUG_002, BUG_003 are on two pages", "backlog/BUG_001.rst",
                     "Delete backlog/BUG_002.rst"):
            assert part in str(said.value)
        (full.path / "BUG_002.rst").unlink()
        assert texts(full) == before

    @pytest.mark.parametrize("act", [
        lambda s: s.load_all(),
        lambda s: s.get("BUG_005"),
        lambda s: s.taken_ids(),
        lambda s: s.next_id("bug"),
        lambda s: s.save(make("bug", 5)),
        lambda s: s.add(make("idea", 9)),
    ])
    def test_every_command_says_it_and_writes_nothing(self, full, act):
        page = full.path / "BUG_004.rst"
        page.write_text(page.read_text() + "\n.. bug:: Other\n   :id: BUG_002\n", encoding="utf-8")
        before = texts(full)
        with pytest.raises(UsageError) as said:
            act(full)
        both = "backlog/BUG_001.rst and backlog/BUG_004.rst"
        assert f"BUG_002 is on two pages, {both}" in str(said.value)
        assert "Delete" not in str(said.value), "neither page is spare"
        assert texts(full) == before

    def test_an_id_twice_on_one_page_is_said(self, full):
        page = full.path / "BUG_004.rst"
        page.write_text(page.read_text() + "\n.. bug:: Other\n   :id: BUG_005\n", encoding="utf-8")
        with pytest.raises(UsageError, match="BUG_005 is twice on backlog/BUG_004.rst"):
            full.load_all()

    def test_items_on_the_index_are_never_read_as_an_empty_backlog(self, tmp_path):
        """What a page that was moved there by hand would be: ids minted again."""
        store = folder(tmp_path)
        write(store.path, INDEX_PAGE, OLD_PAGE)
        acts = (store.load_all, lambda: store.next_id("bug"), lambda: store.add(make("bug", 1)))
        for act in acts:
            with pytest.raises(UsageError, match="index.rst holds 3 item.*BUG_002.*item migrate"):
                act()
        assert (store.path / INDEX_PAGE).read_text() == OLD_PAGE and texts(store) == {}

    def test_a_cut_seen_in_passing_is_no_error(self, full, monkeypatch):
        """A reader takes no lock: what is on two pages while another command
        cuts one of them is on one page when it looks again."""
        spare = full.path / "BUG_002.rst"
        lines = texts(full)["BUG_001.rst"].split(".. bug:: bug 2\n")[1]
        spare.write_text(f"Bugs\n====\n\n.. bug:: bug 2\n{lines}", encoding="utf-8")
        look = SphinxNeedsPages._look

        def cut_ends(store):
            found = look(store)
            spare.unlink(missing_ok=True)
            return found

        monkeypatch.setattr(SphinxNeedsPages, "_look", cut_ends)
        assert len(full.load_all()) == 6

    def test_nor_is_an_item_missed_whose_page_was_begun_meanwhile(self, full, monkeypatch):
        look = SphinxNeedsPages._look
        seen: list[int] = []

        def before_the_cut(store):
            seen.append(1)
            return [p for p in look(store) if len(seen) > 1 or p.path.name != "BUG_004.rst"]

        monkeypatch.setattr(SphinxNeedsPages, "_look", before_the_cut)
        assert len(full.load_all()) == 6 and len(seen) == 2

    def test_a_page_another_command_wrote_meanwhile_is_not_written_over(self, full, monkeypatch):
        cut = SphinxNeedsPages._cut

        def meanwhile(store, page, others):
            write(store.path, "BUG_003.rst", "Theirs\n")
            return cut(store, page, others)

        monkeypatch.setattr(SphinxNeedsPages, "_cut", meanwhile)
        before = texts(full)
        with pytest.raises(UsageError, match="BUG_003.rst was written by another command"):
            grow(full, "BUG_001", 5)
        assert texts(full) == {**before, "BUG_003.rst": "Theirs\n"}

    @pytest.mark.parametrize("change", [
        lambda pieces: pieces[:-1],
        lambda pieces: [*pieces[:-1], pieces[-1]._replace(start=pieces[-1].start + 1)],
    ])
    def test_a_cut_that_would_lose_a_line_is_refused(self, full, monkeypatch, change):
        """It cannot happen today; the guard is for the day the cut and the
        read disagree, as the one page's is."""
        pieces = core_items._pieces
        monkeypatch.setattr(core_items, "_pieces", lambda *a: change(pieces(*a)))
        before = texts(full)
        with pytest.raises(UsageError, match="refusing to cut"):
            grow(full, "BUG_001", 9)
        assert texts(full) == before


class TestTheClosedStore:
    def test_in_pages_its_ids_are_never_minted_again(self, tmp_path):
        closed = SphinxNeedsPages(tmp_path / "closed", limit=20)
        for n in (3, 4, 90):
            closed.add(make("bug", n))
        store = folder(tmp_path, closed_path=tmp_path / "closed")
        store.add(make("bug", 1))
        assert store.next_id("bug") == "BUG_091"
        assert store.taken_ids() == {
            "BUG_003": closed.path / "BUG_003.rst", "BUG_004": closed.path / "BUG_003.rst",
            "BUG_090": closed.path / "BUG_090.rst", "BUG_001": store.path / "BUG_001.rst",
        }

    def test_one_inside_the_folder_is_not_read_as_open(self, tmp_path):
        closed = tmp_path / "backlog" / "closed.rst"
        SphinxNeedsBackend(closed).add(make("bug", 8))
        store = folder(tmp_path, closed_path=closed)
        assert store.load_all() == []
        assert store.next_id("bug") == "BUG_009"

    def test_an_absent_one_is_an_error(self, tmp_path):
        store = folder(tmp_path, closed_path=tmp_path / "gone")
        with pytest.raises(UsageError, match="items.closed_path names .*gone"):
            store.next_id("bug")


# -- item migrate ---------------------------------------------------------------


OLD_PAGE = """\
.. _the-backlog:

Backlog
=======

What this page is.

Batch one
---------

.. bug:: Second
   :id: BUG_002
   :status: filed
   :area: core/items,
          :doc:`x` and more
   stray words at the option column

   Body of two.

   .. invariant-history:
      - {from: a, to: b}

A word between.

.. idea:: An idea
   :id: IDEA_001
   :status: proposed
   :residue: one;two

Batch two
---------

.. bug:: First
   :id: BUG_001
   :status: fixed

.. needtable::
   :types: bug

Closing words.
"""


OLD_CLOSED = """\
Retired
=======

Gone ones.

.. bug:: Old
   :id: BUG_009
   :status: closed
"""


def one_page_project(tmp_path, text: str = OLD_PAGE, **block) -> Manifest:
    m = project(
        tmp_path, {"backend": "sphinx_needs", "path": "docs/backlog.rst", **block}, docs=True
    )
    write(m.root, "docs/backlog.rst", text)
    return m


def everything(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes()
        for p in sorted(root.rglob("*")) if p.is_file() and ".git" not in p.parts
    }


class TestAPageBecomesAFolder:
    def test_every_line_is_on_the_new_pages(self, tmp_path):
        m = one_page_project(tmp_path)
        before = backend_for(m).load_all()
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        store = store_at(m, "sphinx_needs", m.root / "docs/backlog")
        assert layout(store) == {
            "BUG_001.rst": ["BUG_001", "BUG_002"], "IDEA_001.rst": ["IDEA_001"],
        }
        after = {i.id: i for i in store.load_all()}
        assert all(differences(item, after[item.id]) == [] for item in before)
        assert done.open == ("BUG_002", "IDEA_001", "BUG_001") and done.converted == ()
        # An entry moves as it is written: the wrapped option, the line that is
        # no option, the residue and the history's own spelling.
        entry = OLD_PAGE[OLD_PAGE.index(".. bug:: Second") : OLD_PAGE.index("\nA word")]
        assert entry in texts(store)["BUG_001.rst"]
        assert (store.path / INDEX_PAGE).read_text() == (
            ".. _the-backlog:\n\nBacklog\n=======\n\nWhat this page is.\n\n"
            ".. toctree::\n   :maxdepth: 1\n   :glob:\n\n   *\n\n"
            "Batch one\n---------\n\nA word between.\n\nBatch two\n---------\n\n"
            ".. needtable::\n   :types: bug\n\nClosing words.\n"
        )

    def test_the_old_page_is_a_signpost_to_them(self, tmp_path):
        m = one_page_project(tmp_path)
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        page = m.root / "docs/backlog.rst"
        assert done.signposts == (page,)
        text = page.read_text()
        assert core_pages.is_signpost(text)
        assert "- _`Backlog`: :doc:`/backlog/index`\n" in text
        assert "- _`Batch one`: :doc:`/backlog/BUG_001`,\n  :doc:`/backlog/IDEA_001`\n" in text
        assert "- _`Batch two`: :doc:`/backlog/BUG_001`\n" in text
        assert "BUG_002" not in text, "an id is not twice in one build"

    def test_a_signpost_is_no_store(self, tmp_path):
        m = one_page_project(tmp_path)
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        page = (m.root / "docs/backlog.rst").read_bytes()
        for act in (
            lambda d: d.list(), lambda d: d.new("bug", "x"), lambda d: d.get("BUG_001"),
        ):
            with pytest.raises(UsageError, match="signpost.*items.path"):
                act(WorkItemDomain(m))
        assert (m.root / "docs/backlog.rst").read_bytes() == page

    def test_there_and_back(self, tmp_path):
        m = one_page_project(tmp_path)
        before = {i.id: i for i in backend_for(m).load_all()}
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        m.data["items"]["path"] = "docs/backlog"
        pages = texts(backend_for(m))
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/all.rst")
        assert done.signposts == () and texts(backend_for(m)) == pages, "the source is not written"
        back = {i.id: i for i in SphinxNeedsBackend(m.root / "docs/all.rst").load_all()}
        assert back == before

    def test_a_page_with_windows_line_ends_keeps_them(self, tmp_path):
        m = one_page_project(tmp_path)
        page = m.root / "docs/backlog.rst"
        page.write_bytes(OLD_PAGE.replace("\n", "\r\n").encode())
        expected = backend_for(m).load_all()
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        store = store_at(m, "sphinx_needs", m.root / "docs/backlog")
        for name in ("index.rst", "BUG_001.rst", "IDEA_001.rst"):
            written = (store.path / name).read_bytes()
            assert written.count(b"\n") == written.count(b"\r\n") > 5, name
        after = {i.id: i for i in store.load_all()}
        assert all(differences(item, after[item.id]) == [] for item in expected)

    def test_a_dry_run_writes_nothing(self, tmp_path):
        m = one_page_project(tmp_path)
        before = everything(m.root)
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog", dry_run=True)
        assert done.dry_run and done.signposts == (m.root / "docs/backlog.rst",)
        assert everything(m.root) == before

    def test_what_the_page_says_besides_its_items_is_never_lost(self, tmp_path):
        m = one_page_project(tmp_path)
        write(m.root, "docs/backlog/index.rst", "Backlog\n=======\n\nWhat this page is.\n")
        before = everything(m.root)
        with pytest.raises(UsageError) as said:
            WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        for part in ("backlog.rst", "backlog/index.rst", "'A word between.'", "Closing words."):
            assert part in str(said.value)
        assert "What this page is." not in str(said.value), "the index says that already"
        assert everything(m.root) == before

    def test_an_index_that_says_it_all_is_kept(self, tmp_path):
        page = "Backlog\n=======\n\nIntro.\n\n.. bug:: T\n   :id: BUG_001\n"
        m = one_page_project(tmp_path, page)
        mine = "Work\n====\n\nIntro.\n\nAnd more.\n"
        write(m.root, "docs/backlog/index.rst", mine)
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        assert (m.root / "docs/backlog/index.rst").read_text() == mine

    @pytest.mark.parametrize("text, title", [
        (".. bug:: T\n   :id: BUG_001\n", "Backlog"),
        ("One\n---\n\n.. bug:: T\n   :id: BUG_001\n\nTwo\n---\n", "Backlog"),
        ("Work\n----\n\n.. bug:: T\n   :id: BUG_001\n", "Work"),
    ])
    def test_the_index_has_one_title(self, tmp_path, text, title):
        m = one_page_project(tmp_path, text)
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        index = (m.root / "docs/backlog/index.rst").read_text()
        tops = [s.title for s in core_pages.sections(index) if s.depth == 0]
        assert tops == [title]
        assert core_pages.is_signpost((m.root / "docs/backlog.rst").read_text())

    def test_the_closed_page_goes_too(self, tmp_path):
        retired = OLD_PAGE.replace(":status: fixed", ":status: closed")
        m = one_page_project(tmp_path, retired, closed_path="docs/closed.rst")
        write(m.root, "docs/closed.rst", OLD_CLOSED)
        done = WorkItemDomain(m).migrate(
            "sphinx_needs", m.root / "docs/backlog", closed_path=m.root / "docs/retired"
        )
        assert done.open == ("BUG_002", "IDEA_001") and done.closed == ("BUG_001", "BUG_009")
        assert done.signposts == (m.root / "docs/backlog.rst", m.root / "docs/closed.rst")
        assert ":doc:`/retired/index`" in (m.root / "docs/closed.rst").read_text()
        left = (m.root / "docs/backlog.rst").read_text()
        assert "- _`Batch two`: :doc:`/retired/BUG_001`\n" in left
        assert (m.root / "docs/retired/index.rst").read_text().startswith(
            "Retired\n=======\n\nGone ones.\n\n.. toctree::"
        )

    def test_a_closed_page_with_nothing_closed_on_it_joins_the_open_ones(self, tmp_path):
        m = one_page_project(tmp_path, closed_path="docs/closed.rst")
        write(m.root, "docs/closed.rst", OLD_CLOSED.replace(":status: closed", ":status: fixed"))
        done = WorkItemDomain(m).migrate(
            "sphinx_needs", m.root / "docs/backlog", closed_path=m.root / "docs/retired"
        )
        assert done.closed == () and "BUG_009" in done.open
        assert not (m.root / "docs/retired").exists()
        assert ":doc:`/backlog/index`" in (m.root / "docs/closed.rst").read_text()
        assert "\nRetired\n=======\n\nGone ones.\n" in (
            m.root / "docs/backlog/index.rst"
        ).read_text()

    def test_a_new_closed_folder_is_called_what_it_is(self, tmp_path):
        m = one_page_project(tmp_path, OLD_PAGE.replace(":status: fixed", ":status: closed"))
        WorkItemDomain(m).migrate(
            "sphinx_needs", m.root / "docs/backlog", closed_path=m.root / "docs/retired"
        )
        assert (m.root / "docs/retired/index.rst").read_text().startswith("Closed items\n====")

    def test_without_a_docs_project_the_source_is_never_written(self, tmp_path):
        m = project(tmp_path, {"backend": "sphinx_needs", "path": "backlog.rst"})
        write(m.root, "backlog.rst", OLD_PAGE)
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "backlog")
        assert done.signposts == () and (m.root / "backlog.rst").read_text() == OLD_PAGE

    def test_a_page_outside_the_docs_project_is_never_written(self, tmp_path):
        m = one_page_project(tmp_path)
        write(m.root, "elsewhere.rst", OLD_PAGE)
        m.data["items"]["path"] = "elsewhere.rst"
        (m.root / "docs/backlog.rst").unlink()
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        assert done.signposts == () and (m.root / "elsewhere.rst").read_text() == OLD_PAGE

    def test_a_folder_without_an_index_is_led_to_by_its_first_page(self, tmp_path):
        m = one_page_project(tmp_path, "Backlog\n=======\n\n.. bug:: T\n   :id: BUG_005\n")
        store = store_at(m, "sphinx_needs", m.root / "docs/backlog")
        store.add(make("bug", 3))
        (store.path / INDEX_PAGE).unlink()
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        text = (m.root / "docs/backlog.rst").read_text()
        assert "- _`Backlog`: :doc:`/backlog/BUG_003`\n" in text

    def test_a_closed_store_outside_the_docs_project_is_led_to_by_nothing(self, tmp_path):
        m = one_page_project(tmp_path, OLD_PAGE.replace(": fixed", ": closed"))
        done = WorkItemDomain(m).migrate(
            "sphinx_needs", m.root / "docs/backlog", closed_path=m.root / "old"
        )
        assert done.closed == ("BUG_001",) and done.signposts == (m.root / "docs/backlog.rst",)
        text = (m.root / "docs/backlog.rst").read_text()
        assert core_pages.signpost_targets(text) == {
            "/backlog/index", "/backlog/BUG_002", "/backlog/IDEA_001",
        }

    def test_a_closed_page_inside_the_open_folder_is_a_store_of_its_own(self, tmp_path):
        m = one_page_project(tmp_path, OLD_PAGE.replace(": fixed", ": closed"))
        closed = m.root / "docs/backlog/closed.rst"
        done = WorkItemDomain(m).migrate(
            "sphinx_needs", m.root / "docs/backlog", closed_path=closed
        )
        assert done.closed == ("BUG_001",)
        assert "- _`Batch two`: :doc:`/backlog/closed`\n" in (
            m.root / "docs/backlog.rst"
        ).read_text()
        m.data["items"].update(path="docs/backlog", closed_path="docs/backlog/closed.rst")
        assert [i.id for i in backend_for(m).load_all()] == ["BUG_002", "IDEA_001"]
        assert backend_for(m).next_id("bug") == "BUG_003"

    def test_a_page_inside_the_folder_it_leaves_is_refused(self, tmp_path):
        m = one_page_project(tmp_path)
        WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        m.data["items"]["path"] = "docs/backlog"
        before = everything(m.root)
        with pytest.raises(UsageError, match="docs/backlog/all.rst lies in docs/backlog"):
            WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog/all.rst")
        assert everything(m.root) == before


class TestOtherMoves:
    def test_a_markdown_store_fills_pages_in_order(self, tmp_path):
        m = markdown_project(tmp_path, docs=True)
        m.data["docs"]["pages"] = {"max_lines": 24}
        done = WorkItemDomain(m).migrate("sphinx_needs", None, pandoc=Echo())
        assert done.path == m.root / "docs" / "backlog"
        store = store_at(m, "sphinx_needs", done.path)
        assert layout(store) == {
            "BUG_001.rst": ["BUG_001"], "BUG_002.rst": ["BUG_002"],
            "IDEA_001.rst": ["IDEA_001", "IDEA_002"],
        }
        back = {i.id: i for i in store.load_all()}
        assert all(differences(item, back[item.id]) == [] for item in items())

    def test_markdown_items_may_lie_in_the_folder_the_pages_go_to(self, tmp_path):
        """The default of both: ``docs/backlog``. One reads ``.md``, the other
        ``.rst``, so neither is in the other's way."""
        m = project(tmp_path, {"backend": "markdown", "path": "docs/backlog"}, docs=True)
        for item in items():
            backend_for(m).save(item)
        before = {n: b for n, b in everything(m.root).items() if n.endswith(".md")}
        for path in (m.root / "docs/backlog").iterdir():
            os.utime(path, ns=(1, 1))
        done = WorkItemDomain(m).migrate("sphinx_needs", None, pandoc=Echo())
        assert len(done.open) == 4 and done.signposts == ()
        after = everything(m.root)
        assert {n: b for n, b in after.items() if n.endswith(".md")} == before
        assert {p.stat().st_mtime_ns for p in (m.root / "docs/backlog").glob("*.md")} == {1}

    def test_a_construct_left_unconverted_names_its_page(self, tmp_path):
        m = markdown_project(tmp_path, docs=True)
        m.data["docs"]["pages"] = {"max_lines": 24}
        key = para("Press", raw_inline("html", "<kbd>x</kbd>"))
        fake = FakePandoc({
            "The body.\n\n  indented line\n\nLast.": doc(key), "Closed.": doc(key),
        })
        done = WorkItemDomain(m).migrate("sphinx_needs", None, pandoc=fake)
        assert [(u.id, u.path.name) for u in done.unconverted] == [
            ("BUG_001", "BUG_001.rst"), ("BUG_002", "BUG_002.rst"),
        ]
        for found in done.unconverted:
            line = found.path.read_text().splitlines()[found.line - 1]
            assert ".. invariant-unconverted:: raw html" in line

    def test_items_the_folder_holds_are_kept_and_the_new_ones_go_between(self, tmp_path):
        m = project(tmp_path, {"backend": "json", "path": "open.json"}, docs=True)
        for item in (make("bug", 5, body=0), make("bug", 7, body=0)):
            backend_for(m).save(item)
        target = store_at(m, "sphinx_needs", m.root / "docs/backlog")
        for n in (4, 6):
            target.add(make("bug", n))
        done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        assert done.kept == 2
        assert layout(target) == {"BUG_004.rst": ["BUG_004", "BUG_005", "BUG_006", "BUG_007"]}

    def test_an_id_that_cannot_name_a_page_is_refused_and_nothing_is_written(self, tmp_path):
        m = project(tmp_path, {"backend": "json", "path": "open.json"}, docs=True)
        backend_for(m).save(Item(id="a/b", type="bug", title="x", status="filed"))
        with pytest.raises(UsageError, match="'a/b' cannot name a page.*Nothing was written"):
            WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
        assert not (m.root / "docs/backlog").exists()


RULESET = """\
version: 2
sections:
  - {id: docs, title: Documents}
rules:
  - id: docs.items-carry-no-design
    section: docs
    title: Work items carry no design
    statement: An item holds the problem.
    severity: warn
    phases: [review]
    applies_to:
      - docs/backlog.rst   # by hand
    check: {kind: judgement, evidence: citation, scope: diff}
  - id: docs.everything
    section: docs
    title: All of it
    statement: Every page is read.
    severity: warn
    phases: [review]
    applies_to: ["docs/**"]
    check: {kind: judgement, evidence: citation, scope: diff}
"""


class TestWhatWatchedThePage:
    @pytest.fixture
    def watched(self, tmp_path) -> Manifest:
        m = one_page_project(tmp_path)
        write(m.root, "docs/guidelines/ruleset.yaml", RULESET)
        m.data["guidelines"]["ruleset"] = "docs/guidelines/ruleset.yaml"
        return m

    def ruleset(self, m) -> str:
        return (m.root / "docs/guidelines/ruleset.yaml").read_text()

    def test_a_rule_that_watched_it_watches_the_folder_too(self, watched):
        done = WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        assert done.widened == ("docs.items-carry-no-design",)
        assert self.ruleset(watched) == RULESET.replace(
            "      - docs/backlog.rst   # by hand\n",
            "      - docs/backlog.rst   # by hand\n      - docs/backlog/**\n",
        )
        assert any("invariant guidelines render" in note for note in done.notes)

    def test_the_closed_items_place_is_watched_as_well(self, watched):
        write(watched.root, "docs/backlog.rst", OLD_PAGE.replace(": fixed", ": closed"))
        WorkItemDomain(watched).migrate(
            "sphinx_needs", watched.root / "docs/backlog", closed_path=watched.root / "docs/old"
        )
        rule = yaml.safe_load(self.ruleset(watched))["rules"][0]
        assert rule["applies_to"] == ["docs/backlog.rst", "docs/backlog/**", "docs/old/**"]

    def test_a_ruleset_with_windows_line_ends_keeps_them(self, watched):
        path = watched.root / "docs/guidelines/ruleset.yaml"
        path.write_bytes(RULESET.replace("\n", "\r\n").encode())
        WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        written = path.read_bytes()
        assert written.count(b"\n") == written.count(b"\r\n") == RULESET.count("\n") + 1

    def test_a_ruleset_in_a_store_is_written_only_where_its_lock_is_asked_for(
        self, watched, monkeypatch
    ):
        monkeypatch.setattr(leftpage, "guidelines_in_store", lambda manifest: True)
        done = WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        assert done.widened == () and self.ruleset(watched) == RULESET
        (said,) = [note for note in done.notes if "by hand" in note]
        assert "docs/backlog/**" in said and "project's store" in said

    def test_a_dry_run_says_it_and_leaves_the_ruleset(self, watched):
        done = WorkItemDomain(watched).migrate(
            "sphinx_needs", watched.root / "docs/backlog", dry_run=True
        )
        assert done.widened == ("docs.items-carry-no-design",)
        assert self.ruleset(watched) == RULESET

    def test_a_write_that_is_not_admitted_writes_nothing(self, watched):
        before = everything(watched.root)

        def admit(paths):
            assert [p.name for p in paths] == ["ruleset.yaml"]
            raise UsageError("take the docs lock first")

        with pytest.raises(UsageError, match="docs lock"):
            WorkItemDomain(watched).migrate(
                "sphinx_needs", watched.root / "docs/backlog", admit=admit
            )
        assert everything(watched.root) == before

    def test_a_ruleset_that_cannot_be_read_stops_the_move(self, watched):
        write(watched.root, "docs/guidelines/ruleset.yaml", "rules: [")
        before = everything(watched.root)
        with pytest.raises(UsageError, match="does not validate.*Nothing was written"):
            WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        assert everything(watched.root) == before

    def test_a_list_it_cannot_write_in_is_said_with_what_to_add(self, watched):
        shared = RULESET.replace(
            "    applies_to:\n      - docs/backlog.rst   # by hand\n",
            "    applies_to: &pages [docs/backlog.rst]\n",
        ).replace('applies_to: ["docs/**"]', "applies_to: *pages")
        write(watched.root, "docs/guidelines/ruleset.yaml", shared)
        done = WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        said = "\n".join(done.notes)
        assert "by hand" in said and "docs/backlog/**" in said
        assert core_pages.is_signpost((watched.root / "docs/backlog.rst").read_text())

    def test_a_setting_that_names_the_page_is_named(self, watched):
        watched.data["privacy"]["scope"] = ["docs", "docs/backlog.rst"]
        watched.data["privacy"]["allow"] = [{"value": "x", "paths": ["docs/backlog.rst"]}]
        watched.data["session"]["exempt_paths"] = ["docs/*.rst", ".claude/**"]
        done = WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        (said,) = [note for note in done.notes if "privacy.scope" in note]
        assert "privacy.allow" in said and "docs/backlog" in said
        assert "exempt_paths" not in said and "items.path" not in said

    def test_the_list_that_leads_to_it_is_named(self, watched):
        done = WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        assert any("backlog/index" in note and "toctree" in note for note in done.notes)

    def test_a_link_written_relative_to_the_page_is_named_with_its_item(self, watched):
        page = OLD_PAGE.replace(
            "   Body of two.\n",
            "   See :doc:`architecture/overview`, :doc:`the rules </rules>` and\n"
            "   `out <https://example.invalid/x>`__.\n\n   .. image:: pictures/a.png\n",
        ).replace("A word between.", "A word between, as :doc:`requirements` says.")
        write(watched.root, "docs/backlog.rst", page)
        done = WorkItemDomain(watched).migrate("sphinx_needs", watched.root / "docs/backlog")
        (said,) = [note for note in done.notes if "relative" in note]
        # The option of BUG_002 holds one more, `x`.
        assert "4 link(s)" in said and "from the root" in said
        for part in ("BUG_002 (architecture/overview)", "BUG_002 (pictures/a.png)",
                     "the index (requirements)"):
            assert part in said
        assert "/rules" not in said and "example" not in said


# -- the gates that read the store ------------------------------------------------


@pytest.fixture
def toy(tmp_path) -> Path:
    """The docs-build tests' enforced project, its backlog a folder."""
    root = tmp_path / "main"
    root.mkdir()
    git_in(root, "init", "-q", "-b", "master")
    git_in(root, "config", "user.email", "test@example.invalid")
    git_in(root, "config", "user.name", "Test")
    write(root, "docs/conf.py", "extensions = ['sphinx_needs']\n")
    write(root, "docs/requirements.txt", "sphinx==9.1.1\n")
    write(root, "docs/architecture/overview.rst", "Overview\n========\n")
    body = manifest_body()
    body["items"]["path"] = "docs/backlog"
    body.setdefault("docs", {})["pages"] = {"max_lines": 30}
    write_manifest(root, body)
    store = backend_for(Manifest.locate(root))
    store.add(make("bug", 1))
    old = make("bug", 2)
    old.body = "As DEC_ADR_404 said, long ago."
    store.add(old)
    store.add(make("bug", 3, body=1))
    commit(root, "init")
    assert layout(store) == {"BUG_001.rst": ["BUG_001", "BUG_002", "BUG_003"]}
    return root


class TestTheGates:
    def test_an_edit_of_a_page_is_an_edit_of_an_item(self, toy):
        wt, _ = worktree(toy)
        call = edit_call(wt / "docs/backlog/BUG_001.rst", "   Ruled in DEC_ADR_009.\n")
        assert one(at_hook(toy, wt, call), LINKED).blocks
        beside = edit_call(wt / "docs/backlog-notes.rst", "   Ruled in DEC_ADR_009.\n")
        assert one(at_hook(toy, wt, beside), LINKED).verdict.skipped

    def test_a_line_a_cut_moved_was_not_written_by_this_change(self, toy, monkeypatch):
        """An id nothing holds, named by an old item, stops no session that
        only filed or grew another one beside it."""
        wt, fake = worktree(toy)
        green_with(fake, "DEC_ADR_001")
        build(wt)
        store = backend_for(Manifest.locate(wt))
        grow(store, "BUG_001", 19)
        assert layout(store)["BUG_002.rst"] == ["BUG_002", "BUG_003"]
        commit(wt, "grown")
        result = one(ctx(toy, wt), LINKED)
        assert result.verdict.ok and not result.verdict.skipped, result.render()
        item = store.get("BUG_003")
        item.body = "As DEC_ADR_405 says now."
        store.save(item)
        commit(wt, "said")
        result = one(ctx(toy, wt), LINKED)
        assert result.blocks and "DEC_ADR_405" in result.verdict.message
        assert "DEC_ADR_404" not in result.verdict.message

    def test_neither_was_a_line_the_whole_backlog_moved_with(self, toy):
        main_page = "Backlog\n=======\n\n.. bug:: Old\n   :id: BUG_001\n\n   As DEC_ADR_404 said.\n"
        body = yaml.safe_load((toy / MANIFEST_RELPATH).read_text())
        body["items"]["path"] = "docs/backlog.rst"
        write_manifest(toy, body)
        write(toy, "docs/backlog.rst", main_page)
        git_in(toy, "rm", "-rq", "docs/backlog")
        commit(toy, "one page")
        wt, fake = worktree(toy)
        green_with(fake, "DEC_ADR_001")
        WorkItemDomain(Manifest.locate(wt)).migrate("sphinx_needs", None)
        body["items"]["path"] = "docs/backlog"
        write_manifest(wt, body)
        write_manifest(toy, body)
        build(wt)
        commit(wt)
        result = one(ctx(toy, wt), LINKED)
        assert result.verdict.ok and not result.verdict.skipped, result.render()

    def test_the_folder_is_exempt_from_isolation(self, toy):
        m = Manifest.locate(toy)
        for name in ("docs/backlog/BUG_001.rst", "docs/backlog/index.rst"):
            assert is_exempt_path(m, toy, toy / name), name
        assert not is_exempt_path(m, toy, toy / "docs/backlog-notes.rst")
        m.data["items"]["exempt"] = False
        assert not is_exempt_path(m, toy, toy / "docs/backlog/BUG_001.rst")

    @pytest.mark.parametrize("scope, seen", [(["docs/backlog"], True), (["docs/other"], False)])
    def test_the_privacy_gate_reads_a_page_where_the_scope_names_the_folder(
        self, toy, scope, seen
    ):
        m = Manifest.locate(toy)
        m.data["privacy"]["scope"] = scope
        context = RuleContext(manifest=m, cwd=toy)
        address = f"someone{chr(64)}corp.example"  # put together here, so no file holds one
        context.payload = edit_call(toy / "docs/backlog/BUG_001.rst", f"write to {address}\n")
        (result,) = evaluate(["privacy.clean"], context)
        assert result.verdict.ok is not seen

    def test_a_status_with_no_history_is_drift_on_a_page_too(self, toy):
        page = toy / "docs/backlog/BUG_001.rst"
        page.write_text(page.read_text().replace(":status: filed", ":status: fixed", 1))
        (result,) = evaluate(
            ["item.history_matches_status"], RuleContext(manifest=Manifest.locate(toy), cwd=toy)
        )
        assert not result.verdict.ok and "BUG_001" in result.verdict.detail


class TestTheSweep:
    def test_it_commits_every_page_its_filings_changed(self, proj):  # noqa: F811
        """One of them was there and not tracked: git reports it alike before
        and after, and only what it holds says that a bug was filed on it."""
        m = sweep_manifest(proj, items__backend="sphinx_needs", docs__pages={"max_lines": 20})
        store = backend_for(m)
        store.add(make("bug", 1))
        assert "?? docs/backlog/BUG_001.rst" in git_in(
            proj, "status", "--porcelain", "--untracked-files=all"
        )
        sweep_domain(proj, Suite(), m).run()
        assert "docs/backlog" in git_in(proj, "status", "--porcelain")
        commit_change(proj)
        page = store.path / "BUG_001.rst"
        git_in(proj, "rm", "-q", "--cached", "docs/backlog/BUG_001.rst")
        git_in(proj, "commit", "-qm", "untracked again")
        names = [f"tests/test_a.py::test_{n}" for n in range(3)]
        report = sweep_domain(proj, Suite(failing=names), m).run()
        assert report.committed, report.commit_error
        assert len(report.filed) == 3
        committed = set(git_in(proj, "show", "--name-only", "--format=", "HEAD").splitlines())
        assert {f"docs/backlog/{name}" for name in texts(store)} <= committed
        assert page.is_file() and len(texts(store)) > 1
        assert git_in(proj, "status", "--porcelain") == ""


# -- a write is one commit -----------------------------------------------------------


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    """A project whose item writes are committed as they are made."""
    root = tmp_path / "widgets"
    root.mkdir()
    git_in(root, "init", "-q", "-b", "main")
    git_in(root, "config", "user.email", "t@example.invalid")
    git_in(root, "config", "user.name", "T")
    write(root, MANIFEST_RELPATH, yaml.safe_dump({
        "version": 1,
        "items": {"backend": "sphinx_needs", "path": "docs/backlog", "commit_on_write": True},
        "docs": {"pages": {"max_lines": 20}},
    }))
    commit(root, "init")
    monkeypatch.chdir(root)
    monkeypatch.setattr(cli_main, "_oracle_cache", lambda: ScanCache())
    for name in ("INVARIANT_HOST_SESSION_ID", "INVARIANT_SESSION_ID", "INVARIANT_HANDOFF"):
        monkeypatch.delenv(name, raising=False)
    return root


class TestTheCommit:
    def test_a_write_that_begins_a_page_commits_both(self, repo, capsys):
        body = "\n".join(f"Line {n}." for n in range(1, 8))
        assert main(["item", "new", "bug", "--title", "One", "--body", body]) == 0
        assert main(["item", "new", "bug", "--title", "Two", "--body", "Short."]) == 0
        assert git_in(repo, "status", "--porcelain", "--untracked-files=all") == ""
        shown = git_in(repo, "show", "--name-only", "--format=%s", "HEAD~1").split()
        assert shown == [
            "Backlog:", "new", "BUG_001", "docs/backlog/BUG_001.rst", "docs/backlog/index.rst",
        ]
        assert main(["item", "transition", "BUG_001", "reproduced", "--force", "--reason",
                     "seen; twice"]) == 0
        assert git_in(repo, "status", "--porcelain", "--untracked-files=all") == ""
        shown = git_in(repo, "show", "--name-only", "--format=%s", "HEAD").splitlines()
        assert shown[0] == "Backlog: transition BUG_001 reproduced"
        assert [line for line in shown[1:] if line] == [
            "docs/backlog/BUG_001.rst", "docs/backlog/BUG_002.rst",
        ]

    def test_a_clash_names_the_page(self, repo, capsys):
        assert main(["item", "new", "bug", "--title", "One"]) == 0
        assert main(["item", "new", "bug", "--title", "x", "--field", "id=bug_001"]) == 2
        assert "already in docs/backlog/BUG_001.rst" in capsys.readouterr().err

    def test_a_placement_is_refused(self, repo, capsys):
        assert main(["item", "new", "bug", "--title", "One", "--section", "Batch"]) == 2
        assert "order of their ids" in capsys.readouterr().err
        assert not (repo / "docs/backlog").exists()


class TestTheCommand:
    def test_it_says_what_became_of_the_page_and_what_to_switch(
        self, tmp_path, monkeypatch, capsys
    ):
        m = one_page_project(tmp_path)
        monkeypatch.chdir(m.root)
        argv = ["item", "migrate", "--to", "sphinx_needs", "--path", "docs/backlog"]
        assert main([*argv, "--dry-run"]) == 0
        out = capsys.readouterr().out
        assert "docs/backlog.rst: a signpost to the new pages then" in out
        assert "the source store and the manifest are unchanged" in out
        assert main(argv) == 0
        out = capsys.readouterr().out
        assert "migrated 3 item(s) from sphinx_needs (docs/backlog.rst)" in out
        assert "docs/backlog.rst: a signpost to the new pages now" in out
        assert "note: docs/backlog.rst is a signpost: in the toctree" in out
        assert "source store" not in out and "Switch it in this session" in out
        assert "    items.path: docs/backlog\n" in f"{out}\n"

    def test_as_json_it_names_the_page_and_the_rules(self, tmp_path, monkeypatch, capsys):
        m = one_page_project(tmp_path)
        monkeypatch.chdir(m.root)
        assert main(["--json", "item", "migrate", "--to", "sphinx_needs"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["signposts"] == ["docs/backlog.rst"] and payload["widened"] == []
        assert payload["path"] == "docs/backlog" and len(payload["notes"]) == 2


def test_the_minimal_index_is_the_empty_one():
    assert index_page() == index_page("\n") == index_page("Backlog\n=======\n")


# -- the proof: this repository's own backlog ------------------------------------------


def test_a_copy_of_this_repositorys_backlog_in_pages(tmp_path):
    """The page as it was committed, moved to a folder with the limit of 500:
    every item reads back the same, no line is left behind, and no page is too
    long but for one that holds a single item."""
    shown = subprocess.run(
        ["git", "show", "HEAD:docs/backlog.rst"], cwd=REPO, capture_output=True, check=False
    )
    text = shown.stdout.decode("utf-8")
    if shown.returncode or core_pages.is_signpost(text):
        pytest.skip("the backlog is in pages already")
    m = one_page_project(tmp_path, text)
    m.data["docs"]["pages"] = {"max_lines": 500}
    expected = backend_for(m).load_all()
    assert len(expected) >= 300
    done = WorkItemDomain(m).migrate("sphinx_needs", m.root / "docs/backlog")
    store = store_at(m, "sphinx_needs", done.path)
    back = {i.id: i for i in store.load_all()}
    assert len(back) == len(expected)
    for item in expected:
        assert differences(item, back[item.id]) == [], item.id
    fits(store)
    pages = texts(store)
    assert 40 <= len(pages) <= 80, len(pages)
    for name, ids in layout(store).items():
        assert name == f"{ids[0]}.rst"
        numbers = [int(i.split("_")[1]) for i in ids]
        assert numbers == sorted(numbers)
    written = Counter(
        line for page in [*pages.values(), (store.path / INDEX_PAGE).read_text()]
        for line in page.splitlines()
    )
    lost = Counter(line for line in text.splitlines() if line.strip()) - written
    assert not lost, list(lost)[:3]
    assert json.dumps([i.to_dict() for i in store.load_all()])
