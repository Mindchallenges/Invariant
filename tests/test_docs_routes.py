"""The library's routes: books, a page in parts, a draft with its changes, the
search, a view, the last look and the pictures (ADR-045 I21 to I23).

Every answer goes through :class:`AppFront`, as the web agent sends it, and is
held to its schema. The editions are made from pages written by hand; what a
draft is built from is another test's (``test_docs_reader_builds``).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlencode, urlsplit

import pytest
from conftest import write_manifest

from invariant.core.plainwords import plain
from invariant.oracle.appapi import AppFront, Offered
from invariant.oracle.contract import documents as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import document
from invariant.oracle.documents import looked as looked_module
from invariant.oracle.documents import making, routes, sources
from invariant.oracle.documents.builds import Builds, LiveTask, Standing
from invariant.oracle.documents.kept import Edition, Failure, Shelf
from invariant.oracle.documents.looked import Looked
from invariant.oracle.documents.routes import Library, Registered
from invariant.oracle.documents.why import DRAFT_SENTENCES, SENTENCES
from invariant.oracle.exchange import Request

DAY = 86400.0
NOW = 1_000 * DAY
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 20


def need(id_, body="<p>Why.</p>"):
    return f'<table class="need" id="{id_}"><tr class="need content"><td>{body}</td></tr></table>'


NEEDS = [
    {"id": "DEC_1", "type": "dec", "type_name": "Decision", "title": "One bill", "status": "accepted",
     "docname": "design/bill", "affects": ["COMP_1", "GONE_1"], "sweep_key": "nightly"},
    {"id": "DEC_1_A", "type": "dec", "type_name": "Decision", "title": "By date", "status": "accepted",
     "docname": "design/bill", "part_of": ["DEC_1"], "affects": ["COMP_1", "COMP_2"]},
    {"id": "COMP_1", "type": "comp", "type_name": "Component", "title": "Bills", "docname": "parts"},
    {"id": "COMP_2", "type": "comp", "type_name": "Component", "title": "Dates", "docname": "parts"},
]
BILL = ('<section id="bill"><h1>One bill</h1><p>See <a href="../parts.html#COMP_1">it</a>.</p>'
        + need("DEC_1", "<ul><li>first</li><li>second</li></ul>") + need("DEC_1_A")
        + '<img src="../_images/sum.png" alt="Sum"><svg></svg><style>x</style></section>')
PAGES = {"index": ("Billing", "<section id='top'><h1>Billing</h1><p>What we send.</p></section>", None),
         "design/bill": ("One bill", BILL, "Decisions"),
         "parts": ("The parts", "<section id='p'><h1>The parts</h1>" + need("COMP_1") + need("COMP_2")
                   + "</section>", "Design"),
         "long": ("Long", "<section id='l'><h1>Long</h1>" + "".join(
             f"<section id='s{n}'><h2>Part {n}</h2><p>{'word ' * 300}</p></section>" for n in range(120))
             + "</section>", "Design")}


def make(folder: Path, pages=PAGES, needs=NEEDS, touched=None) -> Path:
    """An edition's folder of ``pages``: a name with its title, body and part."""
    raw = folder / "raw"
    (raw / "pages").mkdir(parents=True)
    (raw / "images").mkdir()
    (raw / "images" / "sum.png").write_bytes(PNG)

    def write(name, value):
        (raw / name).write_text(json.dumps(value), encoding="utf-8")

    names = list(pages)
    for number, (name, (title, body, _)) in enumerate(pages.items(), 1):
        chapters = "".join(f'<li><a href="#s{n}">Part {n}</a></li>' for n in range(120)
                           if f"id='s{n}'" in body)
        write(f"pages/{number}.json", {
            "name": name, "address": f"{name}.html", "source": f"{name}.rst", "title": title,
            "body": body, "contents": f"<ul><li><a href='#'>{title}</a><ul>{chapters}</ul></li></ul>",
            "before": names[number - 2] if number > 1 else None,
            "after": names[number] if number < len(names) else None})
    write("book.json", {"title": "Billing docs", "front": names[0], "images": "_images", "pages": [
        {"name": name, "title": title, "depth": int(number > 1), "part": part, "loose": False,
         "file": number} for number, (name, (title, _, part)) in enumerate(pages.items(), 1)]})
    write("said.json", {"format": 1, "error": None, "count": 0, "warnings": []})
    write("needs.json", {"current_version": "", "versions": {"": {
        "needs_schema": {"properties": {"affects": {"field_type": "links"},
                                        "part_of": {"field_type": "links"},
                                        "sweep_key": {"field_type": "extra"}}},
        "needs": {n["id"]: n for n in needs}}}})
    making.make(raw, folder / "made",
                touched or {"design/bill.rst": NOW - 2 * DAY, "index.rst": NOW - 40 * DAY})
    return folder / "made"


