"""Views asked of the needs (ADR-045 I23): what a decision changes, what shaped
a part. The needs are Billing's, made up here."""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from invariant.core.needs import NeedType
from invariant.core.needviews import LIMIT, SHAPES, Where, ask

TYPES = (NeedType("dec", "DEC_", "decision"), NeedType("comp", "COMP_", "element"),
         NeedType("svc", "SVC_", "element"), NeedType("bug", "BUG_", "bug"),
         NeedType("odd", "ODD_", None), NeedType("ui", "UI_", "ui"))


@dataclass(frozen=True)
class Need:
    """``core/needs.Need`` with the two fields I23 gives it."""

    id: str
    type: str = "comp"
    docname: str = "host"
    links: dict = field(default_factory=dict)
    title: str = ""
    section: str = ""
    lineno: int | None = None
    external: bool = False


def dec(id_, title="", *, of=(), to=(), page="record", **links):
    links = {name: tuple(ids) for name, ids in {"part_of": of, "affects": to, **links}.items() if ids}
    return Need(id_, "dec", page, links, title or id_)


PAGES = {"record": Where("One bill", "Decisions"), "store": Where("The store", "Design"),
         "host": Where("The host", "Design")}


@pytest.fixture
def needs():
    return [
        dec("DEC_1", "One bill"), dec("DEC_1_A", of=["DEC_1"], to=["COMP_A", "COMP_B"]),
        dec("DEC_1_B", of=["DEC_1"], to=["COMP_A"], shapes=["SVC_C"]),
        dec("DEC_1_B1", of=["DEC_1_B"], to=["COMP_A", "GONE", "ODD_1", "UI_1", "EXT_1"]),
        dec("DEC_2", "A store", to=["COMP_A"], page="second"),
        dec("DEC_3", "Nothing linked", page="third"),
        Need("COMP_A", title="Core", links={"uses": ("COMP_B", "COMP_Z")}),
        Need("COMP_B", title="Bills", section="Inner"),
        Need("SVC_C", "svc", "store", {}, "Store"), Need("COMP_Z", title="Far"),
        Need("EXT_1", external=True), Need("ODD_1", "odd"), Need("UI_1", "ui"),
        Need("BUG_1", "bug", "backlog", {"affects": ("COMP_A", "COMP_Z")}),
    ]


def test_what_a_decision_changes(needs):
    view = ask(needs, TYPES, "DEC_1", pages=PAGES)
    assert (view.question, view.title) == ("what-a-decision-changes", "What this decision changes")
    assert view.says == "The three parts this decision changes. Tap one."
    assert vars(view.subject) == {"id": "DEC_1", "title": "One bill", "shape": "decision",
                                  "page": "record", "place": "DEC_1"}
    assert [(g.id, g.title, g.tint) for g in view.groups] == [
        ("store", "The store", 1), ("host", "The host", 2)]
    assert [(p.id, p.title, p.group, p.weight, p.says) for p in view.parts] == [
        ("SVC_C", "Store", "store", 1, "1 of the 3 points in this decision touches it."),
        ("COMP_A", "Core", "host", 3, "3 of the 3 points in this decision touch it."),
        ("COMP_B", "Bills", "host", 1, "1 of the 3 points in this decision touches it.")]
    assert view.folded == () and view.more == 0


def test_the_parts_are_exactly_what_the_points_link_to(needs):
    """A link to nothing, to another role or to another project's is none, and
    an item's link says nothing about a decision."""
    view = ask(needs, TYPES, "DEC_1", pages=PAGES)
    linked = {t for n in needs if n.id.startswith("DEC_1") for ids in n.links.values() for t in ids}
    assert {p.id for p in view.parts} == linked & {"COMP_A", "COMP_B", "SVC_C", "COMP_Z"}


def test_a_decision_without_points_is_its_own_point(needs):
    view = ask(needs, TYPES, "DEC_2", pages=PAGES)
    assert view.says == "The one part this decision changes. Tap it."
    assert [p.says for p in view.parts] == ["This decision touches it."]


def test_what_stands_next_to_a_part_is_what_it_is_linked_with_in_the_view(needs):
    near = {p.id: p.near for p in ask(needs, TYPES, "DEC_1", pages=PAGES).parts}
    assert near == {"SVC_C": (), "COMP_A": ("COMP_B",), "COMP_B": ("COMP_A",)}


def test_what_shaped_a_part_is_a_box_a_record(needs):
    view = ask(needs, TYPES, "COMP_A", pages=PAGES)
    assert (view.question, view.title) == ("what-shaped-a-part", "What shaped this part")
    assert view.says == "The two decisions that shaped this part. Tap one."
    assert [(p.id, p.weight, p.says, p.shape) for p in view.parts] == [
        ("DEC_1", 3, "3 points of this decision are about it.", "decision"),
        ("DEC_2", 1, "This decision is about it.", "decision")]
    assert ask(needs, TYPES, "COMP_B").parts[0].says == "1 point of this decision is about it."


