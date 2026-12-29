"""Search over the documents of all projects (ADR-045 I22).

Three made-up projects are written as the driver writes them and made into
editions, so what is indexed is what is kept.
"""

from __future__ import annotations

import contextlib
import json
import sqlite3
import stat
from pathlib import Path

import pytest

from invariant.oracle.documents import index as index_module
from invariant.oracle.documents import making, search, words
from invariant.oracle.documents.index import Index
from invariant.oracle.documents.kept import Edition
from invariant.oracle.documents.search import NotPossible, find, terms


def decision(id_, title, body):
    return (f'<table class="need" id="{id_}"><tr class="need content"><td>{body}</td></tr></table>', {
        "id": id_, "type": "dec", "type_name": "Decision", "title": title, "status": "accepted",
        "severity": "high"})


def documents(folder: Path, pages: dict[str, tuple[str, str]], needs=()) -> Edition:
    """An edition of ``pages``: a name with its title and its body."""
    raw = folder / "raw"
    (raw / "pages").mkdir(parents=True)

    def write(name, value):
        (raw / name).write_text(json.dumps(value), encoding="utf-8")

    for number, (name, (title, body)) in enumerate(pages.items(), 1):
        write(f"pages/{number}.json", {
            "name": name, "address": f"{name}.html", "title": title, "contents": "", "source": None,
            "body": f'<section id="top"><h1>{title}</h1>{body}</section>', "before": None, "after": None})
    write("book.json", {"title": folder.name, "front": next(iter(pages)), "images": "_images", "pages": [
        {"name": name, "title": title, "depth": 0, "part": None, "loose": False, "file": number}
        for number, (name, (title, _)) in enumerate(pages.items(), 1)]})
    write("said.json", {"format": 1, "error": None, "count": 0, "warnings": []})
    write("needs.json", {"current_version": "", "versions": {"": {
        "needs_schema": {"properties": {"severity": {"field_type": "extra"}}},
        "needs": {need["id"]: {**need, "docname": page} for page, need in needs}}}})
    assert making.main([str(raw), str(folder / "made")]) == 0
    return Edition(folder / "made")


ORDER, ORDER_NEED = decision("DEC_ORDER", "Order of bills", "<p>Bills go out by date.</p>"
                             "<ul><li>the oldest first</li><li><p>a reminder after ten days, "
                             "never sooner</p></li></ul>")
D2, D2_NEED = decision("DEC_ADR_045_D2", "The second point", "<p>See <code>core/needviews.py</code>.</p>")

BILLING = {
    "index": ("Billing", "<p>What we send.</p>"),
    "pruefung": ("Prüfung der Rechnung", (
        '<section id="masse"><h2>Maße</h2><p>Die Prüfung läuft auf der Straße.</p>'
        "<p>Ein zweiter Absatz.</p></section>")),
    "design/order": ("The order", ORDER + D2),
    "hours": ("Hours", (
        "<p>It starts only inside <code>oracle.chain.hours</code>, set by hand.</p>"
        "<p>Another chain of hours in the oracle.</p>")),
    "code": ("Words", "<pre>def pay(sum):\n    return Q7</pre><p>A ledger here.</p><p>And a stamp.</p>"),
}
WEBSITE = {
    "index": ("Website", "<p>Pages about a pruefung, spelled the long way.</p>"),
    "order": ("Order form", "<p>An order is placed.</p><p>The order goes to billing.</p>"),
}
SHOP = {f"p{n}": (f"Shelf {n}", f'<section id="s"><h2>Part</h2><p>An order on shelf {n}.</p></section>') for n in range(5)}


@pytest.fixture(scope="module")
def path(tmp_path_factory):
    root = tmp_path_factory.mktemp("search")
    index = Index(root / "home" / "search.sqlite")
    index.fill("billing", "c1", documents(root / "Billing", BILLING, [
        ("design/order", ORDER_NEED), ("design/order", D2_NEED)]))
    index.fill("website", "c2", documents(root / "Website", WEBSITE))
    index.fill("shop", "c3", documents(root / "Shop", SHOP))
    return index.path


def pages(found):
    return [(row.project, row.hits[0].page) for row in found.rows]


# -- a table of words ----------------------------------------------------------