class NoPrograms:
    def run(self, *_):
        raise AssertionError("a route builds nothing")

    def stop(self):
        pass


class Mac:
    """Two registered projects, of which Billing has been read."""

    def __init__(self, tmp_path):
        self.home, self.tmp = tmp_path / "home", tmp_path
        self.registered = [Registered("/x/billing/.git", "Billing", 0, tmp_path / "billing"),
                           Registered("/x/web/.git", "Website", 1, tmp_path / "web")]
        for project in self.registered:
            project.root.mkdir()
            write_manifest(project.root, {"version": 1, "project": {"name": project.name}})
        self.tasks: dict[str, list[LiveTask]] = {}
        self.builds = Builds(self.home, lambda: [p.project for p in self.registered], NoPrograms())
        self.library = Library(self.home, self.builds, lambda: self.registered,
                               lambda key: self.tasks.get(key, []))
        self.front = AppFront(None, [self.library.group()], offered=lambda: Offered(False, False, None),
                              own_page=lambda headers: headers.get("origin") == "own", body_cap=4096,
                              clock=lambda: NOW)
        self.count = 0

    def shelf(self, number=0) -> Shelf:
        return self.builds.shelf(self.registered[number].project)

    def land(self, commit="c1", number=0, session=None, **given):
        self.count += 1
        self.shelf(number).put(make(self.tmp / f"make{self.count}", **given), commit, NOW - DAY, session)
        edition = self.shelf(number).edition(session)
        if session is None:
            self.builds.index.fill(self.registered[number].key, commit, edition)
        return edition

    def ask(self, path, status=200, **query):
        """The data of a ``GET``, held to the schema, or the sentence of a refusal."""
        query = {k: v for k, v in query.items() if v is not None}
        response = self.send(Request("GET", f"/api/v1{path}?{urlencode(query)}", {}))
        assert response.status == status, response.body[:300]
        body = json.loads(response.body)
        if status != 200:
            assert plain(body["error"]) and body["error"].endswith(".")
            return body["error"]
        written = document(contract.FEATURE)
        route = next(r for r in written["x-routes"] if r["path"] == f"/api/v1{path}")
        check(body["data"], {**route["answer"], "$defs": written["$defs"]})
        return body["data"]

    def send(self, request):
        return self.front.answer(request, request.headers, urlsplit(request.path), None)

    def post(self, body, origin="own"):
        return self.send(Request("POST", "/api/v1/documents/looked", {
            "origin": origin, "content-type": "application/json"}, json.dumps(body).encode()))


BILLING = "/x/billing/.git"


@pytest.fixture
def mac(tmp_path):
    return Mac(tmp_path)


@pytest.fixture
def landed(mac):
    mac.land()
    return mac


# -- the library ---------------------------------------------------------------


def test_the_library_lists_every_project_and_says_why_one_cannot_be_read(landed):
    landed.builds._without["/x/web/.git"] = "no-documents"
    books = landed.ask("/documents")
    billing, website = books["books"]
    assert (billing["name"], billing["tint"], billing["title"], billing["pages"]) == (
        "Billing", 0, "Billing docs", 4)
    assert (billing["says"], billing["why"]) == ("Decisions and Design", None)
    assert billing["lately"] == "“One bill” changed 2 days ago."
    assert (website["pages"], website["why"]) == (0, SENTENCES["no-documents"])
    assert books["fresh"] == [] and books["more"] is None
    assert books["searching"] == "Search both projects" and books["searchable"] is True
    assert books["asked"].startswith("No calls for you here.")


