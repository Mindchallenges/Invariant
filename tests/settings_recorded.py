"""Records the answers the app's own tests of the settings read (ADR-045 I18).

They are the engine's, over the real catalogue and two made-up projects, so no
test of the app is green on words the engine does not say any more. A task's
model, the alerts, the house rules and the trusted devices are over a line, a
book, rules and devices that are made up too (``settings_page``):

    PYTHONPATH=src:tests python -m settings_recorded

writes them. ``test_oracle_settings_recorded`` records again and compares. What
differs from run to run, a seal or a request's number, stands in as a made-up
one of the same form.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import tempfile
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from settings_page import (
    ABook,
    ADevice,
    Allowed,
    ARule,
    Entry,
    Held,
    Page,
    Passed,
    a_signer,
    on,
)
from settings_projects import make

from invariant.cli import setting_wiring as wiring
from invariant.core.errors import StateError
from invariant.core.home import HOME_ENV, user_config_path
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.core import to_json
from invariant.oracle.rulebook import NO_DRAFT

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/settings/tests/recorded.json"

_BILLING = """\
version: 1
project:
  name: %s
  ecosystems: [python]
docs:
  format: sphinx
  needs:
    state: enforced
items:
  backend: sphinx_needs
methodology:
  gates:
    coverage_min: 90
    schedule:
      cadence_days: 1
      gates: [test.all_pass]
enforcement:
  rules:
    docs.updated: warn
commands:
  test: make test
host:
  window_model: opus
oracle:
  chain:
    daily_cap: 6
vars: {region: north, currency: EUR}
"""
_WEBSITE = """\
version: 1
project:
  name: %s
  ecosystems: [node]
methodology:
  gates:
    schedule:
      cadence_days: 7
      gates: [test.all_pass]
commands:
  test: npm test