@pytest.mark.parametrize(("typed", "first"), [
    ("Prüfung", ("billing", "pruefung")),
    ("prufung", ("billing", "pruefung")),
    ("Pruefung", ("billing", "pruefung")),
    ("PRÜFUNG rechnung", ("billing", "pruefung")),
    ("pruef", ("billing", "pruefung")),
    ("strasse", ("billing", "pruefung")),
    ("Straße", ("billing", "pruefung")),
    ("Masse", ("billing", "pruefung")),
    ("oracle.chain.hours", ("billing", "hours")),
    ("chain.hours", ("billing", "hours")),
    ("core/needviews.py", ("billing", "design/order")),
    ("core/needv", ("billing", "design/order")),
    ("needviews", ("billing", "design/order")),
    ("DEC_ADR_045_D2", ("billing", "design/order")),
    ("dec_adr_045_d2", ("billing", "design/order")),
    ("D2", ("billing", "design/order")),
    ("Q7", ("billing", "code")),
    ("order of bills", ("billing", "design/order")),
    ("the order", ("billing", "design/order")),
    ("order form", ("website", "order")),
    ("“a reminder after ten”", ("billing", "design/order")),
    ("reminder sooner", ("billing", "design/order")),
    ("bills high", ("billing", "design/order")),
    ("ledger stamp", ("billing", "code")),
])
def test_each_query_finds_its_page_first(path, typed, first):
    assert pages(find(path, typed))[0] == first


def test_the_three_spellings_find_all_three(path):
    for typed in ("Prüfung", "prufung", "Pruefung"):
        assert set(pages(find(path, typed))) == {("billing", "pruefung"), ("website", "index")}


@pytest.mark.parametrize("typed", [
    "", "   ", "...", "\"\"", "nowhere", "Q", "ho", "\"chain oracle\"", "oracle.hours.chain",
    "order nowhere", "\"ten days sooner\""])
def test_what_is_not_there_is_not_found(path, typed):
    assert find(path, typed).rows == ()


@pytest.mark.parametrize("typed", [
    'order" OR "x', "order*", "title:order", "NEAR(order bills)", "order AND NOT bills", "^order",
    "(order", "order)", "-order", "{title}: order", "'; DROP TABLE words; --", "order\0bills", "%", "\\"])
def test_no_sign_of_the_query_language_comes_through(path, typed):
    find(path, typed)
    assert find(path, "order").rows != ()


def test_code_is_its_pieces_in_order(path):
    """The page that has the three words apart is found by the words alone."""
    whole = find(path, "oracle.chain.hours")
    assert whole.places == 1 and find(path, "oracle chain hours").places == 1
    row, = whole.rows
    assert [p.text for p in row.hits[0].pieces if p.found] == ["oracle.chain.hours"]


# -- the terms -----------------------------------------------------------------


def test_what_is_typed_becomes_terms():
    assert [(t.words, t.longer) for t in terms('One "two  three" a/b.py four')] == [
        (("one",), False), (("two", "three"), False), (("a", "b", "py"), False), (("four",), True)]
    assert terms("ab")[0].longer is False and terms("abc")[0].longer is True
    assert terms('"abc"')[0].longer is False
    assert [t.words for t in terms("„eins zwei“ «drei vier»")] == [("eins", "zwei"), ("drei", "vier")]


def test_a_very_long_query_is_cut():
    assert sum(len(t.words) for t in terms("word " * 100)) == search.MAX_WORDS
    assert sum(len(w) for t in terms("x" * 5000) for w in t.words) == search.MAX_TYPED


def test_words_are_told_apart_and_folded():
    assert [(w.start, w.end, w.folded) for w in words.tokens("Ü_b ß-É")] == [
        (0, 1, "u"), (2, 3, "b"), (4, 5, "ss"), (6, 7, "e")]
    assert words.key("pruefung") == words.key("prufung") == "prufung"
    assert [w.folded for w in words.tokens("Pru\u0308fung")] == ["prufung"]


# -- what a hit says -----------------------------------------------------------


def test_a_hit_says_its_place_its_heading_and_its_words(path):
    hit = find(path, "läuft").rows[0].hits[0]
    assert (hit.title, hit.heading, hit.place, hit.need, hit.part) == (
        "Prüfung der Rechnung", "Maße", "masse", None, 0)
    assert [(p.text, p.found) for p in hit.pieces] == [
        ("Die Prüfung ", False), ("läuft", True), (" auf der Straße.", False)]


def test_a_point_in_a_need_is_a_place_of_the_need(path):
    hit = find(path, "reminder").rows[0].hits[0]
    assert (hit.need, hit.place, hit.title) == ("DEC_ORDER", "DEC_ORDER", "The order")
    assert "".join(p.text for p in hit.pieces) == "a reminder after ten days, never sooner"


def test_what_only_a_title_or_a_heading_says_is_shown_from_there(path):
    def said(typed):
        return [(p.text, p.found) for p in find(path, typed).rows[0].hits[0].pieces]

    assert said("second point") == [("The ", False), ("second", True), (" ", False), ("point", True)]
    assert said("Rechnung") == [("Prüfung der ", False), ("Rechnung", True)]
    assert said("masse") == [("Maße", True)]


