"""What is suggested, in the app (BUG_287, DEC_ADR_045_B287): one row a project with the
count, the list behind it, and each suggestion with its whole text and everything that
can be done with it.

The machines are recorded small, as ``test_oracle_lines`` builds its own; what a tap does
to a real line is in ``test_oracle_sheet_actions``, and from the list to the end here.
"""

from __future__ import annotations

from http import HTTPStatus
from unittest.mock import MagicMock

import pytest
from fresh_reader import FreshReader
from test_adr_027_inc3 import (  # noqa: F401 - a fixture used by name
    _file,
    project,
)
from test_oracle_lines import front, sheet, stops
from test_oracle_reads import (
    BILLING,
    DAY,
    NOW,
    Machine,
    billing,
    entry,
    iso,
    offer,
    row,
    start,
    state,
)
from test_oracle_sheet_actions import NOW as THEN
from test_oracle_sheet_actions import Mac
from test_oracle_web_actions import PHONE

from invariant.core.plainwords import plain
from invariant.oracle import (
    chainview,
    deedwords,
    lineroutes,
    linescreens,
    linewords,
    stepwords,
    stopkinds,
    stopsheet,
)
from invariant.oracle.chain import ChainSettings
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import schema_of, to_json
from invariant.oracle.contract.lines import Suggestions
from invariant.oracle.contract.shared import Opens
from invariant.oracle.reads import Item
from invariant.oracle.routes import Call, Data, Refused

TEXT = "Send one letter. · Done when each customer got one."
OFF = {"until": "2026-12-23"}
OPEN = {"until": None}


def suggested(entry_id, ref="BUG_1", **more) -> dict:
    return entry(entry_id, ref=ref, mode="propose", added_by="backlog", **more)


def since(entry_id, days=None) -> dict:
    return {"source": "queue", "entry": entry_id, "ref": "x", "title": None, "mode": "propose",
            "since": iso(NOW - days * DAY) if days is not None else None}


def listed(machine: Machine, key: str = BILLING) -> Suggestions:
    found = linescreens.suggestions(machine.read(), key)
    check(to_json(found), schema_of(Suggestions))
    return found


# -- the first screen ------------------------------------------------------------------------


def test_one_row_a_project_with_the_count_opens_the_list():
    machine = billing([suggested("Q1"), suggested("Q2"), entry("Q3")],
                      proposals=[since("Q1", 3), since("Q2", 11)])
    found = front(machine)
    (one,) = found.suggested
    assert (one.project, one.name, one.tint, one.says, one.under) == (
        BILLING, "Billing", 0, "2 suggestions",
        "None starts unless you take it. The oldest is from 5 December.")
    assert one.opens == Opens("screen", "suggestions", {"project": BILLING})
    # It is no call, and nothing is asked: it is counted nowhere among them.
    assert (found.waits, found.nothing) == ((), "No calls for you.")
    assert linescreens.project(machine.read(), BILLING, ()).suggested == one


@pytest.mark.parametrize("days, under", [
    (11, "It never starts unless you take it. It is from 5 December."),
    (None, "It never starts unless you take it.")])
def test_of_one_alone_and_of_one_nobody_knows_a_day_of(days, under):
    (one,) = front(billing([suggested("Q1")], proposals=[since("Q1", days)])).suggested
    assert (one.says, one.under) == ("1 suggestion", under)


def test_one_that_waits_is_counted_like_the_others():
    """It was drawn as a task that waits, so it was in neither the count nor the list."""
    machine = billing([suggested("Q1"), suggested("Q2", unmet=[("Q1", "pending")]),
                       suggested("Q3", unmet=[("IDEA_9", "never")]), entry("Q4", unmet=[("Q1", "pending")])])
    assert front(machine).suggested[0].says == "3 suggestions"
    assert [kind for kind, _ in stops(machine).values()] == ["offer", "offer", "offer", "waits"]
    assert front(machine).waits == ()