def test_a_project_nobody_has_looked_at_yet_is_being_made(mac):
    assert mac.ask("/documents")["books"][0]["why"] == SENTENCES["making"]


def test_whats_new_is_newest_first_over_all_projects_and_twenty_at_most(landed):
    many = {f"p{n}": (f"Page {n}", "<p>a</p>", None) for n in range(15)}
    landed.registered.append(Registered("/x/shop/.git", "Shop", 2, landed.registered[1].root))
    for number, project in enumerate(landed.registered[1:], 1):
        Looked(landed.home, project.key).meet(landed.land("c1", number, pages={"p0": many["p0"]}), 1.0)
        landed.land("c2", number, pages=many, touched={"p3.rst": NOW - number, "p4.rst": NOW - 10})
    books = landed.ask("/documents")
    assert len(books["fresh"]) == 20 and books["more"] == "and 8 more pages"
    first = books["fresh"][0]
    assert (first["name"], first["page"], first["what"], first["when"]) == (
        "Website", "p3", "new page", NOW - 1)
    assert books["fresh"][1]["name"] == "Shop"


def test_without_the_module_the_search_field_says_so(landed, monkeypatch):
    monkeypatch.setattr(routes.index, "possible", lambda: False)
    books = landed.ask("/documents")
    assert (books["searchable"], books["searching"]) == (False, "Searching is not possible on this Mac.")
    hits = landed.ask("/documents/search", words="bill")
    assert (hits["rows"], hits["why"]) == ([], "Searching is not possible on this Mac.")


def test_a_book_is_its_pages_in_order(landed):
    book = landed.ask("/documents/book", project=BILLING)
    assert [(leaf["page"], leaf["depth"], leaf["part"]) for leaf in book["leaves"]] == [
        ("index", 0, None), ("design/bill", 1, "Decisions"), ("parts", 1, "Design"), ("long", 1, "Design")]


@pytest.mark.parametrize("path", ["book", "page", "part", "view"])
def test_a_project_without_documents_and_one_not_registered(landed, path):
    landed.builds._without["/x/web/.git"] = "no-tools"
    given = {"page": "index", "part": "0", "edition": "c1", "need": "DEC_1"}
    assert landed.ask(f"/documents/{path}", 404, project="/x/web/.git", **given) == SENTENCES["no-tools"]
    assert "not registered" in landed.ask(f"/documents/{path}", 404, project="/etc", **given)
    assert "not registered" in landed.ask(f"/documents/{path}", 404, **given)


def test_documents_still_being_made_are_to_be_asked_for_again(mac):
    assert mac.ask("/documents/page", 503, project=BILLING, page="index") == SENTENCES["making"]


# -- a page --------------------------------------------------------------------


def test_a_page_says_where_it_stands_and_how(landed):
    page = landed.ask("/documents/page", project=BILLING, page="design/bill")
    assert (page["over"], page["title"], page["edition"], page["parts"]) == (
        "Billing, decisions", "One bill", "c1", 1)
    assert page["line"] == "Accepted. Last changed 2 days ago."
    assert (page["before"]["title"], page["after"]["title"]) == ("Billing", "The parts")
    assert page["missing"] == "1 part cannot be shown here."
    assert (page["older"], page["draft"], page["view"]) == (None, None, "DEC_1")
    index = landed.ask("/documents/page", project=BILLING, page="index")
    assert (index["over"], index["before"], index["view"], index["missing"]) == ("Billing", None, None, None)
    assert re.fullmatch(r"Last changed \d+ \w{3}( \d{4})?\.", index["line"])
    assert landed.ask("/documents/page", project=BILLING, page="parts")["line"] == ""


def test_a_needs_head_says_its_fields_and_leads_to_titles(landed):
    shown = landed.ask("/documents/page", project=BILLING, page="design/bill")["shown"]
    head = shown["needs"]["DEC_1"]
    assert (head["word"], head["title"], head["status"]) == ("Decision", "One bill", "accepted")
    assert head["fields"] == [{"name": "sweep key", "value": "nightly"}]
    assert head["links"] == [{"name": "affects", "to": [
        {"id": "COMP_1", "title": "Bills", "page": "parts"}, {"id": "GONE_1", "title": "GONE_1", "page": None}]}]
    assert shown["needs"]["DEC_1_A"]["links"][-1]["name"] == "part of"


