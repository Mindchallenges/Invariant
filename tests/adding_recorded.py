"""Records the answers the app's own tests of a new task read (ADR-045 I26C).

They are the engine's, over the made-up machine of ``adding_page``, each asked for by the
feature's own routes, so no test of the app is green on words the engine does not say:

    PYTHONPATH=src:tests python -m adding_recorded

writes them. ``test_oracle_adding`` records again and compares. A refusal stands as its
status and its sentence. What differs from run to run, a turn, a request's number or a key, stands in as a made-up one of the same form; the plan of a
change and what became of it have the same turn.
"""

from __future__ import annotations

import json
import os
import re
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from adding_page import LINE, UNREAD, WEBSITE, WORDS, Page, Slow, Works, entry
from settings_page import a_signer
from test_oracle_reads import BILLING, idle

from invariant.core.home import HOME_ENV
from invariant.oracle.contract.core import to_json
from invariant.oracle.routes import Refused
from invariant.oracle.signedruns import SIGN_SECONDS

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/queues/tests/adding.json"

#: Not a person's: the domain is one nobody can have.
PRIVATE = "somebody@example.com"
BIGGER = {"route": "none", "model": "fable", "effort": "max"}
_PAUSED = {"paused": {"at": "then"}}
_TURN = re.compile(r'"turn": "([0-9a-f]{64})"')
_ONCE = {"request": "0123456789ab", "challenge": "bWFkZS11cC1jaGFsbGVuZ2U"}


def record(folder: Path) -> dict[str, Any]:
    """Every answer, by what is asked and the state it is of."""
    key = a_signer()

    def mac(**more: Any) -> Page:
        return Page(folder / "oracle", key, **{"line": LINE, **more})

    whole = {"adding": _adding(mac), "plans": _plans(mac), "added": _added(mac),
             "refused": _refused(mac)}
    return _without_chance({part: {name: _told(answer) for name, answer in answers.items()}
                            for part, answers in whole.items()})


def _adding(mac: Callable[..., Page]) -> dict[str, Any]:
    circle = {"entries": ["Q2", "Q3"], "loop": "", "drop": "", "command": ""}
    long = [LINE[0], *(entry(f"Q{n}", ref=ref) for n, ref in enumerate(
        ("IDEA_2", "IDEA_3", "BUG_9", *(f"Tidy shelf {one}" for one in range(1, 9))), 2))]
    two = mac(line=[LINE[0], {**LINE[1], "state": "started", "session": "s2"}, LINE[2]])
    return {
        "usual": mac().show(), "long": mac(line=long).show(), "two_under_way": two.show(),
        "nothing_there": mac(line=()).show(),
        "none_under_way": mac(line=LINE[1:]).show(),
        "another": mac(website=Works("chore", "sonnet", "low")).show(WEBSITE),
        "paused": mac(more=_PAUSED).show(),
        "by_hand": mac(works=Works(starts=False)).show(),
        "by_hand_and_paused": mac(works=Works(starts=False), more=_PAUSED).show(),
        "budget_unread": mac(usage={"hold": "unknown"}).show(),
        "budget_used_up": mac(usage={"hold": "over"}).show(),
        "loosened": mac(more={"idle": idle(limit="unallowed")}).show(),
        "starts_failed": mac(more={"idle": idle(failed=2)}).show(),
        "a_circle": mac(more={"loops": [circle], "hold": circle}).show(),
        "line_unread": mac(unread=(BILLING,)).show(),
        "works_unread": mac(works=UNREAD).show(),
        "none_can_be_read": mac(unread=(BILLING, WEBSITE)).show(),
        "first_that_can_be_read": mac(unread=(BILLING,)).show(None),
        "no_project": mac(count=0).show(None)}


