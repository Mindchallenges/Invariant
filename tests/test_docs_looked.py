"""The last look, and what is new since (ADR-045 I22)."""

from __future__ import annotations

import os
import stat
import threading

import pytest
from test_docs_search import documents

from invariant.oracle.documents import looked as looked_module
from invariant.oracle.documents.kept import Edition, Gone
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
    assert looked.news(now) == () and looked.looks()["rates"].when == 9.0


def test_a_look_is_of_one_page(looked, tmp_path):
    more = {"rates": ("Rates", "<p>x</p>")}
    looked.meet(edition(tmp_path, "one", "a", more=more.items()), 5.0)
    now = edition(tmp_path, "two", "b", more={"rates": ("Rates", "<p>y</p>")}.items())
    looked.saw(now, "index", 9.0)
    assert whats(looked, now) == [("rates", "changed")]
    assert [b.kind for b in looked.looks()["index"].marks] == ["heading", "paragraph"]
    assert "nowhere" not in looked.looks()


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
    assert {looked.looks()[page].when for page in pages} == {2.0}


def test_a_page_nobody_has_is_not_noted(looked, tmp_path):
    first = edition(tmp_path, "one", "a")
    looked.meet(first, 5.0)
    looked.saw(first, "nowhere", 6.0)
    assert "nowhere" not in looked.looks()


def test_the_last_look_is_the_users_alone_and_survives(looked, tmp_path):
    first = edition(tmp_path, "one", "a", need())
    looked.meet(first, 5.0)
    file = next((tmp_path / "home" / "web" / "looked").iterdir())
    assert stat.S_IMODE(file.stat().st_mode) == 0o600 and "billing-key" not in file.read_text()
    again = Looked(tmp_path / "home", "billing-key")
    assert again.looks()["index"].marks == first.marks("index")
    assert again.looks()["index"].stood == {"DEC_1": "proposed"}


@pytest.mark.parametrize("text", ["{", "[]", '{"format": 0}'])
def test_a_look_that_cannot_be_read_says_nothing_is_new(looked, tmp_path, text):
    first = edition(tmp_path, "one", "a")
    looked.meet(first, 5.0)
    file = next((tmp_path / "home" / "web" / "looked").iterdir())
    file.write_text(text, encoding="utf-8")
    assert looked.news(edition(tmp_path, "two", "b")) == ()
    looked.meet(first, 7.0)
    assert looked.looks()["index"].when == 7.0


# -- what is read again, and when (DEC_ADR_050_I3) -----------------------------


SOME = {f"p{n}": (f"P{n}", f"<p>as it was {n}</p>") for n in range(6)}


def changed(tmp_path, name="two", first="a", **pages):
    """Those pages with other words on each, and on those named the words given."""
    others = {page: (title, f"<p>{pages.get(page, 'now')}</p>") for page, (title, _) in SOME.items()}
    return edition(tmp_path, name, first, more=others.items())


@pytest.fixture
def counted(looked, tmp_path, monkeypatch):
    """What is read of files and compared, since it was last asked."""
    looked.meet(edition(tmp_path, "one", "a", more=SOME.items()), 5.0)
    done = {"looks": 0, "books": 0, "compared": []}
    read, load, compare = Looked._pages, Edition._load, looked_module.what_changed

    def compared(look, now, heads):
        done["compared"].append(look.marks[-1].mark)
        return compare(look, now, heads)

    monkeypatch.setattr(Looked, "_pages", lambda self: (done.__setitem__("looks", done["looks"] + 1), read(self))[1])
    monkeypatch.setattr(Edition, "_load", lambda self, name: (
        done.__setitem__("books", done["books"] + (name == "book.json")), load(self, name))[1])
    monkeypatch.setattr(looked_module, "what_changed", compared)

    def since():
        told = (done["looks"], done["books"], len(done["compared"]))
        done.update(looks=0, books=0, compared=[])
        return told
    return since


def test_the_last_looks_are_read_once_however_many_pages_changed(looked, tmp_path, counted):
    now = changed(tmp_path)
    counted()
    assert len(looked.news(now)) == 6
    looks, books, compared = counted()
    assert (looks, compared) == (1, 6) and books <= 2


def test_after_a_look_was_noted_no_other_page_is_compared_again(looked, tmp_path, counted):
    now = changed(tmp_path)
    before = looked.news(now)
    looked.saw(now, "p3", 9.0)
    counted()
    assert looked.news(now) == tuple(news for news in before if news.page != "p3")
    assert counted()[2] == 0