def test_a_long_page_comes_with_the_part_that_is_asked_for(landed):
    page = landed.ask("/documents/page", project=BILLING, page="long")
    assert page["parts"] > 2 and page["shown"]["number"] == 0
    assert [e["title"] for e in page["contents"]][:2] == ["Long", "Part 0"]
    last = next(e for e in page["contents"] if e["place"] == "s119")
    assert last["part"] == page["parts"] - 1
    there = landed.ask("/documents/page", project=BILLING, page="long", place="s119")
    assert there["shown"]["number"] == last["part"]
    assert "s119" in [b["place"] or b["section"] for b in there["shown"]["blocks"]]
    marks = [b["mark"] for n in range(page["parts"]) for b in landed.ask(
        "/documents/part", project=BILLING, page="long", part=n, edition="c1")["blocks"]]
    assert len(marks) == 241
    assert landed.ask("/documents/page", project=BILLING, page="long", place="gone")["shown"]["number"] == 0


def test_a_need_is_found_without_its_page(landed):
    page = landed.ask("/documents/page", project=BILLING, need="COMP_2")
    assert (page["page"], page["view"]) == ("parts", "COMP_2")
    assert "not in these documents" in landed.ask("/documents/page", 404, project=BILLING, need="NONE")


@pytest.mark.parametrize("page", ["nowhere", "../state", "/etc/passwd", "", "design/bill.rst"])
def test_a_page_that_is_none(landed, page):
    assert "no such page" in landed.ask("/documents/page", 404, project=BILLING, page=page)


@pytest.mark.parametrize("part", ["9", "-1", "x", "", "0/../0", "１"])
def test_a_part_that_is_none(landed, part):
    landed.ask("/documents/part", 404, project=BILLING, page="index", part=part, edition="c1")


def test_a_part_of_another_edition_is_told_apart(landed):
    landed.land("c2")
    said = landed.ask("/documents/part", 409, project=BILLING, page="index", part=0, edition="c1")
    assert said == "These documents are newer now. Open the page again."


def test_an_older_page_says_why_it_is_not_the_newest(landed):
    landed.shelf().failed(Failure("c2", "t", "failed", "ConfigError: secret/path", NOW))
    page = landed.ask("/documents/page", project=BILLING, page="index")
    assert page["older"] == SENTENCES["failed"] and page["shown"]["blocks"]
    assert landed.ask("/documents")["books"][0]["why"] is None


# -- pictures ------------------------------------------------------------------


def test_a_picture_is_its_bytes_by_its_fingerprint(landed):
    page = landed.ask("/documents/page", project=BILLING, page="design/bill")
    name = next(n["has"]["image"] for b in page["shown"]["blocks"] for n in [b["node"], *b["node"]["nodes"]]
                if "image" in n["has"])
    query = urlencode({"project": BILLING, "name": name})
    response = landed.send(Request("GET", f"/api/v1/documents/picture?{query}", {}))
    assert (response.status, response.body, response.header("content-type")) == (200, PNG, "image/png")
    assert response.header("x-content-type-options") == "nosniff"


@pytest.mark.parametrize("name", ["", "../book.json", "../../state.json", "a.svg", "/etc/passwd",
                                  "a" * 32 + ".png", "%2e%2e/book.json"])
def test_nothing_but_a_kept_picture_is_a_picture(landed, name):
    assert "no such picture" in landed.ask("/documents/picture", 404, project=BILLING, name=name)


# -- the search ----------------------------------------------------------------


def test_a_search_answers_in_rows_with_the_projects_names(landed):
    landed.land("w1", 1, pages={"index": ("Website", "<p>a bill too</p>", None)}, needs=[])
    hits = landed.ask("/documents/search", words='"bill"')
    assert hits["says"] == "4 places on 2 pages." and hits["why"] is None
    billing = next(row for row in hits["rows"] if row["name"] == "Billing")
    assert (billing["title"], billing["says"], billing["hits"][0]["page"]) == (
        "One bill", "3 places", "design/bill")
    assert {row["tint"] for row in hits["rows"]} == {0, 1}
    assert any(p["found"] for p in billing["hits"][0]["pieces"])
    assert landed.ask("/documents/search", words="bill", project="/x/web/.git")["rows"][0]["name"] == "Website"
    assert "not registered" in landed.ask("/documents/search", 404, words="bill", project="/etc")