"""
_ASKED = {
    "line": "oracle.chain.queue", "cap": "oracle.chain.daily_cap",
    "week": "chain.weekly_usage_max", "hours": "oracle.chain.hours",
    "stall": "oracle.chain.stall_after", "failover": "oracle.chain.failover",
    "cover": "methodology.gates.coverage_min", "docs": "enforcement.rules.docs.updated",
    "kept": "enforcement.rules.docs.mandate_kept", "route": "methodology.pipeline",
    "command": "commands.test", "push": "session.push", "model": "host.window_model",
    "never": "host.forbidden_models", "allow": "privacy.allow", "private": "privacy.patterns",
    "vars": "vars", "queue": "records.queue", "rulings": "enforcement.rulings",
    "where": "oracle.questions.where", "pass": "door.pass", "devices": "door.devices",
    "space": "storage.starts_from"}
_PLANNED = {
    "line-off": ("line", "off"), "cap-4": ("cap", "4"), "cap-none": ("cap", None),
    "cap-word": ("cap", "many"), "cap-same": ("cap", "6"), "route-none": ("route", "none"),
    "command": ("command", "make check"), "hours": ("hours", "8-20"),
    "vars": ("vars", "{region: south}"), "week-80": ("week", "80"), "docs-block": ("docs", "block"),
    "never-none": ("never", ""), "space-lower": ("space", "30"), "space-over": ("space", "120")}
#: What is picked for the waiting task: a model and an effort, null as the project has it.
_PICKED = {
    "task-smaller": ("sonnet", None), "task-bigger": ("fable", None),
    "task-both": ("fable", "xhigh"), "task-same": (None, None)}
#: The day it is while they are recorded.
_DAY = datetime.datetime(2026, 12, 12, 12, tzinfo=datetime.UTC)


class _Slow(Held):
    """A command nothing has come of yet."""

    def __init__(self, argv: Any, env: Any, clock: Any) -> None:
        super().__init__([*argv, "--to"], env, clock)

    def _go(self) -> None:
        raise TimeoutError


def key_of(name: str) -> str:
    return f"/made/up/{name.lower()}"


def _page(folder: Path, patched: pytest.MonkeyPatch, held: type = Held) -> Page:
    """Two new projects with a home of their own, which is how a page begins."""
    patched.setenv(HOME_ENV, str(folder / "home"))
    key = a_signer()
    config = user_config_path()
    config.write_text(config.read_text(encoding="utf-8") + yaml.safe_dump(
        {"chain": {"weekly_usage_max": 95}}), encoding="utf-8")
    # Its documents are held to the strict form, which wants a documents project.
    docs = folder / "billing/docs"
    docs.mkdir(parents=True)
    (docs / "conf.py").touch()
    roots = {"Billing": make(folder / "billing", "Billing", _BILLING),
             "Website": make(folder / "website", "Website", _WEBSITE)}
    page = Page(roots, key, patched, key_of=key_of, held=held,
                door=lambda door, _device, _project: {"rules": "42", "devices": "2"}.get(door))
    page.clock.now = _DAY.timestamp()
    return page


def _plan(page: Page, asked: str, value: str | None, everywhere: bool = False) -> contract.Planned:
    return page.plan(_ASKED[asked], value, everywhere, project=key_of("Billing"))


def record(folder: Path) -> dict[str, dict[str, Any]]:
    """Every answer, by its part and its name."""
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr("invariant.domains.settingsigned.today", lambda: _DAY.date().isoformat())
        standing = wiring.standing_of
        patched.setattr(wiring, "standing_of",
                        lambda manifest: replace(standing(manifest), today=_DAY.date()))
        lists, settings, plans, changes = _answers(folder, patched)
        tasks, picks, switched = _of_a_task(folder, patched)
        alerts = _of_the_alerts(folder, patched)
        house, wanted = _of_the_house_rules(folder, patched), _of_a_ruling(folder, patched)
        devices = _of_the_devices(folder, patched)
    whole = {"lists": lists, "settings": settings,
             "plans": {**plans, **picks, **devices.pop("plans")},
             "changes": {**changes, **switched, **wanted.pop("changes"),
                         **devices.pop("changes")},
             "tasks": tasks, "alerts": alerts, **house, **wanted, **devices}
    return _without_chance({part: {name: to_json(value) for name, value in of.items()}
                            for part, of in whole.items()})


def _answers(folder: Path, patched: pytest.MonkeyPatch) -> tuple[Mapping[str, Any], ...]:
    page = _page(folder / "one", patched)
    signed = page.apply(_plan(page, "cover", "85").turn)
    page.sign(page.change(signed.turn).ask)
    page.change(signed.turn)
    lists = {name: page.list(key_of(name)) for name in ("billing", "website")}
    settings = {name: page.one(key, key_of("Billing")) for name, key in _ASKED.items()}
    plans = {name: _plan(page, *asked) for name, asked in _PLANNED.items()}
    plans["route-none-both"] = _plan(page, "route", "none", everywhere=True)
    page.served.name, name = None, page.served.name
    plans["route-plain"] = _plan(page, "route", "none")
    page.served.name = name

    route, cap = plans["route-none"].turn, plans["cap-4"].turn
    page.device = "tablet"
    back = _plan(page, "route", "none").turn
    page.apply(back)
    page.change(back)
    changes = {"declined": page.ask("POST", "/settings/decline", contract.Declining(back))}
    page.device = "phone"
    page.apply(route)
    changes["asks"] = page.change(route)
    page.sign(changes["asks"].ask)
    changes["signed"] = page.change(route)
    changes["saved"] = page.finish(_plan(page, "cap", "4").turn)

    slow = _page(folder / "slow", patched, held=_Slow)
    changes["working"] = slow.apply(_plan(slow, "cap", "4").turn)
    slow.device = "tablet"
    changes["preparing"] = slow.apply(_plan(slow, "route", "none").turn)

    busy = _page(folder / "busy", patched)
    path = busy.website / MANIFEST_RELPATH
    path.write_text(path.read_text(encoding="utf-8") + "# mine\n", encoding="utf-8")
    plans["cap-4-busy"] = _plan(busy, "cap", "4", everywhere=True)
    changes["not-everywhere"] = busy.finish(plans["cap-4-busy"].turn)
    # One change is one turn, whichever of the made-up Macs it was made on.
    of = {"asks": route, "signed": route, "declined": route, "preparing": route,
          "saved": cap, "working": cap}
    changes = {name: contract.Change(**{**vars(change), "turn": of.get(name, change.turn)})
               for name, change in changes.items()}
    return lists, settings, plans, changes


def _of_a_task(folder: Path, patched: pytest.MonkeyPatch) -> tuple[Mapping[str, Any], ...]:
    """A waiting task's screen, what each pick would do, and how a change of it goes on."""
    page = _page(folder / "task", patched)
    page.line.entries["Q7"] = Entry("Send the invoice again")
    page.line.entries["Q8"] = Entry("Round the amounts", model="fable", effort="low")
    page.line.entries["Q9"] = Entry("Name the files", state="started")
    # Two others were joined into it, which is how the line keeps them.
    page.line.entries["Q11"] = Entry("Print the letters", state="done")
    page.line.entries["Q12"] = Entry("Sort the letters by day", state="done")
    page.line.entries["Q10"] = Entry("Send the letters", joined=tuple(
        {"entry": one, "ref": "IDEA_007"} for one in ("Q11", "Q12")))
    tasks = {"free": page.task("Q7"), "own": page.task("Q8"), "under-way": page.task("Q9"),
             "joined": page.task("Q10")}
    picks = {name: page.pick(*pick) for name, pick in _PICKED.items()}
    picks["task-joined"] = page.pick("fable", None, "Q10")
    # Its model stays, and the user's signature is asked for that one whatever the project has.
    own, page.line.own = page.line.own, ("fable", "high")
    picks["task-always"] = page.pick("fable", "medium", "Q8")
    page.line.own = own
    page.served.name, name = None, page.served.name
    picks["task-plain"] = page.pick("fable", None)
    page.served.name = name
    switched = {}
    for step, picked in (("saved", "task-smaller"), ("signed", "task-bigger")):
        page.line.entries["Q7"] = Entry("Send the invoice again")
        page.device = f"phone-{step}"
        turn = page.pick(*_PICKED[picked]).turn
        page.apply(turn)
        if step == "signed":
            switched["asks"] = page.change(turn)
            page.sign(switched["asks"].ask)
        switched[step] = page.change(turn)
    page.device = "phone-joined"
    turn = page.pick("fable", None, "Q10").turn
    page.apply(turn)
    page.sign(page.change(turn).ask)
    switched["joined"] = page.change(turn)
    page.line.entries["Q7"] = Entry("Send the invoice again")
    page.device = "phone-moved"
    turn = page.pick(*_PICKED["task-bigger"]).turn
    page.apply(turn)
    asked = page.change(turn).ask
    page.line.entries["Q7"] = Entry("Send the invoice again", moved=1)
    page.sign(asked)
    switched["moved"] = page.change(turn)
    turns = {"saved": picks["task-smaller"].turn, "joined": picks["task-joined"].turn}
    return tasks, picks, {f"task-{step}": replace(
        change, turn=turns.get(step, picks["task-bigger"].turn))
        for step, change in switched.items()}


