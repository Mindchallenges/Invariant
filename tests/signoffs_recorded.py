"""Records answers of the app's sign-offs and of who can sign (ADR-045 I13).

They are the engine's, over the ways it really offers and passkeys that really
sign, so what the app is shown can be held to what the engine says:

    PYTHONPATH=src:tests python -m signoffs_recorded

writes them. ``test_oracle_signoffs_recorded`` records again and compares. What
differs from run to run, a request's number, a challenge or a key, stands in as a
made-up one of the same form.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from signoffs_page import ON_RULE, Desk, waiting, ways

from invariant.core.home import HOME_ENV
from invariant.oracle.contract import signing as contract
from invariant.oracle.contract.core import to_json

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/signing/tests/recorded.json"

#: The noon they are recorded at, the same wherever that is done.
_DAY = datetime.datetime(2026, 12, 16, 12, tzinfo=datetime.UTC).timestamp()
#: What is chance in an answer: a request's or a waiting passkey's number, a
#: passkey's id, a challenge, and the turn of a change.
_CHANCE = re.compile(r"\b[0-9a-f]{64}\b|\b[0-9a-f]{12}\b|(?<![\w-])[\w-]{43}(?![\w-])|"
                     r"(?<![\w-])[\w-]{22}(?![\w-])")


def record(folder: Path) -> dict[str, dict[str, Any]]:
    """Every answer, by its part and its name."""
    with pytest.MonkeyPatch.context() as patched:
        def desk(name: str) -> Desk:
            patched.setenv(HOME_ENV, str(folder / name / "home"))
            return Desk(folder / name, patched, now=_DAY)

        requests, signers, changes = _requests(desk("a")), _signers(desk("b")), _changes(desk("c"))
    whole = {"requests": requests, "signers": signers, "changes": changes}
    return _without_chance({part: {name: to_json(value) for name, value in of.items()}
                            for part, of in whole.items()})


def _requests(desk: Desk) -> Mapping[str, contract.Signoff]:
    one, model = desk.files(given=ways()), desk.files("queue add", {
        "model": "large", "brief": "Round the sums"})
    unknown = desk.files("something new", {}, shown=("a line", "  another"))
    file = desk.files("guidelines except", {"about": {**ON_RULE, "path": "src/letters.py", "covers": "file"}},
                      given=ways("file"))
    layers = desk.files("guidelines loosen", {"about": {"map": "layers", "level": "warn"}},
                        given=ways("warn", shape="a layer's rule"))
    pattern = desk.files("guidelines except", {"about": {**ON_RULE, "path": "src/letters/**", "covers": "pattern"}},
                         given=ways(None))
    route = desk.files("queue add", {
        "ref": "Send the invoice again", "brief": "Send the invoice again.\nThe one of May.",
        "words": True, "methodology": "none", "place": "next", "model": None})
    ended = desk.files("queue model", {"model": "large"})
    desk.now += 12 * 60
    found = {"open": desk.look(one), "model": desk.look(model), "unknown": desk.look(unknown),
             "layers": desk.look(layers), "pattern": desk.look(pattern),
             "route": desk.look(route)}
    desk.rp_id, name = None, desk.rp_id
    found["plain"] = desk.look(one)
    desk.rp_id = name
    found["signed"] = desk.sign(one)
    found["declined"] = desk.decline(model, "Not tonight.")
    found["instead"] = desk.decline(file, "Only this once.", "once")
    desk.now += 24 * 3600
    found["ended"] = desk.look(ended)
    return found


def _signers(desk: Desk) -> Mapping[str, contract.Signers]:
    desk.sign(desk.files(given=ways()))
    found = {"one": desk.ask(contract.GET_SIGNERS)}
    desk.now += 60
    new = waiting(desk)
    desk.now += 3 * 60
    found["waiting"] = desk.ask(contract.GET_SIGNERS)
    found["approved"] = desk.ask(contract.POST_APPROVE, desk.given(new.ask))
    desk.rp_id = None
    found["plain"] = desk.ask(contract.GET_SIGNERS)
    return found


def _changes(desk: Desk) -> Mapping[str, Any]:
    desk.registers("Ada", "lost")

    def begin() -> Any:
        return desk.ask(contract.POST_REMOVE, contract.Removing(desk.keys["lost"].key_id))

    gone = desk.ask(contract.POST_REMOVAL_STOP, contract.Stopping(begin().turn))
    asks = begin()
    desk.ask(contract.POST_REMOVAL_SIGN, desk.given(asks.ask))
    return {"declined": gone, "asks": asks,
            "removed": desk.ask(contract.GET_REMOVAL, turn=asks.turn)}


def _without_chance(whole: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The same, with a made-up number for each number, in the order they come."""
    seen: dict[str, str] = {}

    def made_up(found: re.Match[str]) -> str:
        text = found[0]
        if text not in seen:
            seen[text] = f"{len(seen) + 1:x}".rjust(len(text), "0")
        return seen[text]

    return json.loads(_CHANCE.sub(made_up, json.dumps(whole, ensure_ascii=False)))


def text_of(whole: Mapping[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()