def test_long_words_are_cut_around_what_was_found(tmp_path):
    text = "before " * 200 + "needle" + " after" * 200
    index = Index(tmp_path / "s.sqlite")
    index.fill("a", "1", documents(tmp_path / "a", {"index": ("A", f"<p>{text}</p>")}))
    pieces = find(index.path, "needle").rows[0].hits[0].pieces
    said = "".join(p.text for p in pieces)
    assert len(said) < search.EXCERPT + 40 and said.startswith("…") and said.endswith("…")
    assert [p.text for p in pieces if p.found] == ["needle"]


def test_markup_in_a_text_stays_a_text(tmp_path):
    index = Index(tmp_path / "s.sqlite")
    index.fill("a", "1", documents(tmp_path / "a", {"index": ("A", "<p>&lt;b&gt;bold&lt;/b&gt;</p>")}))
    pieces = find(index.path, "bold").rows[0].hits[0].pieces
    assert [(p.text, p.found) for p in pieces] == [("<b>", False), ("bold", True), ("</b>", False)]


# -- the order, and books ------------------------------------------------------


def test_up_to_three_pages_of_a_book_are_a_row_each_and_more_are_one(path):
    found = find(path, "order")
    by = {row.project: row for row in found.rows}
    assert len(by["shop"].hits) == 5 and (by["shop"].places, by["shop"].pages) == (5, 5)
    assert [row.project for row in found.rows].count("website") == 1
    assert found.pages == sum(row.pages for row in found.rows)


def test_a_title_counts_more_than_a_heading_and_that_more_than_the_text(tmp_path):
    index = Index(tmp_path / "s.sqlite")
    index.fill("a", "1", documents(tmp_path / "a", {
        "text": ("One", "<p>stamp</p>"), "heading": ("Two", "<h2>stamp</h2><p>x</p>"),
        "title": ("A stamp here", "<p>x</p>")}))
    assert [page for _, page in pages(find(index.path, "stamp"))] == ["title", "heading", "text"]


def test_what_was_named_comes_first_even_out_of_a_book(path):
    row = find(path, "Shelf 3").rows[0]
    assert (row.project, len(row.hits), row.hits[0].page, row.hits[0].named) == ("shop", 1, "p3", True)


# -- where it is asked ---------------------------------------------------------


def test_one_project_and_one_page(path):
    assert {row.project for row in find(path, "order", project="shop").rows} == {"shop"}
    found = find(path, "bills", project="billing", page="design/order")
    assert [hit.need for row in found.rows for hit in row.hits] == ["DEC_ORDER"]
    assert find(path, "order", project="billing", page="hours").rows == ()


def test_in_one_page_each_place_is_a_row_in_the_pages_order(tmp_path):
    index = Index(tmp_path / "s.sqlite")
    body = "".join(f'<section id="h{n}"><h2>H{n}</h2><p>stamp {"stamp " * n}</p></section>' for n in range(6))
    index.fill("a", "1", documents(tmp_path / "a", {"index": ("A", body)}))
    found = find(index.path, "stamp", project="a", page="index")
    assert [row.hits[0].place for row in found.rows] == [f"h{n}" for n in range(6)]


# -- the index -----------------------------------------------------------------


def test_filling_again_replaces_a_projects_rows_and_no_others(tmp_path):
    index = Index(tmp_path / "s.sqlite")
    index.fill("a", "1", documents(tmp_path / "one", {"index": ("A", "<p>old stamp</p>")}))
    index.fill("b", "1", documents(tmp_path / "two", {"index": ("B", "<p>old stamp</p>")}))
    index.fill("a", "2", documents(tmp_path / "three", {"index": ("A", "<p>new stamp</p>")}))
    assert pages(find(index.path, "old")) == [("b", "index")]
    assert pages(find(index.path, "new")) == [("a", "index")]
    assert index.filled() == {"a": "2", "b": "1"}
    index.forget_all_but(["b"])
    assert find(index.path, "new").rows == () and index.filled() == {"b": "1"}
    with contextlib.closing(sqlite3.connect(index.path, isolation_level=None)) as opened:
        opened.execute("INSERT INTO words(words) VALUES('integrity-check')")
        assert opened.execute("SELECT count(*) FROM row").fetchone()[0] == 2


def test_a_fill_that_fails_leaves_the_rows_there(tmp_path, monkeypatch):
    index = Index(tmp_path / "s.sqlite")
    index.fill("a", "1", documents(tmp_path / "one", {"index": ("A", "<p>stamp</p>")}))
    other = documents(tmp_path / "two", {"index": ("A", "<p>x</p>"), "b": ("B", "<p>y</p>")})
    (other.folder / "pages" / "2.json").unlink()
    with pytest.raises(Exception, match="not here"):
        index.fill("a", "2", other)
    assert pages(find(index.path, "stamp")) == [("a", "index")] and index.filled() == {"a": "1"}