def test_a_book_with_many_hits_is_one_row_named_by_the_project(landed):
    landed.land("c2", pages={f"p{n}": (f"Page {n}", "<p>a stamp</p>", None) for n in range(5)}, needs=[])
    row, = landed.ask("/documents/search", words="stamp")["rows"]
    assert (row["title"], row["says"], len(row["hits"])) == ("Billing docs", "5 places on 5 pages", 5)


def test_a_search_on_one_page(landed):
    hits = landed.ask("/documents/search", words="part 7", project=BILLING, page="long")
    assert hits["rows"][0]["hits"][0]["place"] == "s7"


def test_nothing_found_and_nothing_to_search_yet(landed, tmp_path):
    assert landed.ask("/documents/search", words="nowhere")["says"] == "Nothing was found."
    assert landed.ask("/documents/search")["rows"] == []
    landed.builds.index.path.unlink()
    hits = landed.ask("/documents/search", words="bill")
    assert hits["why"] == "The library cannot be searched yet. It can once its documents are ready."


def test_what_is_no_longer_registered_is_not_shown(landed):
    del landed.registered[0]
    assert landed.ask("/documents/search", words="bill")["rows"] == []


# -- a view --------------------------------------------------------------------


def test_a_view_has_the_titles_and_the_links_the_needs_have(landed):
    view = landed.ask("/documents/view", project=BILLING, need="DEC_1")
    assert (view["question"], view["subject"]["title"]) == ("what-a-decision-changes", "One bill")
    assert [(p["id"], p["title"], p["group"]) for p in view["parts"]] == [
        ("COMP_1", "Bills", "parts"), ("COMP_2", "Dates", "parts")]
    assert view["groups"][0]["title"] == "The parts" and view["more"] is None
    shaped = landed.ask("/documents/view", project=BILLING, need="COMP_1")
    assert shaped["says"] == "The one decision that shaped this part. Tap it."
    assert "nothing to draw" in landed.ask("/documents/view", 404, project=BILLING, need="GONE_1")
    assert "nothing to draw" in landed.ask("/documents/view", 404, project=BILLING, need="DEC_1", group="x")


def test_a_drawing_that_is_cut_says_so_and_its_list_is_whole(landed):
    needs = [{"id": f"COMP_{n:02}", "type": "comp", "title": f"C{n}", "docname": "parts"} for n in range(43)]
    needs.append({"id": "DEC_9", "type": "dec", "title": "All", "docname": "index",
                  "affects": [n["id"] for n in needs]})
    landed.land("c2", needs=needs)
    view = landed.ask("/documents/view", project=BILLING, need="DEC_9")
    assert len(view["parts"]) == 43 and [p["drawn"] for p in view["parts"]].count(True) == 40
    assert view["more"] == "40 are drawn, the list has all 43."


# -- the last look -------------------------------------------------------------


def test_a_look_is_noted_with_the_edition_that_was_shown(landed):
    Looked(landed.home, BILLING).meet(landed.shelf().edition(), 1.0)
    landed.land("c2", pages={**PAGES, "index": ("Billing", "<p>other</p>", None)})
    assert [f["page"] for f in landed.ask("/documents")["fresh"]] == ["index"]
    look = {"project": BILLING, "page": "index", "edition": "c2"}
    assert landed.post({**look, "edition": "c1"}).status == 409
    assert landed.post(look, origin="evil").status == 403
    assert landed.post({**look, "page": "nowhere"}).status == 404
    assert landed.post({**look, "project": "/etc"}).status == 404
    done = landed.post(look)
    assert (done.status, json.loads(done.body)["data"]) == (200, None)
    assert landed.ask("/documents")["fresh"] == []
    assert Looked(landed.home, BILLING).looks()["index"].when == NOW