def test_a_circle_of_suggestions_cuts_nothing_off():
    loop = {"loops": [{"entries": ["Q1", "Q2"]}]}
    both = [suggested("Q1", unmet=[("Q2", "pending")]), suggested("Q2", unmet=[("Q1", "pending")])]
    assert front(billing(both, **loop)).waits == ()
    both[1] |= {"mode": None}
    assert [card.kind for card in front(billing(both, **loop)).waits] == ["loop"]


@pytest.mark.parametrize("off, rows, counts", [
    ([None, OFF], ["1 suggestion"], ["1 suggestion put off, nothing is asked"]),
    ([OPEN, OFF], [], ["2 suggestions put off, nothing is asked"])])
def test_those_put_off_are_counted_by_themselves(off, rows, counts):
    machine = billing([suggested(f"Q{n}", put_off=one) for n, one in enumerate(off)])
    found = front(machine)
    assert [one.says for one in found.suggested] == rows
    assert [(c.says, c.opens) for c in found.counts] == [
        (says, Opens("screen", "suggestions", {"project": BILLING})) for says in counts]
    # Nor in the head of its line.
    assert found.lines[0].totals == ("1 suggestion" if rows else "")


def test_of_several_projects_each_says_whose_they_are():
    machine = Machine(state([suggested("Q1", put_off=OFF)]),
                      state([suggested("Q1", put_off=OPEN)], key="/w", name="Website"))
    assert [c.says for c in front(machine).counts] == [
        "Billing: 1 suggestion put off, nothing is asked", "Website: 1 suggestion put off, nothing is asked"]


# -- the list --------------------------------------------------------------------------------


def test_the_list_the_longest_wait_first_and_those_put_off_by_themselves():
    machine = billing([
        entry("Q1", ref="BUG_9", state="done", session="s1"),
        suggested("Q2", ref="IDEA_2", awaited=["Q3", "Q9"], behind=["Q3", "Q4"]) | {"added_by": "s1"},
        suggested("Q3"), suggested("Q4", ref="IDEA_3") | {"added_by": "s9"},
        suggested("Q5", put_off=OPEN), suggested("Q6", put_off=OFF),
        suggested("Q7", put_off={"until": "2026-12-17"})],
        proposals=[since("Q2", 7), since("Q3", 11), since("Q4")])
    found = listed(machine)
    assert (found.title, found.says) == (
        "3 suggestions", ("Nothing is asked of you. None of them starts unless you take it, and nothing "
                          "happens if you leave them."))
    assert [(one.key.partition("|stop:")[2], one.title, one.under) for one in found.rows] == [
        ("Q3", "Import the invoices", "Suggested by the backlog, 5 December."),
        ("Q2", "Send the reminders", "Suggested by “Round the sums”, 9 December. 3 others wait for it."),
        ("Q4", "Print the letters", "Suggested by another task.")]
    assert found.away == "3 put off"
    assert [(one.key.partition("|stop:")[2], one.under) for one in found.put_off] == [
        ("Q7", "Comes back tomorrow, 17 December."), ("Q6", "Comes back on 23 December."),
        ("Q5", "Stays here until you look for it.")]


@pytest.mark.parametrize("entries, title, says", [
    ([suggested("Q1")], "1 suggestion",
     "Nothing is asked of you. It never starts unless you take it, and nothing happens if you leave it."),
    ([suggested("Q1", put_off=OPEN)], "No suggestions", "Nothing is asked of you. All of them are put off."),
    ([], "No suggestions", "Nothing is asked of you. Nothing is suggested here now.")])
def test_its_first_line_says_that_nothing_is_asked(entries, title, says):
    found = listed(billing(entries))
    assert (found.title, found.says) == (title, says)


def test_every_title_is_whole_in_the_list_and_on_the_sheet():
    """On a line it is cut at its length; here nothing is."""
    long = "Keep the tax rates in one table that every report reads, and say in each which day its rates are from"
    machine = billing([suggested("Q1", ref=long, awaited=["Q2"], behind=["Q2"]), suggested("Q2", ref=f"{long} too")],
                      offered=[offer("dismiss", "Q1"), offer("dismiss_all", "Q1")])
    assert [one.title for one in listed(machine).rows] == [long, f"{long} too"]
    shown = sheet(machine, "Q1")
    assert (shown.title, shown.suggestion.names, shown.suggestion.dismissing.names) == (
        long, (f"{long} too",), (f"{long} too",))
    assert machine.project().tasks[0].title.endswith("…")


