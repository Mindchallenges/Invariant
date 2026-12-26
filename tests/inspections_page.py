"""A Mac with landings, for the tests of the inspections (ADR-045 I26B), and the recorder of
what it answers.

The landings are files as a landing writes them, read by the real reader
(``oracle/reviews.ReviewReader``) and lent as the command line lends them
(``cli/review_wiring``), so no stand-in can part from either. A finding is sent back through the
host's own routes over ``RemoteActions``, whose runner is a recorder:

    PYTHONPATH=src:tests python -m inspections_page

writes the app's answers. ``test_oracle_inspections`` records again and compares. Nothing of this
Mac is read or written.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit

from test_adr_040_reviews import _write
from test_oracle_reads import DAY, HOUR, NOW
from test_oracle_web_actions import PHONE

from invariant.cli import review_wiring
from invariant.core.errors import StateError
from invariant.core.home import HOME_ENV
from invariant.core.plainwords import plain
from invariant.core.queue import DONE, QUEUED, Entry, Queue, write_queue
from invariant.core.verdicts import followup_brief, followup_title
from invariant.oracle import actionroutes, inspections, reviews
from invariant.oracle.actions import Actions, RecordingRunner
from invariant.oracle.appapi import AppFront, Offered
from invariant.oracle.contract import actions as acting
from invariant.oracle.contract import reviews as contract
from invariant.oracle.contract.check import check
from invariant.oracle.contract.core import document
from invariant.oracle.exchange import Request
from invariant.oracle.reads import Project, Reads, Usage
from invariant.oracle.webactions import AuditLog, RemoteActions

TARGET = Path(__file__).parents[1] / "oracle-app/src/plugins/reviews/tests/recorded.json"
#: The noon they are written at. ``NOW`` is noon where the test runs.
NOON = 1797422400.0
COMMIT = "4f0c1a7be2d94c60a1b5d3e8f7a6c5b4d3e2f1a0"
#: For a landing whose commit is its own, as every landing's is.
OWN: str = "its own"
SECRET = "correct-horse-battery"
#: The house rules of the made-up projects, by their ids.
TITLES = {
    "parts.one-job": "Each part has one job", "tests.first": "A new test fails first",
    "docs.before-code": "The documents come first", "ui.says-what": "Each screen says what is asked",
    "code.names": "Names are whole words", "money.no-float": "No sum is a float",
    "code.small": "Files stay small", "ui.mockup": "A new screen is drawn first"}
AGENT = {"agent": "guideline-judge", "model": "model-x"}


def judged(rule: str, status: str = "pass", note: str | None = "Each screen has one job.",
           **more: Any) -> dict[str, Any]:
    """What an agent found by one house rule, as a landing keeps it."""
    return {"rule": rule, "status": status, "note": note, "citations": [], "tests": [],
            "na_condition": None, **AGENT, **more}


def cited(rule: str, status: str = "pass", **more: Any) -> dict[str, Any]:
    """One whose words are technical, with the lines it names."""
    return judged(rule, status, "src/rates.py 12 reads them, and tests/test_rates.py holds it.",
                  citations=[{"path": "src/rates.py", "lines": [12, 40]}],
                  tests=["tests/test_rates.py::test_reads"], **more)


def excepted(*rules: str) -> dict[str, Any]:
    """A landing's record in which each of ``rules`` is broken at a place that is allowed."""
    return {"gates": [{"findings": [
        {"status": "excepted", "rule": rule, "citations": [{"path": f"src/{n}.py", "lines": None}]}
        for n, rule in enumerate(rules)]}]}


def passed(*rules: str) -> dict[str, Any]:
    """One that spent a one-time pass for each of ``rules``."""
    return {"grants": [{"guideline": rule, "outcome": "spent"} for rule in rules]}


def _commit(sid: str, commit: str | None) -> str | None:
    if commit != OWN:
        return commit
    return COMMIT if sid == "s1" else hashlib.sha1(sid.encode()).hexdigest()