def test_after_a_landing_what_was_new_before_is_not_said_again(landed, monkeypatch):
    """The answer is kept, and the build is part of what it is kept by (DEC_ADR_050_I3)."""
    Looked(landed.home, BILLING).meet(landed.shelf().edition(), 1.0)
    # As though the record had lain for a while: only then has it a stamp to keep an answer by.
    monkeypatch.setattr(looked_module, "SETTLES_SECONDS", -60.0)
    assert landed.ask("/documents")["fresh"] == []
    landed.land("c2", pages={**PAGES, "index": ("Billing", "<p>other</p>", None)})
    assert [f["page"] for f in landed.ask("/documents")["fresh"]] == ["index"]


def test_a_noted_look_does_not_have_every_page_compared_again(landed, monkeypatch):
    """What was compared is kept from one request to the next (DEC_ADR_050_I3)."""
    Looked(landed.home, BILLING).meet(landed.shelf().edition(), 1.0)
    changed = {name: (title, "<p>other</p>", part)
               for name, (title, _, part) in PAGES.items() if name != "long"}
    landed.land("c2", pages={**PAGES, **changed})
    made, real = [], looked_module.what_changed
    monkeypatch.setattr(looked_module, "what_changed", lambda *a: made.append(1) or real(*a))
    assert len(landed.ask("/documents")["fresh"]) == len(made) == 3
    assert landed.post({"project": BILLING, "page": "index", "edition": "c2"}).status == 200
    made.clear()
    assert len(landed.ask("/documents")["fresh"]) == 2
    assert made == []


# -- drafts --------------------------------------------------------------------


@pytest.fixture
def drafted(landed, monkeypatch):
    """A task under way that has changed one page and written another."""
    landed.tasks[BILLING] = [LiveTask("s-1", "Bills by date", landed.tmp / "wt")]
    monkeypatch.setattr(sources, "touched", lambda root, worktrees: dict.fromkeys(
        worktrees, frozenset({"design/bill.rst", "fresh.rst"})))
    standing = {}
    monkeypatch.setattr(landed.builds, "draft", lambda project, session, worktree: standing.get(
        "now") or landed.builds.standing(project, session))
    landed.standing = standing
    return landed


def draft(mac, body, of="d1", **more):
    return mac.land(of, session="s-1", pages={**PAGES, "design/bill": ("One bill", body, "Decisions"), **more})


def test_a_page_a_task_changes_says_so_and_is_still_what_landed(drafted):
    page = drafted.ask("/documents/page", project=BILLING, page="design/bill")
    assert page["draft"] == {"session": "s-1", "task": "Bills by date", "why": None, "showing": False,
                             "says": "A task under way is changing this page: “Bills by date”."}
    assert page["edition"] == "c1"
    assert drafted.ask("/documents/page", project=BILLING, page="index")["draft"] is None


def test_what_a_task_saved_a_moment_ago_is_said_at_the_next_look(drafted, monkeypatch):
    """No clock keeps what git said before (DEC_ADR_050_I3)."""
    says = {"files": frozenset()}
    monkeypatch.setattr(sources, "touched", lambda root, worktrees: dict.fromkeys(worktrees, says["files"]))
    def draft():
        return drafted.ask("/documents/page", project=BILLING, page="design/bill")["draft"]

    assert draft() is None
    says["files"] = frozenset({"design/bill.rst"})
    assert draft()["session"] == "s-1"
    says["files"] = frozenset()
    assert draft() is None


def test_git_is_asked_once_for_all_tasks_and_the_first_of_them_is_named(drafted, monkeypatch):
    drafted.tasks[BILLING] = [LiveTask(f"s-{n}", f"Task {n}", drafted.tmp / f"wt{n}") for n in range(4)]
    asked = []

    def touched(root, worktrees):
        asked.append(list(worktrees))
        return {tree: frozenset({"design/bill.rst"} if tree.name in ("wt2", "wt3") else ()) for tree in worktrees}

    monkeypatch.setattr(sources, "touched", touched)
    page = drafted.ask("/documents/page", project=BILLING, page="design/bill")
    assert page["draft"]["session"] == "s-2"
    assert asked == [[drafted.tmp / f"wt{n}" for n in range(4)]]


def test_a_page_is_shown_where_nobody_can_say_what_the_tasks_changed(drafted, monkeypatch, capsys):
    def broken(root, worktrees):
        raise sources.NotReadable("unreadable")

    monkeypatch.setattr(sources, "touched", broken)
    assert drafted.ask("/documents/page", project=BILLING, page="design/bill")["draft"] is None
    assert "NotReadable" in capsys.readouterr().err