def test_the_route_answers_for_a_project_that_is_there():
    machine = billing([suggested("Q1")])
    routes = {e.route.path: e for e in lineroutes.group(machine.read, tuple, MagicMock()).endpoints}

    def ask(key):
        return routes["/suggestions"].answer(Call(PHONE, {}, {"project": key}, None, b"", lambda: NOW))

    assert isinstance(ask(BILLING), Data) and ask(BILLING).value.title == "1 suggestion"
    gone = ask("/elsewhere")
    assert isinstance(gone, Refused) and gone.status == HTTPStatus.NOT_FOUND
    unread = Machine(state([]), unread={BILLING: {"error": "x"}})
    found = listed(unread)
    assert (found.title, found.says) == ("Suggestions", "It cannot be read on the Mac now.")


# -- one of them, opened -----------------------------------------------------------------------


OFFERED = [offer(name, "Q1") for name in (
    "dismiss", "start", "accept", "put_off_week", "put_off_open", "put_off_tomorrow", "put_off_month",
    "move_down", "remove")]


def test_what_can_be_done_with_one_in_its_order():
    shown = sheet(billing([suggested("Q1", brief=TEXT)], proposals=[since("Q1", 11)], offered=OFFERED), "Q1")
    assert [(a.id, a.words) for a in shown.actions] == [
        ("accept", "Put it on the line"), ("start", "Start it now"), ("dismiss", "Dismiss")]
    one = shown.suggestion
    assert (one.text, one.by, one.waiting, one.names, one.dismissing) == (
        "Send one letter.\nDone when each customer got one.", "Suggested by the backlog on 5 December.",
        None, (), None)
    assert [(at.words, at.day, at.confirm) for at in one.later] == [
        ("Tomorrow", "17 December", f"{BILLING}|chain:put_off_tomorrow:Q1"),
        ("In a week", "23 December", f"{BILLING}|chain:put_off_week:Q1"),
        ("In a month", "16 January", f"{BILLING}|chain:put_off_month:Q1"),
        ("Until I look for it", None, f"{BILLING}|chain:put_off_open:Q1")]
    assert (shown.stands, shown.means) == ("A suggestion: your yes starts it.", ())


@pytest.mark.parametrize("off, says", [
    (OFF, "Suggested by the backlog. You put it off. It comes back on 23 December."),
    (OPEN, "Suggested by the backlog. You put it off until you look for it.")])
def test_one_put_off_can_be_brought_back(off, says):
    machine = billing([suggested("Q1", put_off=off)], offered=[offer("bring_back", "Q1"), offer("accept", "Q1")])
    shown = sheet(machine, "Q1")
    assert [(a.id, a.words) for a in shown.actions] == [
        ("accept", "Put it on the line"), ("bring_back", "Bring it back")]
    assert (shown.suggestion.by, shown.suggestion.later) == (says, ())


def test_without_words_of_its_own_it_has_its_items_text():
    """As it reads, without the marks of the document it is from."""
    items = {"IDEA_2": Item("Send the reminders", "open", (), (
        "**Why:** two letters go out, see :need:`BUG_9 <BUG_9>` and :need:`IDEA_3`.\n\nIn ``send.py``."))}
    machine = billing([suggested("Q1", ref="IDEA_2"), suggested("Q2", ref="x")])
    reader = FreshReader(lambda: machine.document, lambda document, only=None: machine.chains,
                         ended=lambda key: {}, items=lambda root: items, clock=lambda: NOW)
    machine.read = reader.read
    assert sheet(machine, "Q1").suggestion.text == (
        "Why: two letters go out, see BUG_9 and IDEA_3.\n\nIn send.py.")
    assert sheet(machine, "Q2").suggestion.text == "Nothing more than its title was written down."