class LandedMac:
    """Projects with landings, read as the command line reads them."""

    def __init__(self, folder: Path, *names: str) -> None:
        self.folder = folder
        self.settings: dict[str, reviews.ProjectSettings] = {}
        self.names = names or ("Billing",)
        self.torn: list[str] = []
        self.down = False
        self.queues: dict[str, list[Entry]] = {}
        for name in self.names:
            self.project(name)
        self.reader = reviews.ReviewReader(clock=lambda: NOW, settings=self._settings)
        lent = inspections.Lent(**review_wiring.lent(self.reader, self.document))
        self.feature = inspections.contribution(self.reads, lent)
        self.runner = RecordingRunner(status=0, output="filed\n")
        self.home = folder / "home"
        self.remote = RemoteActions(
            Actions(runner=self.runner, environ=dict, strip=lambda env: env), self.document,
            AuditLog(self.home, clock=lambda: NOW), clock=lambda: NOW, timer=lambda: 0.0,
            spawn=lambda work: work(), token=lambda: "t1", reviews=self.reader,
            private=lambda root, text: (SECRET,) if SECRET in text else ())
        self.front = AppFront(
            None, [self.feature.routes, actionroutes.group(self.remote, reads=self.reads)],
            offered=lambda: Offered(False, False, None), own_page=lambda headers: True,
            body_cap=4096, clock=lambda: NOW)

    # -- what the machine says ---------------------------------------------------------------

    def project(self, name: str, days: int = 14, titles: Mapping[str, str] = TITLES,
                error: str | None = None, backlog: bool = True) -> None:
        self.settings[name] = reviews.ProjectSettings(
            self.folder / name, days, self.folder / f"{name}.json", {} if error else dict(titles),
            error, backlog)

    def _settings(self, root: str) -> reviews.ProjectSettings:
        name = root.removeprefix("/work/")
        if name in self.torn:
            raise StateError(f"{root}/config.yaml is torn")
        return self.settings[name]

    def document(self) -> dict[str, Any]:
        if self.down:
            raise StateError("the disk is gone")
        return {"now": NOW, "projects": [
            {"project": {"key": f"/k/{name}", "name": name, "root": f"/work/{name}"}, "rows": []}
            for name in self.names]}

    def reads(self) -> Reads:
        return Reads(NOW, tuple(Project(f"/k/{name}", name, n)
                                for n, name in enumerate(self.names)), Usage(None, None))

    def land(self, *verdicts: Mapping[str, Any], sid: str = "s1", of: str = "Billing",
             ago: float = 2 * HOUR, name: str | None = "round-the-sums",
             task: str | None = None, commit: str | None = OWN,
             records: Sequence[Mapping[str, Any]] = (), forced: Sequence[str] = (),
             spent: Sequence[str] = ()) -> str:
        """A landing on record; its key. ``records`` are what its landing kept of the house
        rules, ``forced`` the checkpoints it was let past and ``spent`` the one-time passes its
        session used."""
        evidence: dict[str, Any] = {"verdicts": list(verdicts),
                                    "guidelines_landings": list(records)}
        if (landed := _commit(sid, commit)) is not None:
            evidence["landed"] = {"commit": landed, "at": NOW - ago}
        past = [{"from": "a", "to": "b", "gates": [gate]} for gate in forced]
        _write(self.folder / of, sid, {
            "id": sid, "name": name and f"{name}-{sid}", "state": "torn_down",
            "history": [{"from": "reviewed", "to": "merged"}], "heartbeat": NOW - ago,
            "landing": None, "overrides": [{"rule": rule, "one_shot": True} for rule in spent]},
            {"current": {"state": "committed", "task": task, "evidence": evidence,
                         "finished": NOW - ago, "overrides": past}, "completed": []},
            mtime=NOW - ago)
        return f"/k/{of}|{sid}"

    def sent_back(self, *rules: str, sid: str = "s1", of: str = "Billing", state: str = QUEUED,
                  commit: str | None = OWN) -> None:
        """The follow-up of each on the project's line, as the command puts it there."""
        entries = self.queues.setdefault(of, [])
        for rule in rules:
            title = followup_title(rule, _commit(sid, commit), sid)
            item = f"IDEA_{len(entries) + 1}"
            entries.append(Entry(id=f"Q{len(entries) + 1}", ref=item, state=state,
                                 brief=followup_brief(rule, title, item, "It has two.")))
        self._line(of)

    def followed_up(self, of: str = "Billing") -> None:
        """Every follow-up of the project has landed."""
        for entry in self.queues[of]:
            entry.state = DONE
        self._line(of)

    def _line(self, of: str) -> None:
        path = self.folder / f"{of}.json"
        write_queue(path, Queue(entries=self.queues[of], next=len(self.queues[of]) + 1))
        # Parsed once a change, which is told by its time.
        self.written = getattr(self, "written", NOW) + 1
        os.utime(path, (self.written, self.written))

    def torn_line(self, of: str = "Billing") -> None:
        (self.folder / f"{of}.json").write_text("{", encoding="utf-8")

    # -- the app's door ------------------------------------------------------------------------

    def ask(self, path: str, status: int = 200, feature: Any = contract.FEATURE,
            **query: str) -> Any:
        """The data of a ``GET``, held to the schema, or the sentence of a refusal."""
        return self._data(Request("GET", f"/api/v1{path}?{urlencode(query)}", {}), status, feature)

    def _data(self, request: Request, status: int, feature: Any) -> Any:
        target = urlsplit(request.path)
        response = self.front.answer(request, request.headers, target, PHONE)
        body = json.loads(response.body)
        assert response.status == status, body
        assert response.header("content-encoding") is None
        if status >= 400:
            assert plain(body["error"]) and body["error"].endswith(".")
            return body["error"]
        written = document(feature)
        route = next(r for r in written["x-routes"]
                     if r["path"] == target.path and r["method"] == request.method)
        check(body["data"], {**route["answer"], "$defs": written["$defs"]})
        return body["data"]

    def list(self) -> Any:
        return self.ask("/inspections")

    def landing(self, key: str = "/k/Billing|s1", status: int = 200) -> Any:
        return self.ask("/landing", status, id=key)

    def finding(self, key: str = "/k/Billing|s1") -> Any:
        (group,) = self.landing(key)["groups"]
        (found,) = group["findings"]
        return found

    def confirm(self, key: str, note: str) -> Any:
        return self.ask("/confirm", 200, acting.FEATURE, key=key, note=note)

    def act(self, key: str, nonce: str, status: int = 200) -> Any:
        return self._data(Request("POST", "/api/v1/act", {
            "origin": "own", "content-type": "application/json"},
            json.dumps({"key": key, "nonce": nonce}).encode()), status, acting.FEATURE)