def test_no_task_under_way_asks_nothing_of_git(landed, monkeypatch):
    monkeypatch.setattr(sources.git, "resolve_commit", lambda *_: pytest.fail("git was asked"))
    assert landed.ask("/documents/page", project=BILLING, page="index")["draft"] is None


def test_a_draft_still_being_made_keeps_the_landed_page(drafted):
    drafted.standing["now"] = Standing(None, None, "making")
    page = drafted.ask("/documents/page", project=BILLING, page="design/bill", draft="s-1")
    assert page["shown"]["blocks"] and page["edition"] == "c1"
    assert (page["draft"]["why"], page["draft"]["showing"]) == ("The draft is being made readable.", False)
    drafted.standing["now"] = Standing(None, None, "failed")
    page = drafted.ask("/documents/page", project=BILLING, page="design/bill", draft="s-1")
    assert page["draft"]["why"] == DRAFT_SENTENCES["failed"]


def changes(page):
    return [(n, c["at"], c["kind"], c["node"] and c["node"]["text"])
            for n, b in enumerate(page["shown"]["blocks"]) for c in b["changes"]]


def test_a_draft_is_shown_with_its_changes_marked(drafted):
    draft(drafted, BILL.replace("<li>second</li>", "<li>second</li><li>third</li>")
          .replace("<p>See", "<p>Do see"))
    page = drafted.ask("/documents/page", project=BILLING, page="design/bill", draft="s-1")
    assert (page["draft"]["showing"], page["edition"]) == (True, "d1")
    assert page["asked"].startswith("This is a draft. No calls for you here")
    assert changes(page) == [(1, [], "changed", None), (2, [0, 2], "new", None)]
    part = drafted.ask("/documents/part", project=BILLING, page="design/bill", part=0, edition="d1",
                       draft="s-1")
    assert part == page["shown"]


def test_what_a_draft_takes_away_is_there_to_be_struck_through(drafted):
    draft(drafted, BILL.replace("<li>first</li>", "").replace("<p>See", "<hr><p>See")
          .replace(need("DEC_1_A"), "").replace('<img src="../_images/sum.png" alt="Sum">', ""))
    page = drafted.ask("/documents/page", project=BILLING, page="design/bill", draft="s-1")
    assert changes(page) == [(1, [], "new", None), (3, [0, 0], "gone", "first")]
    assert [n["kind"] for n in page["shown"]["ending"]] == ["need", "paragraph"]
    assert page["shown"]["needs"]["DEC_1_A"]["title"] == "By date"


def test_a_page_that_is_new_or_not_changed_or_gone_in_the_draft(drafted):
    draft(drafted, BILL, fresh=("Fresh", "<p>new</p>", None))
    page = drafted.ask("/documents/page", project=BILLING, page="fresh", draft="s-1")
    assert page["draft"]["says"] == "This whole page is new." and changes(page) == []
    index = drafted.ask("/documents/page", project=BILLING, page="index", draft="s-1")
    assert index["draft"]["says"] == "The draft changes nothing on this page."
    assert "no such page" in drafted.ask("/documents/page", 404, project=BILLING, page="fresh")
    book = drafted.ask("/documents/book", project=BILLING, draft="s-1")
    assert "fresh" in [leaf["page"] for leaf in book["leaves"]]


def test_a_draft_of_a_task_that_is_over_is_not_built(drafted):
    page = drafted.ask("/documents/page", project=BILLING, page="index", draft="s-9")
    assert page["draft"]["why"] == "This task is not under way any more." and page["edition"] == "c1"
    assert not page["draft"]["showing"]


def test_tasks_that_cannot_be_read_hide_no_page(landed, capsys):
    def broken(key):
        raise OSError("no")

    landed.library._tasks = broken
    assert landed.ask("/documents/page", project=BILLING, page="index")["draft"] is None
    assert "OSError" in capsys.readouterr().err