def test_only_a_suggestion_has_one():
    assert sheet(billing([entry("Q1")]), "Q1").suggestion is None


@pytest.mark.parametrize("more, says", [
    ({"unmet": [("Q2", "pending")]}, (
        "It waits for “Import the invoices”.", "On the line it starts after that.",
        "“Start it now” does not wait for it.")),
    ({"unmet": [("Q3", "never")]}, (
        "It waits for “Import the invoices”, which failed.", "On the line it would be cut off until you decide.",
        "“Start it now” does not wait for it."))])
def test_what_it_waits_for_is_said_and_it_is_decided_on_all_the_same(more, says):
    machine = billing([suggested("Q1", **more), entry("Q2"), entry("Q3", state="failed")], offered=OFFERED)
    shown = sheet(machine, "Q1")
    assert (shown.kind, shown.means) == ("offer", says)
    assert [a.id for a in shown.actions] == ["accept", "start", "dismiss"]


def test_one_in_a_circle_says_so():
    machine = billing([suggested("Q1", unmet=[("Q2", "pending")]), entry("Q2", unmet=[("Q1", "pending")])],
                      loops=[{"entries": ["Q1", "Q2"]}])
    assert sheet(machine, "Q1").means == (
        "It and 1 other wait for each other in a circle.", "On the line they would be cut off until you decide.")


def test_what_cannot_be_done_is_said():
    running = billing([entry("Q9", state="started", session="s1"), suggested("Q1")], [start("Q9")], [row()])
    assert sheet(running, "Q1").means == (stopkinds.NOT_NOW,)
    straight = billing(proposals=[{"source": "backlog", "entry": None, "ref": "IDEA_3", "title": None, "since": None}])
    shown = sheet(straight, "item:IDEA_3")
    assert (shown.means, shown.suggestion.later) == ((stopkinds.STRAIGHT,), ())
    # The project's own setting offers it: it is on the line already.
    for off, by, says in ((None, "user", 1), (OFF, "user", 2), (OFF, "backlog", 2)):
        held = billing([entry("Q1", put_off=off, added_by=by)], proposals=[since("Q1") | {"mode": None}])
        shown = sheet(held, "Q1")
        assert shown.means == (
            "It is on the line already, and Billing starts nothing of this kind without your yes.",
            stopkinds.HOLDS_BACKLOG if by == "backlog" else stopkinds.HOLDS_LINE)[:says]
        assert shown.suggestion.by.startswith("Put on the line by ")
        assert all(map(plain, shown.means))


# -- others wait for it --------------------------------------------------------------------------


def waited(behind, awaited, **more) -> Machine:
    """Q1 with suggestions and tasks after it, the ids of those ``behind`` it and ``awaited``."""
    return billing([suggested("Q1", ref="IDEA_2", awaited=awaited, behind=behind), suggested("Q2"),
                    suggested("Q3", ref="IDEA_3", **more), entry("Q4", ref="BUG_9")],
                   offered=[offer("dismiss", "Q1"), offer("dismiss_all", "Q1")])


@pytest.mark.parametrize("behind, awaited, says, names", [
    (["Q2"], ["Q2"], "1 other suggestion waits for it:", 1),
    (["Q2", "Q3"], ["Q2"], "2 other suggestions wait for it:", 2),
    ([], ["Q4"], "One task on the line waits for it:", 1),
    (["Q2", "Q3"], ["Q2", "Q3", "Q4"], "3 others wait for it, one of them on the line:", 3)])
def test_who_waits_for_it_is_named(behind, awaited, says, names):
    one = sheet(waited(behind, awaited), "Q1").suggestion
    assert (one.waiting, len(one.names)) == (says, names)


