"""Two builds of a page compared by their marks alone (ADR-045 I22)."""

from __future__ import annotations

import pytest

from invariant.oracle.documents import compare as compare_module
from invariant.oracle.documents.addresses import PageLinks, Site
from invariant.oracle.documents.compare import ORDERED, Change, compare
from invariant.oracle.documents.needs import NeedHead
from invariant.oracle.documents.pages import Mark, cut
from invariant.oracle.documents.tree import read


def head(status="accepted"):
    return NeedHead("DEC_1", "Decision", "dec", "One bill", status, {}, {})


def marks(markup, status="accepted"):
    known = {"DEC_1": head(status)}
    links = PageLinks(Site({"p": "p"}, {"DEC_1": "p"}, None, "_images", None), "p")
    return cut("p", "P", None, None, read(markup, links), read("", links), known)[2]


def told(old, new, **status):
    """Each change as its kind and the way to it, the old one where it is gone."""
    found = compare(marks(old, status.get("was", "accepted")), marks(new, status.get("now", "accepted")))
    return [(c.kind, c.at) if c.was is None or c.kind != "gone" else (c.kind, c.at, c.was)
            for c in found]


def need(points):
    items = "".join(f"<li><p>{p}</p></li>" for p in points)
    return (f'<table class="need" id="DEC_1"><tr class="need content"><td><p>Why.</p><ul>{items}</ul>'
            "</td></tr></table>")


def test_the_same_page_has_no_changes():
    page = "<h1>a</h1><p>b</p><p>b</p>" + need("xyz")
    assert told(page, page) == [] and compare((), ()) == ()


def test_one_new_point_in_a_decision_of_forty_is_the_one_marked():
    points = [f"point {n}" for n in range(40)]
    more = [*points[:7], "a new point", *points[7:]]
    assert told("<p>a</p>" + need(points), "<p>a</p>" + need(more)) == [("new", (1, 1, 7))]


def test_what_was_added_where_another_was_taken_away_is_new_and_not_changed():
    old = "<p>The bill is sent on the first of the month.</p><p>Rates are read once.</p>"
    new = "<p>Customers may pay by card or by transfer.</p><p>Rates are read once.</p>"
    assert told(old, new) == [("gone", (0,), (0,)), ("new", (0,))]


def test_what_changed_is_found_by_its_words_whatever_stands_around_it():
    """The first of two that are gone is not the one that was changed."""
    old = ("<p>The bill is sent on the first of the month.</p>"
           "<p>Rates are read from the table every morning.</p>")
    new = ("<p>Nobody is asked twice.</p><p>A reminder follows after ten days.</p>"
           "<p>Rates are read from the table every evening, before the bills.</p>")
    assert told(old, new) == [("gone", (0,), (0,)), ("new", (0,)), ("new", (1,)),
                              ("changed", (2,))]


def test_a_list_is_the_same_one_as_long_as_it_keeps_a_point():
    old = "<ul><li>first of the month</li><li>paid</li></ul>"
    new = ("<ul><li>paid</li><li>weekly letters</li><li>yearly statements</li>"
           "<li>customer numbers</li></ul>")
    assert {kind for kind, *_ in told(old, new)} == {"gone", "new"}
    assert all(len(at) == 2 for _, at, *_ in told(old, new))
    other = "<ul><li>weekly letters</li><li>yearly statements</li></ul>"
    assert told(old, other) == [("gone", (0,), (0,)), ("new", (0,))]


def test_among_many_alike_ones_each_is_paired_with_its_own():
    old = "".join(f"<p>Invoice number {n} is sent.</p>" for n in range(60))
    new = "".join(f"<p>Invoice number {n} is sent now.</p>" for n in range(60))
    assert told(old, new) == [("changed", (n,)) for n in range(60)]


def test_a_changed_and_a_missing_point():
    assert told(need("abcd"), need("aBcd")) == [("changed", (0, 1, 1))]
    assert told(need("abcd"), need("abd")) == [("gone", (0, 1, 2), (0, 1, 2))]
    assert told(need("abcd"), need("bcd")) == [("gone", (0, 1, 0), (0, 1, 0))]