def _of_the_alerts(folder: Path, patched: pytest.MonkeyPatch) -> Mapping[str, Any]:
    """How the alerts of one device can stand."""
    page = _page(folder / "alerts", patched)
    off = page.alerts()
    page.book.lost.add("phone")
    lost = page.alerts()
    on = page.alerts_on()
    page.book.error["phone"] = "the service did not answer"
    failing = page.alerts()
    page.book.able = False
    unable = page.alerts()
    page.book.able, name = True, page.served.name
    page.served.name = None
    plain_on = page.alerts()
    page.served.name = name
    page.alerts_off()
    page.served.name = None
    return {"off": off, "on": on, "failing": failing, "lost": lost, "unable": unable,
            "plain-on": plain_on, "plain": page.alerts()}


#: The house rules of Billing, one of each kind there is.
SUMS = "src/billing/sums.py"
_OF_THE_LAYERS = {act: "This rule comes from the layer map." for act in (
    "words", "remove", "blocker", "warn", "off")}
_RULES = (
    ARule("parts.inward", "The inside knows nothing outside", "parts",
          "Nothing under the core names anything outside of it.", places=("src/**", "lib/**"),
          checked_by="program", came="layers", refused=_OF_THE_LAYERS),
    ARule("parts.seams", "Seams are kept", "parts", "A part is reached through its door alone.",
          level="off", ruled=on("Ada", "2026-11-20")),
    ARule("code.floats", "No sum is a float", "code",
          "A sum is counted in whole cents and never as a float.", places=("**/*.py", "**/*.ts"),
          but_not=("src/old/**",), checked_by="program", level="warn",
          ruled=on("Ada", "2026-12-03"), passes=(
              Passed("src/old.py", on("Ada", "2026-12-10")),
              Passed("src/billing/tax.py", on("Ada", "2026-12-08"), "mark-tax"),
              Passed("src/by-hand.py"), Passed("src/letters.py", on("Bo", "2025-12-10")))),
    ARule("code.sums", ruled=on("Ada", "2026-12-01"), reworded="2026-12-01"),
    ARule("code.names", "Names are whole words", "code", "A name says what it is, unshortened.",
          places=("**",), came="default"),
    ARule("tests.first", "The test comes first", "tests", "Each change has a test that failed.",
          places=("**",), checked_by="checkpoint",
          refused={"pass": "A checkpoint answers this rule, and no standing pass reaches that.",
                   "warn": "This rule says itself which entries stop the work."}),
    ARule("tests.fast", "Tests are fast", "tests", "No test waits.", came="plug-ins",
          checked_by="program", passes=(Passed("tests/slow.py", on("Ada", "2026-12-02")),),
          refused={"pass": "This rule comes from the list of plug-ins.", **_OF_THE_LAYERS}))