# -- what the app's tests read ---------------------------------------------------------------------

RULES = tuple(TITLES)
#: One landing with every way a finding can stand but the ones of a project without a backlog.
WHOLE = (
    judged("parts.one-job", note="Each screen has one job."),
    judged("tests.first", "fail", "The test came after the code."),
    judged("money.no-float", "fail", "One sum is still a float."), cited("money.no-float"),
    judged("code.names", note=None, agent=None, model=None), cited("code.small"),
    judged("docs.before-code"), judged("ui.mockup", "na", "No screen is new.",
                                      na_condition="no_new_screen"))


def many(mac: LandedMac) -> None:
    """Landings of every kind, over several days."""
    mac.project("Website", titles={})
    mac.project("Letters", days=30, error="line 3 is no rule")
    mac.land(*WHOLE, records=[passed("ui.says-what")])
    mac.land(judged("tests.first", "fail"), judged("code.names", "fail"), sid="s2", ago=3 * HOUR,
             name="print-the-letters")
    mac.land(judged("code.names"), sid="s3", ago=4 * HOUR, name="bill-by-date")
    mac.sent_back("code.names", sid="s3")
    mac.land(judged("code.names"), sid="s4", ago=5 * HOUR, name="send-reminders",
             forced=["docs.updated"])
    mac.land(judged("code.names"), judged("ui.mockup", "na"), sid="s5", ago=6 * HOUR,
             name="a-menu-for-the-shop", of="Website")
    mac.land(sid="s6", ago=DAY, name="tidy-the-shelves", of="Website", commit=None)
    mac.land(judged("code.names"), sid="s7", ago=DAY + HOUR, name="draw-the-shelves")
    mac.land(judged("code.names"), sid="s8", ago=9 * DAY, name="a-new-head", of="Letters")


def record(folder: Path) -> dict[str, Any]:
    """Every answer, by its name."""
    def mac(name: str, *names: str) -> LandedMac:
        return LandedMac(folder / name, *names)

    full = mac("many", "Billing", "Website", "Letters", "Gone")
    many(full)
    full.torn.append("Gone")
    quiet, down, bare = mac("quiet"), mac("down"), mac("bare")
    quiet.land(judged("code.names"))
    down.torn.append("Billing")
    bare.land()
    lists = {"many": full.list(), "none": mac("none").list(), "quiet": quiet.list(),
             "unread": down.list()}
    whole = mac("whole")
    whole.land(*WHOLE, records=[passed("ui.says-what")])
    landings = {"whole": whole.landing(), "bare": bare.landing()}
    back = landings["whole"]["groups"][1]["findings"][0]["back"]
    asked = whole.confirm(back, "It has two.")
    sheet = {"asks": asked, "private": whole.confirm(back, f"It is {SECRET}."),
             "done": whole.act(back, asked["nonce"])}
    whole.sent_back("parts.one-job")
    landings["back"] = whole.landing()
    whole.project("Billing", backlog=False)
    whole.reader._found.clear()
    whole.queues["Billing"].clear()
    whole._line("Billing")
    landings["no_backlog"] = whole.landing()
    gone = whole.landing("/k/Billing|s9", 404)
    whole.torn.append("Billing")
    whole.reader._found.clear()
    return _moved({"lists": lists, "landings": landings, "sheet": sheet,
                   "refused": {"gone": gone, "unread": whole.landing(status=503)}})


def _moved(value: Any) -> Any:
    """Every time as it is at :data:`NOON`."""
    if isinstance(value, list):
        return [_moved(one) for one in value]
    if isinstance(value, dict):
        return {key: one + NOON - NOW if key in ("at", "expires") and one is not None
                else _moved(one) for key, one in value.items()}
    return value


def text_of(whole: dict[str, Any]) -> str:
    return json.dumps(whole, ensure_ascii=False, indent=1) + "\n"


def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        # Before anything asks for a home: it is never the user's.
        os.environ[HOME_ENV] = str(Path(folder) / "home")
        TARGET.parent.mkdir(exist_ok=True)
        TARGET.write_text(text_of(record(Path(folder))), encoding="utf-8")


if __name__ == "__main__":
    main()
