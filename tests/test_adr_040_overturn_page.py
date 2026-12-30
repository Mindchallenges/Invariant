"""ADR-040 increment 4, D9 (ruling 6): Overturn… on a landing (the Reviews screen since ADR-043 inc 3).

The page's half. Its key, which verdicts offer it and the step
(``oracle/reviewactions``); the confirm and the action over the landing read
again through the ``Reviews`` port, the note bound into the nonce
(``oracle/webactions``); the words (``oracle/panel``); the routes
(``oracle/web``); the composition (``cli/main``); and the real script: the
pill, the note field and the confirm it opens. The page writes nothing itself:
the step is ``invariant guidelines verdicts overturn`` on the Mac.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import urllib.parse

import pytest
from test_adr_043_reviews_page import _OPEN_REVIEWS, _READ, _STORAGE, _state
from test_oracle_web import ENGINE, TS4, Clock, _loaded, _script
from test_oracle_web_actions import ORIGIN, PHONE, TABLET
from test_oracle_webpage import _HELPERS, _PRELUDE

from invariant.oracle import panel, reviews, webactions
from invariant.oracle.actions import Actions, RecordingRunner
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.web import Request, WebApp
from invariant.oracle.webactions import AUDIT_FILE, AuditLog, RemoteActions

NOW = 1_792_640_000.0
NOTE = "two handles stay open on the retry path"
KEY = "K|review:overturn:s1:solid.open-closed"

_RAW = [
    {"rule": "solid.open-closed", "status": "pass", "note": "a strategy",
     "citations": [{"path": "src/a.py", "lines": [3, 9]}], "tests": [], "na_condition": None,
     "agent": "guideline-judge", "model": "model-x"},
    {"rule": "docs.design-before-code", "status": "fail", "note": "docs after code",
     "citations": [], "tests": [], "na_condition": None},
    {"rule": "solid.liskov-substitution", "status": "pass", "citations": [], "tests": [],
     "na_condition": None},
    {"rule": "solid.liskov-substitution", "status": "na", "citations": [], "tests": [],
     "na_condition": "no_implementation"},
    {"rule": "layers.entities-depends-inward", "status": "fail", "note": "user's call",
     "citations": [], "tests": [], "na_condition": None, "overturned": "pass"},
]
VIEWS = [reviews.verdict_view(v) for v in _RAW]


def _ra():
    """``oracle/reviewactions``, imported where a test asks for it."""
    return importlib.import_module("invariant.oracle.reviewactions")


class FakeReviews:
    def __init__(self, verdicts=VIEWS):
        self.found = verdicts
        self.asked: list[str] = []

    def read(self, document):
        return {"now": NOW, "days": 14, "landings": [], "errors": []}

    def verdicts(self, document, landing):
        self.asked.append(landing)
        return self.found


def _doc(root="/r"):
    return {"now": NOW, "projects": [{"project": {"key": "K", "name": "Heap", "root": root},
                                      "rows": []}]}


# -- the key, the offers and the step (oracle/reviewactions) ---------------------------------


class TestTheKey:
    def test_it_round_trips(self):
        ra = _ra()
        key = ra.action_key("K", "s1", "solid.open-closed")
        assert key == KEY
        assert ra.parse_key(key) == ("K", "s1", "solid.open-closed")
        assert ra.job_row(key) == "K|review:s1"

    def test_a_job_says_whose_landing_it_is_of(self):
        ra = _ra()
        assert ra.job_project(ra.job_row(KEY)) == "K"
        assert ra.job_project("K|session:s1") is None and ra.job_project("review:s1") is None

    @pytest.mark.parametrize("key", [
        "K|chain:pause", "K|review:overturn:s1", "K|review:other:s1:r", "review:overturn:s:r",
        "K|review:overturn::r", "K|review:overturn:s1:",
    ])
    def test_anything_else_is_not_an_overturn(self, key):
        assert _ra().parse_key(key) is None


class TestTheOffers:
    def test_the_latest_pass_or_na_of_each_rule(self):
        assert _ra().offers("K", "s1", VIEWS) == [
            KEY, None, None, "K|review:overturn:s1:solid.liskov-substitution", None]

    @pytest.mark.parametrize("followed, offered", [(False, True), (True, False), (None, False)])
    def test_not_one_whose_follow_up_is_open_or_may_be(self, followed, offered):
        """The command refuses a second one (ADR-045 I26B)."""
        found = [{**v, "followed": followed} for v in VIEWS]
        assert (_ra().offers("K", "s1", found)[0] == KEY) is offered


class TestTheStep:
    def test_it_is_the_command_in_the_projects_root(self):
        found = FakeReviews()
        derived = _ra().derive(found, _doc(), KEY, f"  {NOTE} ")
        assert found.asked == ["K|s1"]
        assert derived.argv == ("invariant", "guidelines", "verdicts", "overturn", "s1",
                                "solid.open-closed", "--note", NOTE)
        assert derived.cwd == "/r" and derived.name == "Heap"
        assert derived.facts == {"rule": "solid.open-closed", "title": "solid.open-closed",
                                 "session": "s1", "note": NOTE}

    def test_its_facts_carry_the_rules_title_the_read_gave(self):
        titled = [{**v, "title": "Open/closed"} if v["rule"] == "solid.open-closed" else v
                  for v in VIEWS]
        derived = _ra().derive(FakeReviews(titled), _doc(), KEY, NOTE)
        assert derived.facts["title"] == "Open/closed"
        words = panel.overturn_confirm_words(derived.name, derived.facts, derived.argv,
                                             derived.cwd, now=NOW)
        assert words["title"] == "Overturn the verdict on Open/closed?"
        assert "solid.open-closed" not in words["title"] + words["sentence"]
        assert "solid.open-closed" in words["command"]

    @pytest.mark.parametrize(("note", "why"), [
        ("", "write why, so the session can act on it"),
        ("a\nb", "the note is more than one line"),
        ("x" * 281, "the note is 281 characters; at most 280"),
    ])
    def test_a_note_it_cannot_take(self, note, why):
        assert why in _ra().derive(FakeReviews(), _doc(), KEY, note)

    def test_something_private_in_the_note_is_found_before_it_is_confirmed(self):
        """By the project's own patterns (ADR-045 I26B), and never repeated in the reason."""
        asked = []

        def private(root, text):
            asked.append((root, text))
            return ("555-0100",)

        why = _ra().derive(FakeReviews(), _doc(), KEY, " call 555-0100 ", private)
        assert why == "something private is in the note; nothing is offered"
        assert [(str(root), text) for root, text in asked] == [("/r", "call 555-0100")]
        assert _ra().derive(FakeReviews(), _doc(), KEY, NOTE, lambda root, text: ()).argv

    def test_a_verdict_no_longer_offered(self):
        key = "K|review:overturn:s1:docs.design-before-code"
        assert "not one to overturn" in _ra().derive(FakeReviews(), _doc(), key, NOTE)

    @pytest.mark.parametrize("followed, why", [
        (True, "is overturned already"), (None, "queue cannot be read")])
    def test_one_whose_follow_up_is_open_or_may_be_says_so(self, followed, why):
        found = FakeReviews([{**v, "followed": followed} for v in VIEWS])
        said = _ra().derive(found, _doc(), KEY, NOTE)
        assert why in said and said.endswith("; nothing is offered")

    def test_a_landing_out_of_the_window(self):
        assert "not in the window" in _ra().derive(FakeReviews(None), _doc(), KEY, NOTE)

    def test_a_project_not_registered(self):
        document = {"now": NOW, "projects": []}
        assert "not registered" in _ra().derive(FakeReviews(), document, KEY, NOTE)

    def test_not_an_overturn_key(self):
        assert "not an overturn" in _ra().derive(FakeReviews(), _doc(), "K|chain:pause", NOTE)