def test_which_files_each_task_has_touched(tmp_path):
    root = tmp_path / "billing"
    root.mkdir()
    write_manifest(root, {"version": 1, "project": {"name": "Billing"}, "docs": {"format": "sphinx"}})

    def git(cwd, *args):
        subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c",
                        "commit.gpgsign=false", *args], cwd=cwd, check=True, capture_output=True)

    for name in ("docs/conf.py", "docs/architecture/a.rst", "docs/b.rst", "src/x.py"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("a", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x")
    one, other, gone = (tmp_path / name for name in ("wt", "wt2", "gone"))
    for tree in (one, other):
        git(root, "worktree", "add", "-q", str(tree), "-b", tree.name)
    assert sources.touched(root, [one, other]) == {one: frozenset(), other: frozenset()}
    (one / "docs/b.rst").write_text("b", encoding="utf-8")
    git(one, "commit", "-qam", "y")
    (one / "docs/architecture/new.rst").write_text("n", encoding="utf-8")
    (one / "src/x.py").write_text("n", encoding="utf-8")
    (other / "docs/architecture/a.rst").write_text("n", encoding="utf-8")
    # What landed since a task began is not the task's.
    (root / "docs/b.rst").write_text("landed", encoding="utf-8")
    git(root, "commit", "-qam", "z")
    # One whose folder went meanwhile hides nothing of the others.
    assert sources.touched(root, [one, gone, other]) == {
        one: {"b.rst", "architecture/new.rst"}, gone: frozenset(), other: {"architecture/a.rst"}}
    (other / "docs/b.rst").write_text("just now", encoding="utf-8")
    assert sources.touched(root, [other]) == {other: {"architecture/a.rst", "b.rst"}}
    assert sources.touched(root, []) == {}


def test_the_index_of_a_worktree_is_left_as_it_is(tmp_path):
    """An agent works there, so what Oracle asks takes no lock on it and writes nothing."""
    root = tmp_path / "billing"
    root.mkdir()
    write_manifest(root, {"version": 1, "project": {"name": "Billing"}, "docs": {"format": "sphinx"}})

    def git(cwd, *args):
        return subprocess.run(["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c",
                               "commit.gpgsign=false", *args], cwd=cwd, check=True,
                              capture_output=True, text=True).stdout.strip()

    for name in ("docs/conf.py", "docs/b.rst"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("a", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "x")
    tree = tmp_path / "wt"
    git(root, "worktree", "add", "-q", str(tree), "-b", "wt")
    index = Path(git(tree, "rev-parse", "--absolute-git-dir")) / "index"
    # The same words at another time: a plain ``git status`` would write the index anew for this.
    os.utime(tree / "docs/b.rst", (NOW, NOW))
    before = index.read_bytes()
    assert sources.touched(root, [tree]) == {tree: frozenset()}
    assert index.read_bytes() == before


# -- the builds are told which drafts are in use -------------------------------


def test_the_drafts_of_tasks_that_are_over_go(tmp_path):
    mac = Mac(tmp_path)
    mac.land()
    for session in ("s-1", "s-2"):
        mac.land("d1", session=session)
    told = {"now": [LiveTask("s-1", "t", tmp_path)]}
    builds = Builds(mac.home, lambda: [mac.registered[0].project], NoPrograms(),
                    tasks=lambda key: told["now"])
    builds._due = lambda project: None
    told["now"] = None
    builds.look()
    assert mac.shelf().edition("s-2") is not None
    told["now"] = [LiveTask("s-1", "t", tmp_path)]
    builds.look()
    assert mac.shelf().edition("s-1") is not None and mac.shelf().edition("s-2") is None


def test_every_sentence_is_in_the_apps_own_words():
    said = [*SENTENCES.values(), *DRAFT_SENTENCES.values(), *routes.SENTENCES]
    for sentence in said:
        assert plain(sentence), sentence
        assert not re.search(r"\b(session|window|Claude|queue|invariant|documents tab)\b", sentence, re.IGNORECASE)


def test_an_edition_that_goes_while_it_is_read_is_asked_for_again(landed, monkeypatch):
    real, calls = Edition.page, []

    def page(self, name):
        calls.append(name)
        if len(calls) == 1:
            raise routes.Gone("That page is not here any more.")
        return real(self, name)

    monkeypatch.setattr(Edition, "page", page)
    assert landed.ask("/documents/page", project=BILLING, page="index")["title"] == "Billing"