def _plans(mac: Callable[..., Page]) -> dict[str, Any]:
    page = mac()
    page.desk.secret = (PRIVATE,)
    always = mac()
    always.desk.always = ("sonnet", "fable")
    here, not_secure = mac(), mac()
    here.served, not_secure.served = "elsewhere.example", None
    there = mac()
    there.put()
    return {
        "free": page.plan(), "next": page.plan(place="next"),
        "after": page.plan(place="after", after="Q2"),
        "smaller": page.plan(model="sonnet", effort="low"),
        "bigger_model": page.plan(model="fable"), "higher_effort": page.plan(effort="max"),
        "fewer": page.plan(route="chore"), "fewer_and_dangerous": page.plan(route="none"),
        "fewer_and_bigger": page.plan(**BIGGER), "always": always.plan(model="sonnet"),
        "no_passkey": here.plan(**BIGGER), "not_secure": not_secure.plan(route="none"),
        "another_project": page.plan(project=WEBSITE),
        "private": page.plan(f"Write to {PRIVATE} again."),
        "no_text": page.plan("Send it\0 again."), "nothing_typed": page.plan(" "), "too_long": page.plan("Send it. " * 300),
        "there": there.plan(), "same_name": there.plan(WORDS + " Today."),
        "no_name": page.plan("Mend src/app/store.py."),
        "after_gone": page.plan(place="after", after="Q9"),
        "choice_gone": page.plan(model="llama")}


def _added(mac: Callable[..., Page]) -> dict[str, Any]:
    """Each from its plan, by the yes and what follows it."""
    def begun(page: Page, **wanted: Any) -> str:
        turn = page.plan(**wanted).turn
        page.apply(turn)
        return turn

    slow, waits = mac(), mac()
    slow.held = waits.held = Slow
    asks, back, late, failed, on = mac(), mac(), mac(), mac(), mac()
    asked, late_turn, turn = begun(asks, **BIGGER), begun(late, **BIGGER), begun(on)
    late.clock.now += SIGN_SECONDS + 1
    late.added(late_turn)
    failed.fails = True
    on.entries[-1]["state"] = "started"
    on.reads()
    return {
        "writing": slow.added(begun(slow)), "preparing": waits.added(begun(waits, **BIGGER)),
        "asks": asks.added(asked), "signed": mac().put(**BIGGER),
        "at_the_end": mac().put(), "alone": mac(line=()).put(),
        "next": mac().put(place="next"), "next_none_under_way": mac(line=LINE[1:]).put(place="next"),
        "after": mac().put(place="after", after="Q2"),
        "paused": mac(more=_PAUSED).put(), "by_hand": mac(works=Works(starts=False)).put(),
        "under_way": on.added(turn), "went_back": back.back(begun(back, **BIGGER)),
        "too_late": late.added(late_turn), "not_written": failed.put()}


def _refused(mac: Callable[..., Page]) -> dict[str, Any]:
    page, busy, moved, locked = mac(), mac(), mac(), mac()
    busy.held = Slow
    busy.apply(busy.plan().turn)
    shown = moved.plan(route="chore").turn
    moved.desk.works[moved.roots[BILLING]] = Works(model="sonnet")
    ask = locked.begins(locked.plan(**BIGGER).turn).change.ask
    torn = mac(works=UNREAD)
    return {
        "project_gone": page.show("/gone"), "plan_project_gone": page.plan(project="/gone"),
        "plan_works_unread": torn.plan(), "plan_line_unread": mac(unread=(BILLING,)).plan(),
        "busy": busy.apply(busy.plan(WORDS + " Today.").turn), "moved": moved.apply(shown),
        "never_begun": page.apply("0" * 64), "not_known": page.added("0" * 64),
        "misfit": locked.sign(ask, signature="AAAA")}


def _told(answer: Any) -> dict[str, Any]:
    return ({"status": int(answer.status), "sentence": answer.sentence}
            if isinstance(answer, Refused) else to_json(answer))


def _without_chance(whole: dict[str, Any]) -> dict[str, Any]:
    text = json.dumps(whole, ensure_ascii=False)
    turns: dict[str, str] = {}
    text = _TURN.sub(lambda found: f'"turn": "{turns.setdefault(found[1], f"turn-{len(turns) + 1}")}"',
                     text)
    for name, stands_in in _ONCE.items():
        text = re.sub(rf'"{name}": "[\w-]+"', f'"{name}": "{stands_in}"', text)
    return json.loads(re.sub(r'"keys": \["[\w-]+"\]', '"keys": ["bWFkZS11cA"]', text))


def text_of(whole: dict[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()