# -- the words (oracle/panel) ---------------------------------------------------------------


class TestTheWords:
    def test_each_verdict_carries_its_offer_and_an_overturn_its_byline(self):
        shown = panel.landing_verdicts(VIEWS, _ra().offers("K", "s1", VIEWS))
        offered = [v["overturn"] for v in shown["passed"]["rows"] if v["overturn"]]
        assert offered == [KEY, "K|review:overturn:s1:solid.liskov-substitution"]
        assert all(v["overturn"] is None for v in shown["failed"]["cards"])
        assert shown["failed"]["cards"][-1]["lines"] == ["Overturned by the user"]
        assert shown["passed"]["rows"][0]["lines"] == ["Judged by guideline-judge"]

    def test_without_offers_nothing_is_offered(self):
        shown = panel.landing_verdicts(VIEWS)
        assert shown["offered"] is False
        assert all(v["overturn"] is None for v in shown["passed"]["rows"])

    def test_the_verdict_view_says_who_overturned(self):
        assert VIEWS[-1]["by"] == "user" and VIEWS[0]["by"] is None

    def test_the_confirm_words(self):
        derived = _ra().derive(FakeReviews(), _doc(), KEY, NOTE)
        words = panel.overturn_confirm_words(derived.name, derived.facts, derived.argv,
                                             derived.cwd, now=NOW)
        assert words["title"] == "Overturn the verdict on solid.open-closed?"
        assert words["sentence"] == (
            "Files a follow-up for solid.open-closed in Heap with your note and the "
            "verdict's citations, and queues it at the head, to run on its own. Nothing "
            "else changes.")
        assert words["button"] == "Overturn"
        assert words["command"].startswith("invariant guidelines verdicts overturn s1 ")
        assert words["destructive"] is False

    def test_the_result_names_the_deed(self):
        argv = ["invariant", "guidelines", "verdicts", "overturn", "s1", "r", "--note", "x"]
        assert panel.step_words(argv).run == "Overturn"

    def test_the_deed_is_a_row_of_the_step_table(self):
        """``step_words`` maps the overturn as it maps every command."""
        assert (("guidelines", "verdicts", "overturn"), "overturn") in panel._COMMANDS
        argv = ["invariant", "guidelines", "verdicts", "overturn", "s1", "r", "--note", "x"]
        assert panel.step_words(argv) is panel._STEPS["overturn"]

    def test_the_page_words(self):
        for key in ("review_overturn", "review_overturn_note", "review_overturn_empty",
                    "review_overturn_hint", "review_overturned_by"):
            assert panel.WORDS[key]