def test_dismissing_asks_what_becomes_of_the_others():
    shown = sheet(waited(["Q2", "Q3"], ["Q2", "Q4"]), "Q1")
    # The question stands in the button's place.
    assert "dismiss" not in [a.id for a in shown.actions]
    asks = shown.suggestion.dismissing
    assert asks.says == ("“Send the reminders” is dismissed. 2 other suggestions wait for it, or for one "
                         "that does:")
    assert asks.names == ("Import the invoices", "Print the letters")
    assert [(a.id, a.words, a.confirm) for a in (asks.all, asks.one)] == [
        ("dismiss_all", "Dismiss all 3", f"{BILLING}|chain:dismiss_all:Q1"),
        ("dismiss", "Dismiss only this one", f"{BILLING}|chain:dismiss:Q1")]
    assert asks.then == (
        "If you dismiss only this one, the others wait for it no longer and stay suggestions. “Round the sums” "
        "is already on the line, so it is never dismissed here: it only stops waiting.")


def test_of_two_it_says_both():
    asks = sheet(waited(["Q2"], ["Q2"]), "Q1").suggestion.dismissing
    assert (asks.says, asks.all.words, asks.then) == (
        "“Send the reminders” is dismissed. 1 other suggestion waits for it:", "Dismiss both",
        ("If you dismiss only this one, the other waits for it no longer and stays a suggestion. A task that is "
         "already on the line is never dismissed here: it only stops waiting."))


def test_where_only_a_task_on_the_line_waits_there_is_nothing_to_choose():
    shown = sheet(waited([], ["Q4"]), "Q1")
    assert shown.suggestion.dismissing is None
    assert [a.id for a in shown.actions] == ["dismiss"]


# -- a real line: from the list to what became of it ----------------------------------------------


@pytest.fixture
def mac(project, tmp_path):  # noqa: F811
    """Q1 is suggested, Q2 waits for it and Q3 for Q2; Q4 is on the line and waits for Q1."""
    mac = Mac(project, tmp_path / "home")
    for ref, more in (("a", {"brief": TEXT, "mode": "propose"}), ("b", {"mode": "propose", "waits_on": ["Q1"]}),
                      ("c", {"mode": "propose", "waits_on": ["Q2"]}), ("d", {"waits_on": ["Q1"]})):
        mac.domain.add(ref, **more)
    mac.ledger()
    return mac


def reads(mac, now=THEN):
    return FreshReader(mac.document, mac.reader.read, ended=lambda _: {}, titles=lambda _: {},
                       clock=lambda: now).read()


def opened(mac, entry_id):
    (one,) = reads(mac).projects
    return stopsheet.sheet(reads(mac), f"{one.key}|stop:{entry_id}", lambda subject: ())


def tapped(mac, key) -> tuple[dict, str]:
    """What is asked first, and what is said once it is done."""
    asked = mac.remote.confirm(PHONE, key, "", stepwords.WORDING).body
    job = mac.remote.act(PHONE, key, asked["nonce"], stepwords.WORDING).body["job"]
    assert job["ok"] is True, job["output"]
    return asked["words"], job["words"]["line"]


def titles(found) -> tuple[list[str], list[str]]:
    return [one.title for one in found.rows], [one.title for one in found.put_off]


def there(mac, now=THEN) -> tuple[list[str], list[str]]:
    now_read = reads(mac, now)
    return titles(linescreens.suggestions(now_read, now_read.projects[0].key))


@pytest.mark.parametrize("n, sentence, done", [
    (0, "It stays a suggestion. It is not counted until tomorrow, {day}, and nobody reminds you then.",
     "It is put off. It comes back on {day}."),
    (3, "It stays a suggestion. It is not counted any more, until you bring it back or take it.",
     "It is put off until you look for it.")])
def test_putting_one_off_and_bringing_it_back(mac, n, sentence, done):
    later = opened(mac, "Q1").suggestion.later[n]
    words, line = tapped(mac, later.confirm)
    assert (words["title"], words["button"]) == ("Put “a” off?", "Put it off")
    assert (words["sentence"], line) == (sentence.format(day=later.day), done.format(day=later.day))
    assert there(mac) == (["b", "c"], ["a"])
    back = next(a for a in opened(mac, "Q1").actions if a.id == "bring_back")
    words, line = tapped(mac, back.confirm)
    assert (words["title"], line) == ("Bring “a” back?", "It is counted again.")
    assert there(mac) == (["a", "b", "c"], [])


