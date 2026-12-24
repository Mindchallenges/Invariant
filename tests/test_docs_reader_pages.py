"""What is kept of a build: addresses, needs, blocks and parts, and the folder
they lie in (ADR-045 I20).

The driver's folder is written here by hand, as ``driver.py`` writes it, so
that a page's every turn can be asked for without a Sphinx.
"""

from __future__ import annotations

import hashlib
import json
import stat
from pathlib import Path

import pytest

from invariant.core.needs import load_needs_json
from invariant.oracle.documents import making, pages
from invariant.oracle.documents.addresses import PageLinks, Site, outside, picture_type
from invariant.oracle.documents.kept import (
    Edition,
    Failure,
    Gone,
    Record,
    Shelf,
    fingerprint,
)
from invariant.oracle.documents.needs import described, heads, small
from invariant.oracle.documents.tree import Node, read

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 20

NEEDS = {
    "created": "2026-01-01T00:00:00", "current_version": "1", "project": "Billing",
    "versions": {"1": {
        "created": "2026-01-01T00:00:00",
        "needs_schema": {"properties": {
            "implements": {"field_type": "links"}, "implements_back": {"field_type": "backlinks"},
            "severity": {"field_type": "extra"}, "rank": {"field_type": "extra"},
            "content": {"field_type": "core"}}},
        "needs": {
            "DEC_1": {"id": "DEC_1", "type": "dec", "type_name": "Decision", "title": "One bill",
                      "status": "accepted", "docname": "design/invoice", "doctype": ".rst",
                      "lineno": 4, "content": "A long text.", "implements": ["COMP_1"],
                      "implements_back": [], "severity": None, "rank": 3},
            "COMP_1": {"id": "COMP_1", "type": "comp", "type_name": "Component", "title": "Bills",
                       "status": None, "docname": "index", "implements": [], "severity": " "},
            "EXT_1": {"id": "EXT_1", "type": "dec", "title": "Elsewhere", "is_external": True},
        }}},
}

INVOICE = """<section id="invoice"><h1>Invoice<a class="headerlink" href="#invoice">¶</a></h1>
<p>See <a href="../index.html#COMP_1">COMP_1</a> and <a href="../index.html">home</a>.</p>
<img src="../_images/sum.png" alt="Sum"><img src="../_images/plan.svg" alt="Plan">
<section id="rates"><h2>Rates</h2><p>None.</p></section>
<table class="need" id="DEC_1"><tr class="need content"><td class="need content"><p>Monthly.</p></td>
</tr></table></section>"""


def raw(folder: Path, *, body=INVOICE, said=None, needs=NEEDS) -> Path:
    """Billing's documents as the driver leaves them."""
    def write(name, value):
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    write("pages/1.json", {"name": "index", "address": "index.html", "title": "Billing &amp; <b>co</b>",
                           "body": "<p id='COMP_1'>Home</p><script>x()</script><blink>y</blink>",
                           "contents": "", "before": None, "after": "design/invoice"})
    write("pages/2.json", {"name": "design/invoice", "address": "design/invoice.html",
                           "title": "Invoice", "body": body, "before": "index", "after": None,
                           "contents": '<ul><li><a href="#">Invoice</a><ul><li><a href="#rates">Rates'
                                       '</a></li><li><a href="../index.html">Other</a></li>'
                                       '<li><a href="#gone">Gone</a></li></ul></li></ul>'})
    write("book.json", {"title": "Billing <i>docs</i>", "front": "index", "images": "_images",
                        "pages": [
        {"name": "index", "title": "Billing", "depth": 0, "part": None, "loose": False, "file": 1},
        {"name": "design/invoice", "title": "Invoice", "depth": 1, "part": "Design", "loose": False,
         "file": 2},
        {"name": "lost", "title": "Lost", "depth": 0, "part": None, "loose": True, "file": None}]})
    write("said.json", said or {"format": 1, "error": None, "count": 2, "warnings": ["a", "b"]})
    if needs is not None:
        write("needs.json", needs)
    (folder / "images").mkdir()
    (folder / "images" / "sum.png").write_bytes(PNG)
    (folder / "images" / "plan.svg").write_text("<svg onload='x()'/>", encoding="utf-8")
    return folder


@pytest.fixture
def edition(tmp_path):
    made = tmp_path / "made"
    assert making.main([str(raw(tmp_path / "raw")), str(made)]) == 0
    return Edition(made)


# -- addresses -----------------------------------------------------------------


@pytest.fixture
def site(tmp_path):
    return Site({"index.html": "index", "design/a b.html": "design/a b"}, {"DEC_1": "index"},
                tmp_path, "_images", lambda name, data: (tmp_path / name).write_bytes(data) and None)