# -- the confirm and the action (oracle/webactions) -----------------------------------------


class World:
    def __init__(self, tmp_path):
        self.home = tmp_path / "home"
        self.home.mkdir()
        self.root = tmp_path / "proj"
        self.root.mkdir()
        self.clock = Clock(NOW)
        self.runner = RecordingRunner(status=0, output="filed IDEA_9\n")
        self.actions = Actions(runner=self.runner, environ=lambda: {"PATH": "/bin"},
                               strip=lambda env: env)
        self.reviews = FakeReviews()
        self.document = _doc(str(self.root))
        self.tokens = iter(f"tok{n:04d}" for n in range(10_000))
        self.remote = RemoteActions(
            self.actions, lambda key: json.loads(json.dumps(self.document)),
            AuditLog(self.home, clock=self.clock), clock=self.clock, timer=self.clock,
            spawn=lambda work: work(), token=lambda: next(self.tokens), reviews=self.reviews)

    def audit(self):
        path = self.home / AUDIT_FILE
        return [json.loads(line) for line in path.read_text().splitlines()]


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


class TestTheAction:
    def test_the_confirm_binds_the_note_and_the_act_runs_the_command(self, world):
        shown = world.remote.confirm(PHONE, KEY, NOTE)
        assert shown.status == 200, shown.body
        assert shown.body["words"]["title"] == "Overturn the verdict on solid.open-closed?"
        assert shown.body["subject"] == "Heap"
        answer = world.remote.act(PHONE, KEY, shown.body["nonce"])
        assert answer.status == 202, answer.body
        argv, cwd, _ = world.runner.calls[0]
        assert argv[-2:] == ("--note", NOTE) and cwd == str(world.root)
        assert answer.body["job"]["row"] == "K|review:s1"
        assert [e["event"] for e in world.audit()] == ["start", "done"]

    def test_a_verdict_superseded_since_the_confirm_is_a_409(self, world):
        nonce = world.remote.confirm(PHONE, KEY, NOTE).body["nonce"]
        world.reviews.found = [*VIEWS, dict(VIEWS[0], status="fail")]
        answer = world.remote.act(PHONE, KEY, nonce)
        assert answer.status == 409 and "not one to overturn" in answer.body["error"]
        assert world.runner.calls == []

    def test_a_note_refused_at_the_confirm_offers_no_deed(self, world):
        body = world.remote.confirm(PHONE, KEY, "").body
        assert body["nonce"] is None and "write why" in body["refused"]

    def test_something_private_gets_no_nonce_and_reaches_no_record(self, world):
        world.remote.private = lambda root, text: ("555-0100",) if "555" in text else ()
        body = world.remote.confirm(PHONE, KEY, "call 555-0100").body
        assert body["nonce"] is None and "private" in body["refused"]
        assert "555" not in json.dumps(body) and world.runner.calls == []
        assert not (world.home / AUDIT_FILE).exists()
        assert world.remote.confirm(PHONE, KEY, NOTE).body["nonce"]

    def test_a_project_whose_patterns_cannot_be_read_offers_nothing(self, world):
        def torn(root, text):
            raise webactions.StateError("torn")

        world.remote.private = torn
        body = world.remote.confirm(PHONE, KEY, NOTE).body
        assert body["nonce"] is None and "could not be looked through" in body["refused"]

    def test_the_nonce_is_the_devices_and_the_verdicts(self, world):
        nonce = world.remote.confirm(PHONE, KEY, NOTE).body["nonce"]
        assert world.remote.act(TABLET, KEY, nonce).status == 403
        other = "K|review:overturn:s1:solid.liskov-substitution"
        nonce = world.remote.confirm(PHONE, KEY, NOTE).body["nonce"]
        assert world.remote.act(PHONE, other, nonce).status == 403
        assert world.runner.calls == []

    def test_a_nonce_that_did_not_confirm_an_overturn_runs_nothing(self, world):
        confirm = world.remote.confirms.bind(PHONE.id, KEY, ("run", ("invariant",)))
        answer = world.remote.act(PHONE, KEY, confirm.nonce)
        assert answer.status == 403 and "not an overturn" in answer.body["error"]
        assert world.runner.calls == []

    def test_without_the_reviews_port_there_is_no_overturn(self, world):
        world.remote.reviews = None
        assert world.remote.confirm(PHONE, KEY, NOTE).status == 404

    def test_a_failed_read_is_a_503(self, world):
        world.remote.fresh = lambda key: (_ for _ in ()).throw(OSError("disk"))
        assert world.remote.confirm(PHONE, KEY, NOTE).status == 503

    def test_one_overturn_per_landing_at_a_time(self, world):
        world.remote.spawn = lambda work: None
        first = world.remote.confirm(PHONE, KEY, NOTE).body["nonce"]
        other = "K|review:overturn:s1:solid.liskov-substitution"
        second = world.remote.confirm(PHONE, other, NOTE).body["nonce"]
        assert world.remote.act(PHONE, KEY, first).status == 202
        answer = world.remote.act(PHONE, other, second)
        assert answer.status == 409 and "already running" in answer.body["error"]

    def test_an_audit_that_cannot_be_written_runs_nothing(self, world, monkeypatch):
        def refuse(entry):
            raise webactions.StateError("read-only")
        monkeypatch.setattr(world.remote.audit, "record", refuse)
        nonce = world.remote.confirm(PHONE, KEY, NOTE).body["nonce"]
        assert world.remote.act(PHONE, KEY, nonce).status == 503
        assert world.runner.calls == []


