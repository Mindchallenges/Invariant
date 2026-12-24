"""Records the answers the app's own tests of the settings read (ADR-045 I18).

They are the engine's, over the real catalogue and two made-up projects, so no
test of the app is green on words the engine does not say any more:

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
from settings_page import Held, Page, a_signer
from settings_projects import make

from invariant.cli import setting_wiring as wiring
from invariant.core.home import HOME_ENV, user_config_path
from invariant.core.manifest import MANIFEST_RELPATH
from invariant.oracle.contract import settings as contract
from invariant.oracle.contract.core import to_json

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
    "where": "oracle.questions.where", "pass": "door.pass", "devices": "door.devices"}
_PLANNED = {
    "line-off": ("line", "off"), "cap-4": ("cap", "4"), "cap-none": ("cap", None),
    "cap-word": ("cap", "many"), "cap-same": ("cap", "6"), "route-none": ("route", "none"),
    "command": ("command", "make check"), "hours": ("hours", "8-20"),
    "vars": ("vars", "{region: south}"), "week-80": ("week", "80"), "docs-block": ("docs", "block"),
    "never-none": ("never", "")}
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
    whole = {"lists": lists, "settings": settings, "plans": plans, "changes": changes}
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


def _without_chance(whole: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The same, with a made-up seal for each seal, in the order they come."""
    turns: dict[str, str] = {}
    for part in ("plans", "changes"):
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
