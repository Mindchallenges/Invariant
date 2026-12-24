"""The last look, and what is new since (ADR-045 I22)."""

from __future__ import annotations

import stat
import threading

import pytest
from test_docs_search import documents

from invariant.oracle.documents.looked import Looked


def need(status="proposed", points="ab", id_="DEC_1", word="Decision"):
    items = "".join(f"<li>{p}</li>" for p in points)
    body = (f'<table class="need" id="{id_}"><tr class="need content"><td><p>Why.</p><ul>{items}</ul>'
            "</td></tr></table>")
    return body, {"id": id_, "type": "dec", "type_name": word, "title": "One bill", "status": status}


def edition(tmp_path, name, page, *needs, more=()):
    bodies = "".join(body for body, _ in needs)
    return documents(tmp_path / name, {"index": ("Billing", f"<p>{page}</p>{bodies}"), **dict(more)},
                     [("index", about) for _, about in needs])


@pytest.fixture
def looked(tmp_path):
    return Looked(tmp_path / "home", "billing-key")


def whats(looked, now):
    return [(n.page, n.what) for n in looked.news(now)]


def test_a_project_met_for_the_first_time_has_nothing_new(looked, tmp_path):
    first = edition(tmp_path, "one", "a", need())
    assert looked.news(first) == ()
    looked.meet(first, 5.0)
    assert looked.news(first) == ()
    looked.meet(edition(tmp_path, "two", "b", need()), 6.0)
    assert whats(looked, edition(tmp_path, "three", "b", need())) == [("index", "changed")]


@pytest.mark.parametrize(("needs", "what"), [
    ([need(), need(id_="DEC_2")], "new decision"),
    ([need(), need(id_="DEC_2", word="Design rule")], "new design rule"),
    ([need(status="accepted")], "decision accepted"),
    ([need(points="abc")], "1 point added"),
    ([need(points="abcd")], "2 points added"),
    ([need(points="aXc")], "changed"),
    ([need(points="a")], "changed"),
    ([need(status="accepted", points="abc")], "1 point added"),
    ([need(status="accepted"), need(id_="DEC_2")], "new decision"),
    ([], "changed"),
])
def test_the_kind_of_change_is_the_first_that_holds(looked, tmp_path, needs, what):
    looked.meet(edition(tmp_path, "one", "a", need()), 5.0)
    assert whats(looked, edition(tmp_path, "two", "a", *needs)) == [("index", what)]


def test_a_new_page_is_new_until_it_is_looked_at(looked, tmp_path):
    looked.meet(edition(tmp_path, "one", "a"), 5.0)
    now = edition(tmp_path, "two", "a", more={"rates": ("Rates", "<p>x</p>")}.items())
    news, = looked.news(now)
    assert (news.page, news.title, news.what) == ("rates", "Rates", "new page")
    looked.saw(now, "rates", 9.0)
    assert looked.news(now) == () and looked.last("rates").when == 9.0


def test_a_look_is_of_one_page(looked, tmp_path):
    more = {"rates": ("Rates", "<p>x</p>")}
    looked.meet(edition(tmp_path, "one", "a", more=more.items()), 5.0)
    now = edition(tmp_path, "two", "b", more={"rates": ("Rates", "<p>y</p>")}.items())
    looked.saw(now, "index", 9.0)
    assert whats(looked, now) == [("rates", "changed")]
    assert [b.kind for b in looked.last("index").marks] == ["heading", "paragraph"]
    assert looked.last("nowhere") is None


def test_what_changed_and_changed_back_is_not_new(looked, tmp_path):
    looked.meet(edition(tmp_path, "one", "a", need()), 5.0)
    assert looked.news(edition(tmp_path, "two", "a", need())) == ()


def test_the_newest_change_comes_first(looked, tmp_path):
    more = {"b": ("B", "<p>1</p>"), "c": ("C", "<p>1</p>")}
    looked.meet(edition(tmp_path, "one", "a", more=more.items()), 5.0)
    now = edition(tmp_path, "two", "A", more={n: (t, "<p>2</p>") for n, (t, _) in more.items()}.items())
    book = now.book()
    when = {"index": 10.0, "b": 30.0, "c": 20.0}
    dated = type(book)(book.title, book.front, tuple(
        type(leaf)(**{**vars(leaf), "changed": when[leaf.name]}) for leaf in book.pages))
    now.book = lambda: dated
    assert [(n.page, n.when) for n in looked.news(now)] == [("b", 30.0), ("c", 20.0), ("index", 10.0)]


def test_two_looks_at_once_are_both_kept(tmp_path):
    pages = {f"p{n}": (f"P{n}", "<p>x</p>") for n in range(8)}
    now = edition(tmp_path, "one", "a", more=pages.items())
    Looked(tmp_path / "home", "k").meet(now, 1.0)
    threads = [threading.Thread(target=Looked(tmp_path / "home", "k").saw, args=(now, page, 2.0))
               for page in pages]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    looked = Looked(tmp_path / "home", "k")
    assert {looked.last(page).when for page in pages} == {2.0}


def test_a_page_nobody_has_is_not_noted(looked, tmp_path):
    first = edition(tmp_path, "one", "a")
    looked.meet(first, 5.0)
    looked.saw(first, "nowhere", 6.0)
    assert looked.last("nowhere") is None


def test_the_last_look_is_the_users_alone_and_survives(looked, tmp_path):
    first = edition(tmp_path, "one", "a", need())
    looked.meet(first, 5.0)
    file = next((tmp_path / "home" / "web" / "looked").iterdir())
    assert stat.S_IMODE(file.stat().st_mode) == 0o600 and "billing-key" not in file.read_text()
    again = Looked(tmp_path / "home", "billing-key")
    assert again.last("index").marks == first.marks("index")
    assert again.last("index").stood == {"DEC_1": "proposed"}


@pytest.mark.parametrize("text", ["{", "[]", '{"format": 0}'])
def test_a_look_that_cannot_be_read_says_nothing_is_new(looked, tmp_path, text):
    first = edition(tmp_path, "one", "a")
    looked.meet(first, 5.0)
    file = next((tmp_path / "home" / "web" / "looked").iterdir())
    file.write_text(text, encoding="utf-8")
    assert looked.news(edition(tmp_path, "two", "b")) == ()
    looked.meet(first, 7.0)
    assert looked.last("index").when == 7.0