# -- the routes (oracle/web) and the composition (cli/main) ----------------------------------


def _get(app, path, token):
    return app.handle(Request("GET", path, {"host": f"{TS4}:7341",
                                            "cookie": f"{COOKIE_NAME}={token}"}, b""))


def _post(app, token, body):
    headers = {"host": f"{TS4}:7341", "content-type": "application/json", "origin": ORIGIN,
               "cookie": f"{COOKIE_NAME}={token}"}
    return app.handle(Request("POST", "/api/act", headers, json.dumps(body).encode()))


class TestOverHttp:
    def _app(self, world, tmp_path, remote=True):
        store = DeviceStore(tmp_path / "devhome")
        app = WebApp(store, lambda: _loaded(world.document), [TS4], clock=Clock(),
                     nonce=lambda: "N0NCE", remote=world.remote if remote else None,
                     reviews=world.reviews)
        _, token = store.redeem(store.issue("phone", ttl=300).code)
        return app, token

    def test_an_opened_card_offers_and_the_page_overturns(self, world, tmp_path):
        app, token = self._app(world, tmp_path)
        read = json.loads(_get(app, "/api/review?id=K%7Cs1", token).body)
        assert read["offered"] is True
        key = read["passed"]["rows"][0]["overturn"]
        assert key == KEY
        query = "/api/confirm?row=" + urllib.parse.quote(key) + "&note=" + urllib.parse.quote(NOTE)
        shown = json.loads(_get(app, query, token).body)
        assert shown["nonce"], shown
        response = _post(app, token, {"row": key, "nonce": shown["nonce"]})
        assert response.status == 202, response.body
        assert world.runner.calls[0][0][-1] == NOTE

    def test_a_read_only_page_offers_nothing(self, world, tmp_path):
        app, token = self._app(world, tmp_path, remote=False)
        read = json.loads(_get(app, "/api/review?id=K%7Cs1", token).body)
        assert read["offered"] is False
        assert all(v["overturn"] is None for v in read["passed"]["rows"])

    def test_oracle_web_hands_remote_actions_the_review_reader(self, monkeypatch, tmp_path):
        from types import SimpleNamespace

        from invariant.cli import main as cli_main

        monkeypatch.setattr(cli_main, "_oracle_actions", lambda: None)
        monkeypatch.setattr(cli_main, "_oracle_starter", lambda index: None)
        monkeypatch.setattr(cli_main, "_oracle_chain_reader", lambda index: None)
        reader = FakeReviews()
        remote = cli_main._oracle_remote(SimpleNamespace(home=tmp_path), dict, reader)
        assert isinstance(remote, RemoteActions) and remote.reviews is reader