def _house(folder: Path, patched: pytest.MonkeyPatch) -> Page:
    page = _page(folder, patched)
    page.rules.books[page.billing] = ABook(_RULES)
    page.rules.files = {
        SUMS: ("a = float(net)", "b = 2", "c = float(net)", "a = float(net)", "d = 1"),
        "src/clean.py": ("a = 1",), "README.md": ()}
    return page


def _of_the_house_rules(folder: Path, patched: pytest.MonkeyPatch) -> dict[str, Any]:
    """The list, one rule and the lines of a file, in each state of theirs."""
    page = _house(folder / "house", patched)
    billing, website = key_of("Billing"), key_of("Website")
    books = {"billing": page.house(billing), "none-yet": page.house(website)}
    rules = {name: page.rule(id_, billing) for name, id_ in (
        ("own", "code.sums"), ("warns", "code.floats"), ("off", "parts.seams"),
        ("default", "code.names"), ("of-layers", "parts.inward"), ("checkpoint", "tests.first"),
        ("of-plug-ins", "tests.fast"))}
    found = {name: page.lines(path, id_, billing) for name, path, id_ in (
        ("some", SUMS, "code.floats"), ("nothing", "src/clean.py", "code.floats"),
        ("no-file", "nowhere.py", "code.floats"), ("not-looked-at", "README.md", "code.floats"),
        ("by-an-agent", SUMS, "code.sums"))}
    page.rules.files["src/big.py"] = tuple(f"a{at} = float(net)" for at in range(312))
    found["many"] = page.lines("src/big.py", "code.floats", billing)
    page.under_way[billing] = 1
    books["under-way"], rules["under-way"] = page.house(billing), page.rule(project=billing)
    page.under_way[billing] = 0
    page.rules.books[page.billing] = ABook(tuple(
        replace(one, passes=(), ruled=None, reworded=None, level="blocker") for one in _RULES))
    books["nothing-changed"] = page.house(billing)
    page.rules.books[page.billing] = ABook(_RULES, keeps_rulings=False)
    books["older"], rules["older"] = page.house(billing), page.rule(project=billing)
    page.rules.books[page.billing] = StateError("rules.yaml: line 3")
    books["unread"], books["other-unread"] = page.house(billing), page.house(website)
    patched.setattr(page.settings_page.rules, "_projects", tuple)
    books["no-project"] = page.ask("GET", "/rulebook")
    return {"rulebooks": books, "rules": rules, "found": found}