def test_on_its_day_it_is_counted_again_and_nothing_had_to_run(mac):
    tapped(mac, opened(mac, "Q1").suggestion.later[0].confirm)
    assert there(mac)[1] == ["a"]
    mac.reader.clock = lambda: THEN + DAY
    assert there(mac, THEN + DAY) == (["a", "b", "c"], [])


def test_dismissing_all_of_them(mac):
    asks = opened(mac, "Q1").suggestion.dismissing
    words, line = tapped(mac, asks.all.confirm)
    assert (words["title"], line) == ("Dismiss “a” and those that wait for it?", "3 suggestions are dismissed.")
    assert words["sentence"] == (
        "These 3 suggestions go, and they are never started. What came from the backlog stays there. A task on "
        "the line that waits for one of them only stops waiting.")
    assert [(e.id, e.waits_on) for e in mac.domain.list().entries] == [("Q4", None)]


def test_dismissing_only_this_one(mac):
    asks = opened(mac, "Q1").suggestion.dismissing
    words, line = tapped(mac, asks.one.confirm)
    assert line == "It is dismissed."
    assert words["sentence"] == "It goes from the list. What waits for it waits for it no longer, and stays."
    assert [(e.id, e.waits_on) for e in mac.domain.list().entries] == [("Q2", None), ("Q3", ["Q2"]), ("Q4", None)]


def _names(state=None, **more):
    """Another entry of the item, or one that serves it."""
    def also(mac, item):
        entry = mac.domain.add(item if more.get("serves") is None else "another part", **(
            {**more, "serves": item} if more.get("serves") else more))
        if state == "failed":
            mac.domain.fail(entry.id, "x")
        elif state is not None:
            mac.domain.mark(entry.id, state)
    return also


def _drops(mac, item):
    mac.domain.items.transition(item, "dropped", reason="no")


def _dismisses(mac, item):
    mac.domain.dismiss([mac.domain.add(item, mode="propose").id])


START, OFFERED_THEN = " may start by itself now.", " may be suggested now."


@pytest.mark.parametrize("backlog, also, says, alone", [
    ("auto", None, START, False), ("propose", None, OFFERED_THEN, False),
    # It starts nothing, and what the mirror does with it is not known: neither is claimed.
    ("off", None, None, False),
    # Something else holds it, or it is not to be done: nothing changes for it.
    ("auto", _names("failed"), None, True), ("auto", _names("started", serves=True), None, True),
    ("auto", _names(mode="propose", serves=True), None, True), ("auto", _drops, None, True), ("auto", _dismisses, None, True),
    # What is over holds nothing.
    ("auto", _names("done", serves=True), START, False)])
def test_what_becomes_of_the_work_it_was_a_part_of(mac, monkeypatch, backlog, also, says, alone):
    item = _file(mac.root, "Send the reminders")
    part = mac.domain.add("one part of it", mode="propose", serves=item)
    if also is not None:
        also(mac, item)
    mac.reader.settings = lambda root: ChainSettings(backlog=backlog)
    key = next(a.confirm for a in opened(mac, part.id).actions if a.id == "dismiss")
    said = mac.remote.confirm(PHONE, key, "", stepwords.WORDING).body["words"]["sentence"]
    assert said.startswith("It goes from the list, and nothing else changes. Its item" if alone
                           else "It goes from the list. Its item")
    assert said.endswith(f"The work it was a part of{says}" if says else "in the backlog stays there.")
    old = mac.remote.confirm(PHONE, key).body["words"]["sentence"]
    assert ("The work item it serves may" in old) is bool(says)


def test_of_several_dismissed_the_work_of_one_of_them_is_said_too(mac):
    item = _file(mac.root, "Send the reminders")
    mac.domain.link("Q3", item)
    key = opened(mac, "Q1").suggestion.dismissing.all.confirm
    said = lambda: mac.remote.confirm(PHONE, key, "", stepwords.WORDING).body["words"]["sentence"]
    assert said().endswith("only stops waiting. Work that one of them was a part of may start by itself now.")
    mac.domain.link("Q2", item)     # both go, so neither holds it for the other
    assert said().endswith("may start by itself now.")
    mac.domain.add(item)
    assert said().endswith("only stops waiting.")