def test_a_page_somebody_looks_at_again_is_compared_with_that_look(looked, tmp_path, counted):
    looked.news(changed(tmp_path))
    looked.saw(changed(tmp_path, "three", p3="other"), "p3", 9.0)
    counted()
    assert ("p3", "changed") in whats(looked, changed(tmp_path, "four"))
    assert counted()[2] == 1


def test_a_landing_compares_only_the_pages_it_changed(looked, tmp_path, counted):
    looked.news(changed(tmp_path))
    counted()
    assert len(looked.news(changed(tmp_path, "three", p1="again", p2="again"))) == 6
    assert counted()[2] == 2


def test_another_place_on_a_page_with_the_same_words_is_looked_at_again(looked, tmp_path, counted):
    """A page's own mark is the same then, and which paragraph is told from which may not be."""
    def built(name, *order):
        body = "".join(f'<section id="{place}"><p>{words}</p></section>' for place, words in order)
        return edition(tmp_path, name, "a", more={"p0": ("P0", body)}.items())

    looked.saw(built("then", ("x", "one two"), ("y", "three")), "p0", 6.0)
    first = built("two", ("x", "three"), ("y", "one two"))
    other = built("three", ("y", "three"), ("x", "one two"))
    assert first.book().pages[1].mark == other.book().pages[1].mark
    looked.news(first)
    counted()
    looked.news(other)
    assert counted()[2] == 1


def test_a_need_that_is_called_otherwise_in_the_same_words_is_named_as_it_is_now(looked, tmp_path, counted):
    """Its marks are the same in both builds, since they are of all its words together."""
    def built(name, word, title):
        body, about = need(id_="DEC_2", word=word)
        return edition(tmp_path, name, "a", (body, {**about, "title": title}))

    first, other = built("two", "Design", "rule of bills"), built("three", "Design rule", "of bills")
    assert first.marks("index") == other.marks("index")
    assert ("index", "new design") in whats(looked, first)
    assert ("index", "new design rule") in whats(looked, other)


def test_what_is_kept_is_of_pages_that_are_new_to_the_user_alone(looked, tmp_path, counted):
    now = changed(tmp_path)
    looked.news(now)
    assert set(looked._said) == set(SOME)
    for page in SOME:
        looked.saw(now, page, 9.0)
    assert looked.news(now) == () and looked._said == {}


def test_noting_every_page_reads_the_table_of_contents_no_more_than_three_times(tmp_path, counted):
    first = edition(tmp_path, "new", "a", more=SOME.items())
    counted()
    Looked(tmp_path / "home", "another").meet(first, 1.0)
    assert counted()[1] <= 3


def test_an_edition_that_went_meanwhile_is_said_as_gone(tmp_path):
    first = edition(tmp_path, "one", "a", more=SOME.items())
    with pytest.raises(Gone):
        list(first.marks_texts(["p1", "nowhere"]))
    with pytest.raises(Gone):
        Edition.marks_in("{")


class TestTheStampOfTheLastLooks:
    @pytest.fixture
    def file(self, looked, tmp_path):
        looked.meet(edition(tmp_path, "one", "a"), 5.0)
        file = next((tmp_path / "home" / "web" / "looked").iterdir())
        os.utime(file, ns=(1, 1))
        return file

    def later(self, monkeypatch, by=looked_module.SETTLES_SECONDS + 1):
        now = looked_module.time.time()
        monkeypatch.setattr(looked_module.time, "time", lambda: now + by)

    def test_a_file_put_in_its_place_with_the_same_size_and_time_is_another(self, looked, file, monkeypatch):
        self.later(monkeypatch)
        before = looked.stamp
        beside = file.with_name("beside")
        beside.write_text(file.read_text().replace('"when":5.0', '"when":6.0'))
        os.utime(beside, ns=(1, 1))
        assert beside.stat().st_size == file.stat().st_size
        os.replace(beside, file)
        assert looked.stamp is not None and looked.stamp != before

    def test_one_that_was_written_just_now_has_none_yet(self, looked, file, monkeypatch):
        """A disk with a coarse clock would give the next one the same."""
        assert looked.stamp is None
        self.later(monkeypatch)
        assert looked.stamp is not None
        self.later(monkeypatch, -100)           # the clock was set back since
        assert looked.stamp is None

    def test_where_there_is_none(self, looked):
        assert looked.stamp is None


def test_many_who_ask_at_once_hear_the_same(looked, tmp_path):
    looked.meet(edition(tmp_path, "one", "a", more=SOME.items()), 5.0)
    now, said = changed(tmp_path), []
    threads = [threading.Thread(target=lambda: said.append(looked.news(now))) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(said) == 6 and set(said) == {said[0]} and len(said[0]) == 6