@pytest.mark.parametrize(("address", "leads"), [
    ("", {"leads": "page", "page": "design/a b"}),
    ("#x%20y", {"leads": "page", "page": "design/a b"}),
    ("#über", {"leads": "page", "page": "design/a b", "place": "über"}),
    ("../index.html?q=1#top", {"leads": "page", "page": "index", "place": "top"}),
    ("../index.html#DEC_1", {"leads": "need", "need": "DEC_1", "page": "index", "place": "DEC_1"}),
    ("#DEC_1", {"leads": "page", "page": "design/a b", "place": "DEC_1"}),
    ("a%20b.html", {"leads": "page", "page": "design/a b"}),
    ("index.html", {"leads": "nowhere"}),
    ("../../index.html", {"leads": "nowhere"}),
    ("/index.html", {"leads": "nowhere"}),
    (" https://x.example/a?b=c#d\n", {"leads": "outside", "address": "https://x.example/a?b=c#d"}),
    ('http://x.example/"><b>', {"leads": "outside", "address": "http://x.example/%22%3E%3Cb%3E"}),
    ("MAILTO:pay@x.example", {"leads": "outside", "address": "MAILTO:pay@x.example"}),
    ("mailto:pay%40x.example", {"leads": "outside", "address": "mailto:pay%40x.example"}),
    ("mailto:nobody", {"leads": "nowhere"}),
    ("https://x.example/" + "a" * 2000, {"leads": "nowhere"}),
])
def test_where_a_link_leads(site, address, leads):
    assert PageLinks(site, "design/a b.html").leads(address) == leads


def test_an_address_outside_holds_nothing_unprintable():
    assert outside("https://x.example/\x01") is None and outside("ftp://x.example") is None


@pytest.mark.parametrize(("data", "kind"), [
    (PNG, "png"), (b"\xff\xd8\xff\xe0", "jpg"), (b"GIF89a..", "gif"), (b"RIFF1234WEBPVP8 ", "webp"),
    (b"<svg/>", None), (b"RIFF1234WAVE", None), (b"", None)])
def test_a_picture_is_one_by_its_first_bytes(data, kind):
    assert picture_type(data) == kind


def test_pictures_are_kept_once_by_what_they_are(site, tmp_path):
    for name in ("a.png", "b.txt"):
        (tmp_path / name).write_bytes(PNG)
    (tmp_path / "c.png").write_text("<svg/>", encoding="utf-8")
    links = PageLinks(site, "design/a b.html")
    name = f"{hashlib.sha256(PNG).hexdigest()[:32]}.png"
    assert links.picture("../_images/a.png") == links.picture("../_images/b.txt") == name
    assert (tmp_path / name).read_bytes() == PNG
    for address in ("../_images/c.png", "../_images/none.png", "../_images/../a.png", "../_images/",
                    "../a.png", "", "https://x.example/a.png", "http://[", "../_images/x/a.png"):
        assert links.picture(address) is None


# -- the needs -----------------------------------------------------------------


def test_the_kept_needs_are_still_a_file_core_reads(edition):
    text = edition.needs_file.read_text(encoding="utf-8")
    assert "A long text" not in text and "2026" not in text and "_back" not in text
    found = load_needs_json(edition.needs_file)
    assert found.link_options == ("implements",)
    assert {n.id: (n.docname, dict(n.links)) for n in found.needs} == {
        "COMP_1": ("index", {}), "DEC_1": ("design/invoice", {"implements": ("COMP_1",)})}


def test_what_a_page_says_of_a_need(edition):
    head = edition.needs()["DEC_1"]
    assert head.to_plain() == {
        "id": "DEC_1", "word": "Decision", "type": "dec", "title": "One bill", "status": "accepted",
        "fields": {"rank": "3"}, "links": {"implements": ["COMP_1"]}}
    assert head.words() == "Decision One bill DEC_1 accepted rank 3 implements COMP_1"
    assert edition.needs()["COMP_1"].fields == {}


def test_a_file_of_an_older_sphinx_needs_has_its_links_and_no_fields():
    old = {"current_version": "", "versions": {"": {"needs": {
        "A": {"id": "A", "type": "dec", "title": "", "links": ["B"], "links_back": [], "sev": "x"},
        "B": {"id": "B", "type": "dec", "title": "B", "links": [], "links_back": ["A"]},
        "C": "broken"}}}}
    found = heads(small(old))
    assert found["A"].title == "A" and found["A"].word == "dec" and found["A"].fields == {}
    assert found["A"].links == {"links": ("B",)} and set(found) == {"A", "B"}