def test_what_the_projects_setting_offers_makes_room_for_the_next(mac):
    mac.domain.add("e")
    mac.ledger(proposed={"queue:Q5": {"since": "2026-12-05T10:00:00+00:00"}})
    key = next(a.confirm for a in opened(mac, "Q5").actions if a.id == "dismiss")
    assert mac.remote.confirm(PHONE, key, "", stepwords.WORDING).body["words"]["sentence"] == (
        "It goes from the list. The next task may be suggested in its place.")


def test_the_settings_are_read_only_where_a_part_of_an_item_is_suggested(mac):
    """Or a task is on the line, which starts as they say: here are suggestions alone."""
    asked = []
    mac.domain.unwait(["Q2", "Q3", "Q4"])
    mac.domain.remove("Q4")
    mac.reader.settings = lambda root: asked.append(root) or ChainSettings()
    reads(mac)
    assert asked == []


def test_one_that_nobody_waits_for_says_nothing_of_others(mac):
    key = next(a.confirm for a in opened(mac, "Q3").actions if a.id == "dismiss")
    words = mac.remote.confirm(PHONE, key, "", stepwords.WORDING).body["words"]
    assert (words["title"], words["sentence"], words["button"]) == (
        "Dismiss “c”?", "It goes from the list, and nothing else changes.", "Dismiss it")


@pytest.mark.parametrize("facts, says", [
    ({"alone": True, "item": True}, "It goes from the list, and nothing else changes. Its item in the backlog stays there."),
    ({"alone": True}, "It goes from the list, and nothing else changes."),
    ({"item": True}, "It goes from the list. Its item in the backlog stays there."),
    ({"item": True, "loose": "auto"}, (
        "It goes from the list. Its item in the backlog stays there. The work it was a part of may start by itself now.")),
    ({"item": True, "next": True}, (
        "It goes from the list. Its item in the backlog stays there. The next task may be suggested in its place.")),
    ({"item": True, "awaited": ("Q2",)}, (
        "It goes from the list. Its item in the backlog stays there. What waits for it waits for it no longer, and "
        "stays."))])
def test_the_words_of_the_mockup_where_they_are_true(facts, says):
    assert deedwords.sheet("dismiss", "Billing", "x", facts).sentence == says


@pytest.mark.parametrize("ref, more, alone, item", [
    ("IDEA_2", {}, True, True), ("a label", {}, True, False), ("a label", {"serves": "IDEA_2"}, False, True),
    ("a label", {"awaited": ["Q2"]}, False, False), ("IDEA_2", {"mode": None}, False, True)])
def test_when_nothing_else_changes(ref, more, alone, item):
    """Not where it served an item, which its settings may start then, nor where the setting
    offers the next one in its place."""
    machine = billing([suggested("Q1", ref=ref) | more], proposals=[since("Q1")], offered=[offer("dismiss", "Q1")],
                      digest="d1g")
    facts = chainview.derive(machine.chains, machine.document, f"{BILLING}|chain:dismiss:Q1", "/").facts
    assert (facts["alone"], facts["item"]) == (alone, item)


def test_taking_one_takes_it_out_of_the_list_at_once(mac):
    """Before the chain's step has looked again: its note of the suggestion is still there."""
    mac.ledger(proposed={f"entry:Q{n}": {"since": "2026-12-05T10:00:00+00:00"} for n in (1, 2, 3)})
    tapped(mac, next(a.confirm for a in opened(mac, "Q1").actions if a.id == "accept"))
    assert there(mac) == (["b", "c"], [])


@pytest.mark.parametrize("text, reads_as", [
    ("Plain, with 3 * 4 and a_b.", "Plain, with 3 * 4 and a_b."),
    ("**Bold** and ``code`` and `x`", "Bold and code and x"),
    (":doc:`/a/b` and :ref:`the page <the-page>`", "/a/b and the page")])
def test_a_text_without_its_marks(text, reads_as):
    assert linewords.readable(text) == reads_as
