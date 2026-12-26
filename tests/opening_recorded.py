"""Records the answers the app's own tests of a new conversation read (ADR-045 I26D).

They are the engine's, over the made-up machine of ``opening_page``, each asked for by the
feature's own routes, so no test of the app is green on words the engine does not say:

    PYTHONPATH=src:tests python -m opening_recorded

writes them. ``test_oracle_newtalk`` records again and compares. A refusal stands as its
status and its sentence. What differs from run to run, a turn, a request's number or a key,
stands in as a made-up one of the same form; the plan of a change and what became of it have
the same turn.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from adding_recorded import _told, _without_chance, text_of
from opening_page import (
    BILLING,
    NAME,
    PARALLEL,
    SAID,
    UNREAD,
    WEBSITE,
    WINDOW,
    WORDS,
    Page,
    Slow,
    Works,
    going,
)
from settings_page import a_signer

from invariant.core.home import HOME_ENV
from invariant.oracle.newtalk import LOOKED_FOR_SECONDS
from invariant.oracle.signedruns import SIGN_SECONDS

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/sessions/tests/opening.json"

#: Not a person's: the domain is one nobody can have.
PRIVATE = "somebody@example.com"
BIGGER = {"model": "fable"}


def record(folder: Path) -> dict[str, Any]:
    """Every answer, by what is asked and the state it is of."""
    key = a_signer()

    def mac(**more: Any) -> Page:
        return Page(folder / "oracle", key, **more)

    whole = {"talk": _talk(mac), "plans": _plans(mac), "opened": _opened(mac),
             "refused": _refused(mac)}
    return _without_chance({part: {name: _told(answer) for name, answer in answers.items()}
                            for part, answers in whole.items()})


def _talk(mac: Callable[..., Page]) -> dict[str, Any]:
    return {"usual": mac().show(), "line_unread": mac(torn=True).show(),
            "another": mac().show(WEBSITE), "none_bigger": mac(works=Works("fable", "max")).show(),
            "unread": mac(unread=True).show(), "works_unread": mac(works=UNREAD).show(),
            "another_program": mac(works=Works(ours=False)).show()}


def _plans(mac: Callable[..., Page]) -> dict[str, Any]:
    def others(count: int, **more: Any) -> Page:
        page = mac(**more)
        for n in range(count):
            page.desk.puts(BILLING, f"billing-other-{n + 1}")
        return page

    def folder(unsaved: int | None) -> Page:
        page = mac()
        page.desk.unsaved = unsaved
        return page

    page, taken, always, here, not_secure = (mac() for _ in range(5))
    page.desk.secret = (PRIVATE,)
    taken.desk.puts(BILLING, WINDOW)
    always.desk.always = ("sonnet", "fable")
    here.served, not_secure.served = "elsewhere.example", None
    return {
        "nothing_typed": page.plan(None), "named": page.plan(), "with_message": page.plan(words=WORDS),
        "taken": taken.plan(), "one_open": others(1).plan(), "three_open": others(3).plan(),
        "under_way": others(1, **going("s1")).plan(),
        "two_under_way": others(2, **going("s1", "s2")).plan(),
        "parallel": others(2, **going("s1", "s2"), more=PARALLEL).plan(),
        "by_hand": mac(works=Works(starts=False)).plan(), "line_unread": mac(torn=True).plan(),
        "one_unsaved": folder(1).plan(), "three_unsaved": folder(3).plan(),
        "unsaved_untold": folder(None).plan(), "another_project": page.plan(project=WEBSITE),
        "smaller": page.plan(model="sonnet"), "bigger": page.plan(**BIGGER),
        "bigger_with_message": page.plan(words=WORDS, **BIGGER),
        "bigger_and_nameless": page.plan(None, **BIGGER), "always": always.plan(model="sonnet"),
        "no_passkey": here.plan(words=WORDS, **BIGGER), "not_secure": not_secure.plan(**BIGGER),
        "private_words": page.plan(words=f"Write to {PRIVATE} again."),
        "private_name": page.plan(f"Write to {PRIVATE}"), "too_long": page.plan(words="Look. " * 700),
        "no_text": page.plan(words="Look\0 again."), "a_command": page.plan(words="/model fable"),
        "no_letter": page.plan("?!"), "name_too_long": page.plan("Look again. " * 6),
        "unsayable": page.plan("git push"), "choice_gone": page.plan(model="llama")}


def _opened(mac: Callable[..., Page]) -> dict[str, Any]:
    """Each from its plan, by the yes and what follows it."""
    def begun(page: Page, *wanted: Any, **more: Any) -> str:
        turn = page.plan(*wanted, **more).turn
        page.open(turn)
        return turn

    slow, waits, asks, back, late, closed = (mac() for _ in range(6))
    slow.held = waits.held = Slow
    asked, late_turn, was_there = begun(asks, words=WORDS, **BIGGER), begun(late, **BIGGER), begun(closed)
    late.clock.now += SIGN_SECONDS + 1
    late.opened(late_turn)
    closed.opened(was_there)
    del closed.desk.open[BILLING][WINDOW]
    soon, unseen, failed, all_the_same = (mac() for _ in range(4))
    soon.seen = unseen.seen = False
    looked_for = begun(unseen)
    unseen.opened(looked_for)
    unseen.clock.now += LOOKED_FOR_SECONDS + 1
    failed.fails, all_the_same.fails = "before", "after"
    return {
        "opening": slow.opened(begun(slow)), "preparing": waits.opened(begun(waits, **BIGGER)),
        "asks": asks.opened(asked), "signed": mac().put(words=WORDS, **BIGGER),
        "there": mac().put(), "nameless": mac().put(None), "looked_for": soon.put(),
        "not_to_be_seen": unseen.opened(looked_for), "closed_since": closed.opened(was_there),
        "went_back": back.back(begun(back, **BIGGER)), "too_late": late.opened(late_turn),
        "taken_meanwhile": _taken_at_the_passkey(mac()), "not_opened": failed.put(),
        "open_all_the_same": all_the_same.put()}


def _taken_at_the_passkey(page: Page) -> Any:
    turn = page.plan(**BIGGER).turn
    ask = page.begins(turn).change.ask
    page.desk.puts(BILLING, WINDOW)
    page.sign(ask)
    return page.opened(turn)


def _refused(mac: Callable[..., Page]) -> dict[str, Any]:
    page, busy, taken, moved, locked, here = (mac() for _ in range(6))
    busy.held = Slow
    busy.open(busy.plan().turn)
    name, shown = taken.plan().turn, moved.plan().turn
    taken.desk.puts(BILLING, WINDOW)
    moved.desk.works[moved.roots[BILLING]] = Works("sonnet")
    ask = locked.begins(locked.plan(**BIGGER).turn).change.ask
    here.served = "elsewhere.example"
    return {
        "project_gone": page.show("/gone"), "plan_project_gone": page.plan(project="/gone"),
        "plan_unread": mac(unread=True).plan(), "plan_works_unread": mac(works=UNREAD).plan(),
        "plan_another_program": mac(works=Works(ours=False)).plan(),
        "busy": busy.open(busy.plan(f"{NAME} again").turn), "name_taken": taken.open(name),
        "moved": moved.open(shown), "no_passkey": here.open(here.plan(**BIGGER).turn),
        "never_begun": page.open("0" * 64), "not_known": page.opened("0" * 64),
        "misfit": locked.sign(ask, signature="AAAA")}


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()

__all__ = ["SAID", "TARGET", "record"]