# -- blocks, places, parts -----------------------------------------------------


def test_a_page_is_blocks_in_reading_order(edition):
    page = edition.page("design/invoice")
    assert (page.title, page.before, page.after) == ("Invoice", "index", None)
    blocks = edition.part("design/invoice", 0).blocks
    assert [(b.node.kind, b.section) for b in blocks] == [
        ("heading", "invoice"), ("paragraph", "invoice"), ("paragraph", "invoice"),
        ("heading", "rates"), ("paragraph", "rates"), ("need", "invoice")]
    assert page.places == {"invoice": 0, "rates": 3, "DEC_1": 5}
    assert [vars(e) for e in page.contents] == [
        {"title": "Invoice", "depth": 1, "place": None, "block": 0},
        {"title": "Rates", "depth": 2, "place": "rates", "block": 3}]
    assert set(edition.part("design/invoice", 0).needs) == {"DEC_1"}
    assert page.dropped == {"picture": 1} and page.part_of(5) == 0


def marks(markup, known=None, links=None):
    site = links or Site({"p": "p"}, {n: "p" for n in known or {}}, Path(), "_images",
                         lambda name, data: None)
    body = read(markup, PageLinks(site, "p"))
    return [pages.mark_of(node, known or {}) for node in body.tree.nodes]


def test_a_mark_changes_with_the_words_and_the_kinds_and_nothing_else():
    same = marks('<p id="a" style="color:red">See <a href="https://x.example">this</a>.</p>')
    assert same == marks('<p id="b">See\n <a class="y" href="#z">this</a>.</p>')
    assert same != marks('<p>See <a href="#z">that</a>.</p>') != marks("<p>See this.</p>")
    assert marks("<h2>a</h2>") != marks("<p>a</p>")
    assert marks("<p>ab</p>") != marks("<p>a<b>b</b></p>")


def marked(markup, known=None):
    known = known or {}
    site = Site({"p": "p"}, dict.fromkeys(known, "p"), Path(), "_images", lambda name, data: None)
    body, none = read(markup, PageLinks(site, "p")), read("", PageLinks(site, "p"))
    return pages.cut("p", "P", None, None, body, none, known)


def differing(old, new, way=()):
    """The ways to the marks that differ and have none further in that do."""
    found = [at for number, (a, b) in enumerate(zip(old, new, strict=True)) if a.mark != b.mark
             for at in (differing(a.points, b.points, (*way, number)) or [(*way, number)])]
    return found


DECISION = """<table class="need" id="DEC_1"><tr class="need content"><td class="need content"><p>Why.</p>
<ul><li><p>one</p></li><li id="two"><p>two</p><ol><li>%s</li><li>b <b>c</b></li></ol></li></ul>
</td></tr></table><table><tr><td>%s</td></tr></table><p>end</p>"""


def test_a_needs_title_has_no_strokes_of_its_author():
    """They mark code in the source; whoever reads a title sees the word."""
    raw = json.loads(json.dumps(NEEDS))
    raw["versions"]["1"]["needs"]["COMP_1"]["title"] = "``core/bills`` and `its` dates"
    kept = small(raw)
    assert heads(kept)["COMP_1"].title == "core/bills and its dates"
    assert {n.title for n in described(kept)} == {"One bill", "core/bills and its dates"}


def test_the_marks_go_into_needs_and_lists_as_deep_as_they_go():
    known = heads(small(NEEDS))
    _, (part,), old = marked(DECISION % ("a", "x"), known)
    assert [m.mark for m in old] == [b.mark for b in part.blocks]
    assert [m.place for m in old] == [b.place for b in part.blocks] == ["DEC_1", None, None]
    new = marked(DECISION % ("A", "x"), known)[2]
    (way,) = differing(old, new)
    assert way == (0, 1, 1, 1, 0)
    node = part.blocks[way[0]].node
    for number in way[1:]:
        node = node.nodes[number]
    assert node == Node("item", "a")
    assert old[0].points[1].points[1].place == "two"


def test_what_is_not_looked_into_changes_as_a_whole():
    known = heads(small(NEEDS))
    old, new = (marked(DECISION % ("a", cell), known)[2] for cell in "xy")
    assert differing(old, new) == [(1,)] and old[1].points == old[2].points == ()
    line = old[0].points[1].points[1].points[1].points[1]
    assert line.points == () and line.mark == pages.mark_of(
        Node("item", None, {}, (Node("text", "b "), Node("strong", "c"))), {})