#: Each change as it is asked for: the act, the rule, and what is filled in.
_ASKED_OF_RULES: Mapping[str, tuple[str, str | None, Mapping[str, str]]] = {
    "pass": ("pass", "code.sums", {"path": SUMS}),
    "pass-line": ("pass", "code.floats", {"path": SUMS, "mark": "mark-a = float(net)"}),
    "looser": ("hold", "code.sums", {"level": "warn"}),
    "off": ("hold", "code.sums", {"level": "off"}),
    "stricter": ("hold", "code.floats", {"level": "blocker"}),
    "again": ("hold", "parts.seams", {"level": "warn"}),
    "words": ("words", "code.sums", {"asks": "A sum is rounded once, at its end."}),
    "words-off": ("words", "parts.seams", {"asks": "Through its door alone."}),
    "places": ("words", "code.sums", {"places": "src/billing/**, lib/**"}),
    "words-and-places": ("words", "code.sums", {
        "asks": "A sum is rounded once, at its end.", "places": "src/**, lib/**"}),
    "remove": ("remove", "code.sums", {}),
    "add": ("add", None, {"title": "Dates have their year", "asks": "A date is written whole.",
                          "places": "src/**, docs/**", "level": "warn"})}
#: What is refused with each of them alone, by what stands in its way.
_NOT_THESE: Mapping[str, tuple[str, str | None, Mapping[str, str]]] = {
    "stands": ("hold", "code.sums", {"level": "blocker"}),
    "has-pass": ("pass", "code.floats", {"path": "src/old.py"}),
    "no-file": ("pass", "code.sums", {"path": "nowhere.py"}),
    "not-looked-at": ("pass", "code.sums", {"path": "README.md"}),
    "line-moved": ("pass", "code.floats", {"path": SUMS, "mark": "mark-gone"}),
    "no-reason": ("remove", "code.sums", {"reason": ""}),
    "no-path": ("pass", "code.sums", {"path": ""}),
    "cannot-warn": ("hold", "tests.first", {"level": "warn"})}


def _of_a_ruling(folder: Path, patched: pytest.MonkeyPatch) -> dict[str, Any]:
    """What each change would do, why one cannot be made, and how it goes on."""
    page, billing = _house(folder / "ruling", patched), key_of("Billing")
    page.rules.files["src/old.py"] = ("a = float(1)",)

    def plan(asked: tuple[str, str | None, Mapping[str, str]], **more: Any) -> Any:
        act, rule, fields = asked
        return page.ruling(act, rule, billing, **fields, **more)

    ruled = {name: plan(asked) for name, asked in (*_ASKED_OF_RULES.items(), *_NOT_THESE.items())}
    for tasks, name in ((1, "one"), (3, "several"), (None, "cannot-tell")):
        page.under_way[billing] = tasks
        ruled[f"looser-{name}"] = plan(_ASKED_OF_RULES["looser"])
        ruled[f"remove-{name}"] = plan(_ASKED_OF_RULES["remove"])
    page.under_way[billing] = 0
    for why in NO_DRAFT:
        page.rules.why = why
        ruled[f"not-{why}"] = plan(_ASKED_OF_RULES["words-and-places"])
    page.rules.why = None
    page.served.name, name = None, page.served.name
    ruled["remove-plain"] = plan(_ASKED_OF_RULES["remove"])
    page.served.name = "elsewhere.example"
    ruled["remove-no-passkey"] = plan(_ASKED_OF_RULES["remove"])
    page.served.name = name

    changes = {}
    kept = page.rules.books[page.billing]
    for done, asked in _ASKED_OF_RULES.items():
        page.rules.books[page.billing] = kept
        page.device = f"phone-{done}"
        planned = plan(asked)
        page.apply(planned.turn)
        asks = page.change(planned.turn)
        page.sign(asks.ask)
        changes[f"rule-{done}"] = replace(page.change(planned.turn), turn=ruled[done].turn)
    changes["rule-asks"] = replace(asks, turn=ruled["remove"].turn)
    page.rules.books[page.billing] = kept
    for why, then in (("rule-unsaved", "unsaved"), ("rule-failed", None)):
        page.device, page.rules.why = f"phone-{why}", None
        planned = plan(_ASKED_OF_RULES["remove"])
        page.apply(planned.turn)
        ask = page.change(planned.turn).ask
        page.rules.why = then
        with pytest.MonkeyPatch.context() as refuses:
            refuses.setattr(page.rules, "writes", lambda *_: False)
            page.sign(ask)
            changes[why] = replace(page.change(planned.turn), turn=ruled["remove"].turn)
    return {"ruled": ruled, "changes": changes}