@pytest.mark.parametrize("subject", ["DEC_3", "COMP_Z", "BUG_1", "ODD_1", "UI_1", "NONE", "EXT_1"])
def test_where_nothing_is_linked_there_is_no_view(needs, subject):
    assert ask(needs, TYPES, subject, pages=PAGES) is None


def test_two_decisions_that_are_part_of_each_other_end():
    ring = [dec("DEC_A", of=["DEC_B"], to=["COMP_A"]), dec("DEC_B", of=["DEC_A"], to=["COMP_A"]),
            Need("COMP_A")]
    assert [p.weight for p in ask(ring, TYPES, "DEC_A").parts] == [2]
    assert len(ask(ring, TYPES, "COMP_A").parts) == 1


def test_parts_all_on_one_page_are_grouped_by_its_sections():
    needs = [dec("DEC_1", to=["COMP_A", "COMP_B", "COMP_C"]),
             Need("COMP_A", section="Outer", lineno=90), Need("COMP_B", section="Inner", lineno=5),
             Need("COMP_C", section="", lineno=95)]
    view = ask(needs, TYPES, "DEC_1", pages=PAGES)
    assert [(g.title, g.tint) for g in view.groups] == [("Inner", 1), ("Outer", 2), ("The host", 3)]
    assert [p.group for p in view.parts] == [g.id for g in view.groups]


def test_records_that_each_have_a_page_are_one_group_and_not_one_each():
    pages = {f"d{n}": Where(f"Record {n}", "Decisions") for n in range(5)}
    needs = [Need("COMP_A"), *(dec(f"DEC_{n}", to=["COMP_A"], page=f"d{n}") for n in range(5))]
    view = ask(needs, TYPES, "COMP_A", pages=pages)
    assert [g.title for g in view.groups] == ["Decisions"] and len(view.parts) == 5


def test_the_colours_go_round():
    needs = [dec("DEC_1", to=[f"COMP_{n}{m}" for n in range(5) for m in "ab"]),
             *(Need(f"COMP_{n}{m}", docname=f"p{n}") for n in range(5) for m in "ab")]
    assert [g.tint for g in ask(needs, TYPES, "DEC_1").groups] == [1, 2, 3, 1, 2]


def many(count, page):
    return [Need(f"COMP_{page}{n:02}", docname=page) for n in range(count)]


def test_more_than_forty_are_folded_into_their_groups_and_one_is_opened_alone():
    parts = [*many(29, "host"), *many(12, "store")]
    needs = [dec("DEC_1", to=[p.id for p in parts]), *parts]
    view = ask(needs, TYPES, "DEC_1", pages=PAGES)
    assert view.parts == () and view.says == "The 41 parts this decision changes. Tap a group."
    assert [(f.group, f.count, f.says) for f in view.folded] == [
        ("store", 12, "The store, 12"), ("host", 29, "The host, 29")]
    opened = ask(needs, TYPES, "DEC_1", group="host", pages=PAGES)
    assert len(opened.parts) == 29 and opened.folded == () and len(opened.groups) == 2
    assert opened.says == "The 29 parts of The host this decision changes. Tap one."
    assert ask(needs, TYPES, "DEC_1", group="nowhere", pages=PAGES) is None


def test_a_group_over_forty_draws_the_heaviest_and_lists_them_all():
    parts = many(LIMIT + 5, "host")
    needs = [dec("DEC_1"), dec("DEC_1_A", of=["DEC_1"], to=[p.id for p in parts]),
             dec("DEC_1_B", of=["DEC_1"], to=[parts[-1].id]), *parts]
    for group in (None, "host"):
        view = ask(needs, TYPES, "DEC_1", group=group, pages=PAGES)
        assert len(view.parts) == LIMIT + 5 and view.more == 5 and view.folded == ()
        assert [part.drawn for part in view.parts] == [True] * LIMIT + [False] * 5
        assert view.parts[0].id == parts[-1].id


def test_a_type_without_a_shape_is_a_plain_box():
    assert set(SHAPES.values()) == {"component", "decision", "requirement", "screen"}
    needs = [dec("DEC_1", to=["SVC_C"]), Need("SVC_C", "svc")]
    assert ask(needs, TYPES, "DEC_1").parts[0].shape == "component"
    assert ask(needs, (*TYPES[:2], TYPES[2]), "DEC_1").subject.shape == "decision"