def test_a_need_that_only_stands_otherwise_has_the_same_points():
    known = heads(small(NEEDS))
    other = {**known, "DEC_1": type(known["DEC_1"])(**{**vars(known["DEC_1"]), "status": "open"})}
    old, new = (marked(DECISION % ("a", "x"), heads_)[2][0] for heads_ in (known, other))
    assert old.mark != new.mark and old.points == new.points != ()


def test_the_marks_of_a_page_are_read_without_its_parts(edition):
    blocks = edition.part("design/invoice", 0).blocks
    found = edition.marks("design/invoice")
    assert [(m.mark, m.place) for m in found] == [(b.mark, b.place) for b in blocks]
    assert [len(m.points) for m in found] == [0, 0, 0, 0, 0, 1]
    with pytest.raises(Gone):
        edition.marks("nowhere")


def test_a_needs_status_is_one_of_its_words():
    table = '<table class="need" id="DEC_1"><tr class="need content"><td>x</td></tr></table>'
    known = heads(small(NEEDS))
    other = {**known, "DEC_1": type(known["DEC_1"])(**{**vars(known["DEC_1"]), "status": "open"})}
    assert marks(table, known) != marks(table, other)
    assert marks(table, known) == marks(table, known)


def test_a_long_page_comes_in_parts_that_together_are_the_page(tmp_path, monkeypatch):
    body = "".join(f'<section id="s{n}"><h2>{n}</h2><p>{"word " * 200}</p></section>'
                   for n in range(300))
    made = tmp_path / "made"
    making.make(raw(tmp_path / "raw", body=body), made)
    edition = Edition(made)
    page = edition.page("design/invoice")
    assert len(page.parts) > 3 and page.parts[0].first == 0
    assert all(p.bytes < pages.PART_BYTES + 3000 for p in page.parts)
    held = [edition.part("design/invoice", n).blocks for n in range(len(page.parts))]
    assert [len(blocks) for blocks in held] == [p.blocks for p in page.parts]
    assert [p.first for p in page.parts[1:]] == [p.first + p.blocks for p in page.parts[:-1]]
    assert sum(map(len, held)) == 600
    number = page.part_of(page.places["s299"])
    assert number == len(page.parts) - 1
    at = page.places["s299"] - page.parts[number].first
    assert held[number][at].node == Node("heading", "299", {"level": "2", "places": "s299"})


def test_a_page_with_nothing_on_it_has_no_parts(tmp_path):
    making.make(raw(tmp_path / "raw", body=""), tmp_path / "made")
    page = Edition(tmp_path / "made").page("design/invoice")
    assert page.parts == () and page.part_of(0) == 0


# -- making --------------------------------------------------------------------


def test_the_book_is_every_page_that_was_built(edition):
    book = edition.book()
    assert (book.title, book.front) == ("Billing docs", "index")
    assert [(p.name, p.depth, p.part, p.loose) for p in book.pages] == [
        ("index", 0, None, False), ("design/invoice", 1, "Design", False)]
    assert edition.page("index").title == "Billing & co"


def test_what_was_left_out_is_said_for_the_whole_build(edition):
    assert edition.said() == {"warnings": 2, "first": ["a", "b"], "unknown": {"blink": 1},
                              "dropped": {"program": 1, "picture": 1}}


def test_only_the_pictures_some_page_shows_are_kept(edition):
    name = f"{hashlib.sha256(PNG).hexdigest()[:32]}.png"
    assert [p.name for p in (edition.folder / "images").iterdir()] == [name]
    assert edition.image(name) == PNG
    for bad in ("../book.json", "x.svg", f"{name}/..", "", "a" * 32 + ".png", ".png", "x/y.png"):
        with pytest.raises(Gone):
            edition.image(bad)


def test_documents_without_needs_are_documents(tmp_path):
    making.make(raw(tmp_path / "raw", needs=None), tmp_path / "made")
    edition = Edition(tmp_path / "made")
    assert edition.needs() == {}
    assert edition.part("design/invoice", 0).blocks[-1].node.kind == "table"


@pytest.mark.parametrize(("said", "word"), [
    ({"format": 1, "error": "ConfigError: no such theme", "count": 0, "warnings": []}, "no such theme"),
    ({"format": 9}, "another version")])
def test_a_build_that_ended_early_makes_nothing_and_says_why(tmp_path, capsys, said, word):
    assert making.main([str(raw(tmp_path / "raw", said=said)), str(tmp_path / "made")]) == 2
    assert word in capsys.readouterr().err and not (tmp_path / "made").exists()