def _of_the_devices(folder: Path, patched: pytest.MonkeyPatch) -> dict[str, Any]:
    """The trusted devices, one more with its code, one less, and the permissions."""
    page = _page(folder / "devices", patched)
    now = page.clock.now
    page.phones.known = [
        ADevice("tablet", "Ada’s iPad", "2026-11-20T08:00:00+00:00", now - 5 * 60),
        ADevice("phone", "Ada’s iPhone", seen=now),
        ADevice("mac", "Mac", "2025-12-02T08:00:00+00:00", now - 24 * 3600),
        ADevice("old", "iPad", "2025-11-02T08:00:00+00:00")]
    only = replace(page.phones.known[1])
    given = [
        Allowed("p1", "Bash(npm test)", "gone", "iPhone 2", "Website",
                "2025-12-02T07:00:00+00:00"),
        Allowed("p2", "Bash(git push)", "tablet", "Ada’s iPad", at="2026-12-02T07:00:00+00:00"),
        Allowed("p3", "Bash(git status)", "tablet", "Ada’s iPad", at="2026-12-11T07:00:00+00:00"),
        Allowed("p4", "Bash(make test)")]
    shown = {"none-given": page.trusted()}
    page.phones.given = given
    shown = {"some": page.trusted(), **shown}
    page.phones.unread = True
    shown["permissions-unread"] = page.trusted()
    page.phones.unread = False
    asked = {name: page.permission(id_) for name, id_ in (("newest", "p4"), ("another", "p3"))}
    shown["one-taken-back"] = page.take_back("p4", page.permission("p4").nonce)
    page.phones.given = given
    plans = {"trust": page.trust(), "remove": page.remove("tablet"),
             "remove-here": page.remove("phone")}
    page.served.name, name = None, page.served.name
    plans["trust-plain"] = page.trust()
    page.served.name = "elsewhere.example"
    plans["trust-no-passkey"] = page.trust()
    page.served.name = name

    turn, changes, codes = plans["trust"].turn, {}, {}
    page.apply(turn)
    changes["trust-asks"] = page.change(turn)
    page.sign(changes["trust-asks"].ask)
    changes["trusted"] = page.change(turn)
    codes["open"] = page.code(turn)
    page.phones.open.clear()
    codes["over"] = page.code(turn)
    page.phones.uses_it()
    codes["used"], codes["used-before-the-stop"] = page.code(turn), page.stop_code(turn)
    shown["one-more"] = page.trusted()
    page.phones.address = False
    page.device = "tablet"
    changes["trust-no-address"] = replace(page.signed(page.trust()), turn=turn)
    with pytest.MonkeyPatch.context() as fails:
        fails.setattr(page.phones, "issues", lambda *_: ("", 2))
        changes["trust-failed"] = replace(page.signed(page.trust()), turn=turn)
    page.phones.address = True
    page.device = "phone"
    page.phones.stuck = True
    changes["remove-failed"] = replace(page.finish(page.remove("tablet").turn),
                                       turn=plans["remove"].turn)
    page.phones.stuck = False
    changes["removed"] = replace(page.finish(page.remove("tablet").turn),
                                 turn=plans["remove"].turn)
    shown["one-less"] = page.trusted()
    page.phones.known = [only]
    page.phones.given = []
    shown["only-this"] = page.trusted()
    return {"plans": plans, "changes": changes, "codes": codes, "devices": shown,
            "permissions": asked}


def _without_chance(whole: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The same, with a made-up seal for each seal, in the order they come."""
    turns: dict[str, str] = {}
    for part in ("plans", "ruled", "changes"):
        for name, answer in sorted(whole[part].items()):
            if answer["turn"] is not None:
                answer["turn"] = turns.setdefault(answer["turn"], hashlib.sha256(
                    f"{part} {name}".encode()).hexdigest())
            if part == "changes" and answer["ask"] is not None:
                answer["ask"].update(request="0123456789ab", challenge="Y2hhbGxlbmdl",
                                     keys=["a2V5"], rp_id="localhost")
    return whole


def text_of(whole: Mapping[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()