# -- the real script -----------------------------------------------------------------------------

pytestmark_page = pytest.mark.skipif(ENGINE is None, reason="no JavaScript engine runs here")


def _run(answers: dict, case: str) -> dict:
    harness = (_PRELUDE + _STORAGE + f"answers = {json.dumps(answers)};\n" + _script()
               + _HELPERS + "(async () => {\n  await settle();\n" + case
               + "\n})().catch((err) => say({harness_error: String(err), "
                 "stack: String(err.stack)}));\n")
    out = subprocess.run([*ENGINE, harness], capture_output=True, text=True, timeout=60,
                         check=False)
    assert out.returncode == 0, out.stderr
    result = json.loads(out.stdout.strip().splitlines()[-1])
    assert "harness_error" not in result, result
    return result


_ANSWER = {"id": "K|s1", **panel.landing_verdicts(VIEWS, [KEY, None, None, None, None])}
#: A Worth a look card, then each of its passed rules opened in place.
_OPEN_FIRST = _OPEN_REVIEWS + r"""
  withClass(screen(), "review-card")[0].fire("click");
  await settle();
  for (let n = 0; n < withClass(screen(), "verdict-row").length; n += 1) {
    const row = withClass(screen(), "verdict-row")[n];
    row.open = true;
    row.fire("toggle");
    await settle();
  }
"""
_CONFIRM = {"row": KEY, "nonce": "N1", "refused": None, "lines": ["run x"], "kind": "run",
            "subject": "Heap", "expires_in": 120,
            "words": {"title": "Overturn the verdict on Open/closed?", "sentence": "Files…",
                      "button": "Overturn", "command": "invariant guidelines …",
                      "place": "In Heap", "cwd": "/r", "env": [], "launch": None,
                      "destructive": False, "deletes_heading": "", "deletes": [],
                      "checked": []}}


@pytestmark_page
class TestThePage:
    def test_an_offered_verdict_carries_the_button_and_the_others_none(self):
        result = _run({"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER]},
                      _OPEN_FIRST + r"""
  say({buttons: texts(screen(), "overturn-send"), fails: texts(screen(), "fail-card")});""")
        assert result["buttons"] == ["Overturn…"]
        assert "Overturned by the user" in result["fails"][-1]

    def test_the_note_opens_the_confirm_with_it(self):
        result = _run({"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER],
                       "/api/confirm": [200, _CONFIRM]}, _OPEN_FIRST + r"""
  const field = withClass(screen(), "overturn-note-input")[0];
  field.value = "  two handles stay open  ";
  field.fire("focus");
  field.fire("input");
  await refresh();
  const kept = withClass(screen(), "overturn-note-input").length;
  field.fire("blur");
  withClass(screen(), "overturn-send")[0].fire("click");
  await settle();
  say({kept: kept,
       fetched: fetched.filter((u) => u.startsWith("/api/confirm")),
       posted: posted.length});""")
        assert result["kept"] == 1
        assert result["fetched"] == [
            "/api/confirm?row=" + urllib.parse.quote(KEY, safe="") + "&note="
            + urllib.parse.quote("two handles stay open", safe="")]
        assert result["posted"] == 0

    def test_an_empty_note_asks_for_one_and_sends_nothing(self):
        result = _run({"/api/state": [200, _state(_READ)], "/api/review": [200, _ANSWER]},
                      _OPEN_FIRST + r"""
  withClass(screen(), "overturn-send")[0].fire("click");
  await settle();
  say({said: texts(screen(), "overturn-empty"),
       fetched: fetched.filter((u) => u.startsWith("/api/confirm")).length});""")
        assert result["said"] == ["Write why, so the session can act on it."]
        assert result["fetched"] == 0