def test_a_point_deep_in_a_list_is_found_at_its_depth():
    old, new = (f"<ul><li>a</li><li><p>b</p><ul><li>c</li><li>{x}</li></ul></li></ul>"
                for x in ("the bill is sent", "the bill is paid"))
    assert told(old, new) == [("changed", (0, 1, 1, 1))]


def test_how_a_need_stands_is_a_change_of_its_own():
    assert told(need("ab"), need("ab"), was="proposed") == [("changed", (0,))]
    assert told(need("ab"), need("abc"), was="proposed") == [("changed", (0,)), ("new", (0, 1, 2))]


def test_what_moved_is_not_new():
    assert told("<p>a</p>" + need("xy") + "<p>b</p>", need("xy") + "<p>b</p><p>a</p>") == []
    assert told("<p>a</p>" + need("xy"), need("xY") + "<p>a</p>") == [("changed", (0, 1, 1))]


def test_points_that_only_moved_are_no_change_and_the_first_points_of_a_need_are_new():
    assert told(need("abc"), need("cab")) == []
    bare = '<table class="need" id="DEC_1"><tr class="need content"><td></td></tr></table>'
    assert told(bare, need("a")) == [("new", (0, 0)), ("new", (0, 1))]


def test_a_paragraph_changes_as_a_whole_where_it_stands():
    assert told("<h1>a</h1><p>b</p><p>c</p>", "<h1>a</h1><p>B</p><p>c</p>") == [("changed", (1,))]
    assert told("<p>a</p><p>c</p>", "<p>a</p><p>b</p><p>c</p>") == [("new", (1,))]


def test_only_what_is_of_one_kind_is_the_same_thing_changed():
    assert told("<p>a</p><pre>send bill</pre><p>c</p>",
                "<p>a</p><p>send bill</p><pre>send bill now</pre><p>c</p>") == [
        ("new", (1,)), ("changed", (2,))]
    assert told("<p>a</p><p>b</p>", "<p>a</p><hr>") == [("gone", (1,), (1,)), ("new", (1,))]


def test_what_went_is_said_where_it_was_and_in_order():
    assert told("<p>a</p><p>b</p><p>c</p><p>d</p>", "<p>a</p><p>d</p>") == [
        ("gone", (1,), (1,)), ("gone", (1,), (2,))]
    assert told("<p>a</p>", "") == [("gone", (0,), (0,))]


def test_a_place_is_stronger_than_the_order():
    old = '<p id="x">one</p><p>two</p>'
    assert told(old, '<p>zero</p><p id="x">ONE</p><p>two</p>') == [("new", (0,)), ("changed", (1,))]
    assert told('<p id="x">one</p>', '<pre id="x">one</pre>') == [("changed", (0,))]


def test_an_item_that_became_a_list_of_its_own_is_marked_whole():
    assert told("<ul><li>a</li></ul>", "<ul><li><p>a</p><ul><li>b</li></ul></li></ul>") == [
        ("changed", (0, 0))]


def test_a_very_long_page_is_matched_by_its_marks_only():
    old = [Mark("paragraph", str(n), None, None, ()) for n in range(ORDERED + 1)]
    new = [*old[:5], Mark("paragraph", "x", None, None, ()), *old[6:]]
    assert compare(old, new) == (Change((5,), "gone", (5,)), Change((5,), "new", None))
    assert compare(old[:-1], new[:-1]) == (Change((5,), "changed", (5,)),)


def test_the_way_leads_through_the_new_page():
    old, new = "<p>a</p>" + need("ab"), "<p>0</p><p>a</p>" + need("aB")
    change = compare(marks(old), marks(new))[1]
    assert change == Change((2, 1, 1), "changed", (1, 1, 1))


def test_a_long_page_costs_its_length():
    """Every word in every node, and none as it was: the most there is to compare.
    Each node is held against a few others, whatever the page's length."""
    def page(count, more):
        return [Mark("paragraph", f"{n}{more}", None, None, (), "".join(
            f"{(n + k) % 50:03x}" for k in range(16))) for n in range(count)]
    seen = []

    def counting(old, new, _alike=compare_module._alike):
        seen.append(1)
        return _alike(old, new)

    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(compare_module, "_alike", counting)
        assert {c.kind for c in compare(page(3000, "a"), page(3000, "b"))} == {"changed"}
    assert len(seen) <= 3000 * 5
