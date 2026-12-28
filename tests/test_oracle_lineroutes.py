"""ADR-045 increment 5: the lines' routes, over recorded machines, and the
contributions that stand on them."""

from __future__ import annotations

import pytest
from test_oracle_reads import BILLING, NOW, billing, entry, row, start

from invariant.oracle import lineroutes, slots
from invariant.oracle.contract import lines as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import schema_of, to_json
from invariant.oracle.contract.shared import Action, Card, Opens
from invariant.oracle.routes import Call, Data, Refused, Router

OPENS = Action("question", "Answer", None, Opens("screen", "question", {"id": "a"}), None)

#: What adding a task is lent, for tests that add none.
LENT = lineroutes.Lent(desk=None, runs=None, signers=tuple, sign=None, command=("invariant",),
                       root_of={}.get, fresh=lambda: None)


def _card(reads):
    return [Card(f"{BILLING}|x", "question", BILLING, "Billing", 0, "Billing asks: which?", None,
                 None, OPENS, None, "s1", ())]


def _ask(machine, path, **query):
    features = [slots.Contribution("oracle-questions", cards=_card,
                                   actions=lambda subject, reads: [OPENS],
                                   screens=("question",))]
    features.append(lineroutes.contribution(machine.read, lambda: features, LENT))
    router = Router([features[-1].routes])
    endpoint, parts = router.find("GET", path)
    answer = endpoint.answer(Call(None, parts, query, None, b"", lambda: NOW))
    if isinstance(answer, Data):
        check(to_json(answer.value), schema_of(endpoint.route.answer))
    return answer


@pytest.fixture
def machine():
    ended = [entry(f"Q{n}", state="done") for n in range(1, 13)]
    return billing([*ended, entry("Q13", state="started", session="s1"), entry("Q14")],
                   [start("Q13")], [row()])


def test_the_first_screen_has_every_features_cards_and_each_line(machine):
    front = _ask(machine, "/lines").value
    assert [card.says for card in front.waits] == ["Billing asks: which?"]
    assert front.nothing is None and [line.name for line in front.lines] == ["Billing"]


def test_the_cards_are_made_once_a_read_for_every_screen_that_has_them(machine):
    """Some ask a conversation or a file what they say, so no tap may wait for them (DEC_ADR_050_D1)."""
    asked = []

    def cards(reads):
        asked.append(reads)
        return _card(reads)

    reads, kept = machine.read(), {}

    def once(make):
        return lambda: kept[make] if make in kept else kept.setdefault(make, make(reads))

    features = [slots.Contribution("oracle-questions", cards=cards, screens=("question",))]
    features.append(lineroutes.contribution(lambda: reads, lambda: features, LENT, once=once))
    router = Router([features[-1].routes])

    def ask(path, **query):
        endpoint, parts = router.find("GET", path)
        return endpoint.answer(Call(None, parts, query, None, b"", lambda: NOW)).value

    front = ask("/lines")
    assert ask("/lines") is front and ask("/line", project=BILLING).waits == front.waits
    assert asked == [reads]


def test_one_project_and_more_of_its_line(machine):
    found = _ask(machine, "/line", project=BILLING).value
    assert found.line.project == BILLING and len(found.line.past) == 12
    front = _ask(machine, "/lines").value.lines[0]
    more = _ask(machine, "/stops", project=BILLING, side="past", **{"from": front.earlier.at})
    assert isinstance(more.value, contract.Stops) and len(more.value.stops) == 4


def test_a_stop_with_what_the_other_features_add(machine):
    sheet = _ask(machine, "/stop", key=f"{BILLING}|stop:Q13").value
    assert "question" in [action.id for action in sheet.actions]


def test_the_weeks_budget(machine):
    machine.chains["usage"].update(weekly=62.0, cap=80.0, read_at=NOW)
    found = _ask(machine, "/budget").value
    assert (found.stands, found.share, found.stops) == ("normal", "62 %", "80 %")


@pytest.mark.parametrize(("path", "query", "status"), [
    ("/line", {}, 404), ("/line", {"project": "/gone"}, 404),
    ("/stops", {"project": BILLING, "side": "up", "from": "x"}, 400),
    ("/stops", {"project": "/gone", "side": "past", "from": "x"}, 404),
    ("/stops", {"project": BILLING, "side": "next", "from": "x"}, 409),
    ("/stop", {"key": f"{BILLING}|stop:Q99"}, 404), ("/stop", {}, 404)])
def test_what_is_not_there_is_one_sentence(machine, path, query, status):
    answer = _ask(machine, path, **query)
    assert isinstance(answer, Refused) and answer.status == status
    assert answer.sentence.endswith(".")


def test_every_route_of_the_contract_is_there_and_never_fewer(machine):
    """What adding a task needs is asked for: a wiring that forgets it does not start."""
    here = {e.route.path for e in lineroutes.group(machine.read, tuple, LENT).endpoints}
    assert here == {route.path for route in contract.FEATURE.routes}
    whole = lineroutes.contribution(machine.read, tuple, LENT)
    assert {e.route.path for e in whole.routes.endpoints} == here
    for made in (lineroutes.group, lineroutes.contribution):
        with pytest.raises(TypeError):
            made(machine.read, tuple)