def test_when_a_file_last_changed_is_its_newest_commits_time(tmp_path):
    history = tmp_path / "history"
    history.write_bytes(b"\x00300\ndesign/invoice.rst\n\n\x00200\n\n\x00100\nindex.rst\ndesign/invoice.rst\n")
    assert making.touched(history) == {"design/invoice.rst": 300.0, "index.rst": 100.0}


def test_a_build_that_was_cut_off_makes_nothing(tmp_path, capsys):
    folder = raw(tmp_path / "raw")
    (folder / "said.json").unlink()
    assert making.main([str(folder), str(tmp_path / "made")]) == 2
    assert "said.json" in capsys.readouterr().err


# -- what is kept --------------------------------------------------------------


@pytest.fixture
def shelf(tmp_path):
    return Shelf(tmp_path / "documents", "/somewhere/billing/.git")


def made(tmp_path, name="new"):
    folder = tmp_path / name
    making.make(raw(tmp_path / f"raw-{name}"), folder)
    return folder


def test_a_shelf_with_nothing_on_it(shelf):
    assert shelf.edition() is None and shelf.record() == Record() and not shelf.folder.exists()


def test_the_newer_build_takes_the_place_of_the_one_before(shelf, tmp_path):
    shelf.put(made(tmp_path, "one"), "c1", 10.0)
    first = shelf.edition()
    assert first.book().title == "Billing docs"
    shelf.put(made(tmp_path, "two"), "c2", 20.0)
    assert [p.name for p in (shelf.folder / "landed").iterdir()] == ["c2"]
    assert (shelf.record().shown.made_of, shelf.record().shown.since) == ("c2", 20.0)
    assert shelf.edition().page("index").name == "index"
    with pytest.raises(Gone):
        first.page("index")
    with pytest.raises(Gone, match="no such page"):
        shelf.edition().page("../state")


def test_what_is_kept_is_the_users_alone_and_names_no_path(shelf, tmp_path):
    shelf.put(made(tmp_path), "c1", 1.0)
    assert stat.S_IMODE((shelf.folder / "landed").stat().st_mode) == 0o700
    assert stat.S_IMODE((shelf.folder / "state.json").stat().st_mode) == 0o600
    assert shelf.folder.name == fingerprint("/somewhere/billing/.git")
    assert "somewhere" not in (shelf.folder / "state.json").read_text(encoding="utf-8")


def test_a_failure_is_said_beside_what_is_shown_and_goes_with_the_next_build(shelf, tmp_path):
    shelf.put(made(tmp_path, "one"), "c1", 1.0)
    shelf.failed(Failure("c2", "tools", "failed", "ConfigError", 2.0))
    assert shelf.edition() is not None and shelf.record().failed.why == "failed"
    shelf.still("c3")
    assert (shelf.record().shown.made_of, shelf.record().shown.of) == ("c1", "c3")
    assert (shelf.record().failed.of, shelf.record().failed.at) == ("c3", 2.0)
    shelf.put(made(tmp_path, "two"), "c4", 4.0)
    assert shelf.record().failed is None


def test_a_draft_is_built_again_in_its_place_and_forgotten_with_its_session(shelf, tmp_path):
    shelf.put(made(tmp_path, "main"), "c1", 1.0)
    shelf.put(made(tmp_path, "one"), "d1", 2.0, "s-1")
    shelf.put(made(tmp_path, "two"), "d2", 3.0, "s-1")
    shelf.put(made(tmp_path, "three"), "d1", 3.0, "s-2")
    assert len(list((shelf.folder / "draft").iterdir())) == 2
    assert shelf.record("s-1").shown.of == "d2" and shelf.edition("s-1") is not None
    shelf.keep_drafts(["s-2"])
    assert shelf.edition("s-1") is None and shelf.edition("s-2") is not None
    assert len(list((shelf.folder / "draft").iterdir())) == 1 and shelf.edition() is not None


@pytest.mark.parametrize("text", ["{", "[]", '{"format": 0}', '{"format": 1, "landed": {}, "drafts": {}}',
                                  '{"format": 1, "landed": {"shown": {"x": 1}}, "drafts": {}}'])
def test_a_state_that_cannot_be_read_is_none(shelf, text):
    shelf.folder.mkdir(parents=True)
    (shelf.folder / "state.json").write_text(text, encoding="utf-8")
    assert shelf.record() == Record() and shelf.edition() is None


def test_a_build_of_another_shape_is_not_read(shelf, tmp_path, monkeypatch):
    folder = made(tmp_path)
    book = json.loads((folder / "book.json").read_text(encoding="utf-8"))
    (folder / "book.json").write_text(json.dumps({**book, "format": 0}), encoding="utf-8")
    shelf.put(folder, "c1", 1.0)
    assert shelf.edition() is None