def test_an_index_of_another_shape_is_made_again(tmp_path):
    index = Index(tmp_path / "s.sqlite")
    index.fill("a", "1", documents(tmp_path / "one", {"index": ("A", "<p>stamp</p>")}))
    with contextlib.closing(sqlite3.connect(index.path, isolation_level=None)) as opened:
        opened.execute("PRAGMA user_version = 999")
    assert index.filled() == {}
    with pytest.raises(NotPossible) as refused:
        find(index.path, "stamp")
    assert refused.value.why == "no-index"
    index.fill("b", "1", documents(tmp_path / "two", {"index": ("B", "<p>stamp</p>")}))
    assert pages(find(index.path, "stamp")) == [("b", "index")]
    index.path.write_bytes(b"not a database at all" * 100)
    assert index.filled() == {}
    index.fill("b", "1", documents(tmp_path / "three", {"index": ("B", "<p>stamp</p>")}))
    assert index.filled() == {"b": "1"}


def test_the_index_is_the_users_alone(path):
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_an_index_that_is_not_there_yet(tmp_path):
    with pytest.raises(NotPossible) as refused:
        find(tmp_path / "none.sqlite", "x")
    assert refused.value.why == "no-index" and Index(tmp_path / "none.sqlite").filled() == {}
    assert not (tmp_path / "none.sqlite").exists()
    Index(tmp_path / "none.sqlite").forget_all_but([])


def test_a_python_without_the_module_says_so(path, monkeypatch):
    monkeypatch.setattr(index_module, "possible", lambda: False)
    with pytest.raises(NotPossible) as refused:
        find(path, "order")
    assert refused.value.why == "no-module"


def test_a_search_that_takes_too_long_is_ended(path):
    with pytest.raises(NotPossible) as refused:
        find(path, "order", seconds=-1)
    assert refused.value.why == "too-long"


def test_it_is_a_program_of_its_own(tmp_path):
    edition = documents(tmp_path / "one", {"index": ("A", "<p>stamp</p>")})
    path = tmp_path / "s.sqlite"
    assert index_module.main([str(edition.folder), str(path), "a", "c1"]) == 0
    assert Index(path).filled() == {"a": "c1"}


# -- what is read for an answer (DEC_ADR_050_I3) -------------------------------


@pytest.fixture(scope="module")
def many(tmp_path_factory):
    """Two books that say one word on far more pages than are shown, and one that says it on two."""
    folder = tmp_path_factory.mktemp("many")
    index = Index(folder / "search.sqlite")
    for name, count in (("one", 70), ("two", 60), ("few", 2)):
        pages = {f"p{n}": (f"Page {n}", f"<p>A ledger of {name}.</p>") for n in range(count)}
        index.fill(name, "c1", documents(folder / name, pages))
    return index.path


def test_the_words_around_are_read_for_the_rows_that_are_shown_and_no_other(many, monkeypatch):
    made, excerpt = [], search.excerpt
    monkeypatch.setattr(search, "excerpt", lambda *a: made.append(1) or excerpt(*a))
    found = find(many, "ledger")
    assert (found.pages, found.places) == (132, 132)
    assert {(row.project, row.pages, row.places, len(row.hits)) for row in found.rows} == {
        ("one", 70, 70, 50), ("two", 60, 60, 50), ("few", 1, 1, 1)}
    assert len(found.rows) == 4 and len(made) == 102


def test_a_long_page_reads_the_words_of_the_places_it_shows(tmp_path, monkeypatch):
    index = Index(tmp_path / "search.sqlite")
    index.fill("k", "c", documents(tmp_path / "e", {"index": ("Billing", "".join(
        f'<section id="s{n}"><h2>Part {n}</h2><p>A ledger.</p></section>' for n in range(70)))}))
    made, excerpt = [], search.excerpt
    monkeypatch.setattr(search, "excerpt", lambda *a: made.append(1) or excerpt(*a))
    found = find(index.path, "ledger", project="k", page="index")
    assert (found.pages, found.places, len(found.rows), len(made)) == (1, 70, 50, 50)
    assert [row.hits[0].place for row in found.rows] == [f"s{n}" for n in range(50)]


def test_of_more_pages_named_as_typed_than_are_shown_only_the_shown_are_read(tmp_path, monkeypatch):
    index = Index(tmp_path / "search.sqlite")
    index.fill("k", "c", documents(tmp_path / "e", {f"p{n}": ("Ledger", "<p>x</p>") for n in range(60)}))
    made, excerpt = [], search.excerpt
    monkeypatch.setattr(search, "excerpt", lambda *a: made.append(1) or excerpt(*a))
    found = find(index.path, "ledger")
    assert len(made) == len(found.rows) == 50
    assert all(row.hits[0].named for row in found.rows)
