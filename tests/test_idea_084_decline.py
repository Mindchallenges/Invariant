# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""IDEA_084: a Decline on the oracle page ends a waiting signing request.

ADR-037 increment 8 (rulings 25 to 31, DEC_ADR_037_D29 to D34). The signing
home keeps a ruling's request declined (``core/signingstore``), the flow
answers ``Declined`` (``domains/signing``), the page takes the decline with
an optional note and no passkey and audits it (``oracle/signing``,
``oracle/web``, ``oracle/webpage``), every command that waits answers
``declined`` and writes nothing (``cli/main._signed``,
``cli/signed_entries``), a declined continuation runs on the default model
(``domains/queue``, ``cli/session_next``), and the agents act on the note
(``data/agents``). The phone is ``webauthn_fake``'s passkey, declining from
the sleep seam.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

import pytest
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    OCP,
    no_terminal,
    repo,
    run,
    toy,
)
from test_adr_037_oracle_signing import (
    HOST,
    _drive,
    _needs_engine,
    _post,
    _request,
    _signing_state,
)
from test_adr_037_signed_rulings import _config, _log, _signer
from test_guidelines_domain import RULESET_REL
from test_idea_087_signed_model_entries import (  # noqa: F401 - the fixtures
    FakeModels,
    _domain,
    _queue,
    _record,
    project,
)
from test_oracle_web import TS4, Clock, _loaded, _paired, _served
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli_main
from invariant.core import queue as queue_record
from invariant.core.manifest import Manifest
from invariant.core.signing import (
    REQUEST_HOURS,
    VERDICTS,
    Assertion,
    Confirmation,
    Decline,
    SigningDeclined,
    SigningRefused,
)
from invariant.core.signingstore import SigningHome, signing_home
from invariant.core.store import JsonStore
from invariant.domains.signing import Declined, RulingSigning, Signed, Waiting
from invariant.oracle import panel
from invariant.oracle.devices import DeviceStore
from invariant.oracle.signing import SigningPage
from invariant.oracle.web import SIGNING_DECLINE_PATH, SIGNING_PATHS, WebApp, body_cap

NOW = 1_764_500_000


def _plan(command: str = "guidelines retire", question: str = "Retire it?") -> Confirmation:
    return Confirmation(command=command, project="example.org/acme/widgets", files=(),
                        shown=("retire a rule",), question=question, payload={"rule": "r"})


@pytest.fixture
def desk(tmp_path) -> SigningHome:
    return SigningHome(tmp_path / "signing")


def _filed(desk: SigningHome, auth: Authenticator, *, kind: str | None = None,
           now: int = NOW):
    extra = {} if kind is None else {"kind": kind}
    return desk.file(_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID, now=now, **extra)


# -- the signing home (core/signingstore, D29) ----------------------------------------------


class TestTheSigningHome:
    def test_a_decline_is_kept_with_its_note_and_the_request_is_not_spent(self, desk):
        auth = Authenticator()
        request = _filed(desk, auth)
        desk.decline(request.id, "use a narrower path", at=NOW + 5)
        assert desk.declined(request.id) == Decline(at=NOW + 5, note="use a narrower path")
        assert desk.request(request.id).spent is None
        assert not desk.nonce_spent(request.nonce)
        assert desk.find(request.digest, "owner").id == request.id
        assert desk.open_requests(NOW) == []

    def test_no_note_is_kept_as_none(self, desk):
        request = _filed(desk, Authenticator())
        desk.decline(request.id, None, at=NOW)
        assert desk.declined(request.id) == Decline(at=NOW, note=None)
        raw = json.loads((desk.root / "declines" / f"{request.id}.json").read_text())
        assert raw == {"at": NOW, "note": None}

    def test_an_undeclined_request_reads_none(self, desk):
        request = _filed(desk, Authenticator())
        assert desk.declined(request.id) is None
        assert desk.declined("not-an-id") is None

    def test_the_file_is_owner_only(self, desk):
        request = _filed(desk, Authenticator())
        desk.decline(request.id, "no", at=NOW)
        path = desk.root / "declines" / f"{request.id}.json"
        assert path.stat().st_mode & 0o077 == 0

    def test_a_declined_request_takes_no_signature(self, desk):
        auth = Authenticator()
        request = _filed(desk, auth)
        desk.decline(request.id, None, at=NOW)
        with pytest.raises(SigningRefused, match="declined"):
            desk.put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                               at=NOW)
        assert desk.signature(request.id) is None

    def test_a_signed_request_takes_no_decline(self, desk):
        auth = Authenticator()
        request = _filed(desk, auth)
        desk.put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                           at=NOW)
        with pytest.raises(SigningRefused, match="signed already"):
            desk.decline(request.id, None, at=NOW)
        assert desk.declined(request.id) is None

    @pytest.mark.parametrize("setup, why", [
        ("unknown", "no signing request"),
        ("verdicts", "verdict"),
        ("spent", "spent"),
        ("expired", "expired"),
        ("twice", "declined already"),
    ])
    def test_a_decline_is_refused(self, desk, setup, why):
        auth = Authenticator()
        request = _filed(desk, auth, kind=VERDICTS if setup == "verdicts" else None)
        at = NOW
        if setup == "spent":
            desk.spend(request, "sr-" + request.id)
        if setup == "expired":
            at = NOW + REQUEST_HOURS * 3600 + 1
        if setup == "twice":
            desk.decline(request.id, "first", at=NOW)
        rid = "abcdefabcdef" if setup == "unknown" else request.id
        with pytest.raises(SigningRefused, match=why):
            desk.decline(rid, "no", at=at)
        if setup == "twice":
            assert desk.declined(request.id).note == "first"


# -- the value and the refusal (core/signing, D31) --------------------------------------------


class TestTheRefusal:
    def test_it_is_a_refusal_carrying_the_request_and_the_note(self):
        refused = SigningDeclined("abcdefabcdef", "not this path")
        assert isinstance(refused, SigningRefused) and refused.exit_code == 1
        assert refused.request == "abcdefabcdef" and refused.note == "not this path"
        assert str(refused) == "declined on the oracle page: not this path"

    def test_with_no_note_it_says_so_plainly(self):
        refused = SigningDeclined("abcdefabcdef")
        assert refused.note is None and str(refused) == "declined on the oracle page"

    def test_the_decline_round_trips(self):
        assert Decline.from_dict({"at": 3, "note": "x"}) == Decline(3, "x")
        assert Decline.from_dict({"at": 3}) == Decline(3, None)
        assert Decline(3, "x").to_dict() == {"at": 3, "note": "x"}


# -- the flow (domains/signing, D29) ------------------------------------------------------------


class _Clock:
    def __init__(self, now: float = NOW) -> None:
        self.now = float(now)
        self.sleeps = 0
        self.then = None

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps += 1
        self.now += seconds
        if self.then is not None:
            self.then()


class _Log:
    def __init__(self) -> None:
        self.records: list = []

    def append(self, record) -> None:
        self.records.append(record)


def _flow(desk, auth, clock, notices, waits=None):
    return RulingSigning(desk, [_signer(auth)], notices.append, clock=clock, sleep=clock.sleep,
                         wait_seconds=60, waiting=None if waits is None else waits.append)


class TestTheFlow:
    def test_a_decline_during_the_wait_ends_it_with_the_note(self, desk):
        auth, clock, notices, log = Authenticator(), _Clock(), [], _Log()
        flow = _flow(desk, auth, clock, notices)

        def decline() -> None:
            for request in desk.open_requests(int(clock.now)):
                desk.decline(request.id, "say why", at=int(clock.now))

        clock.then = decline
        outcome = flow.confirm(_plan(), by="owner", log=log)
        assert isinstance(outcome, Declined) and outcome.note == "say why"
        assert clock.sleeps == 1 and log.records == [] and len(notices) == 1
        assert desk.request(outcome.request.id).spent is None

    def test_a_rerun_answers_declined_at_once_filing_and_announcing_nothing(self, desk):
        auth, clock, notices, waits = Authenticator(), _Clock(), [], []
        request = desk.file(_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID, now=NOW)
        desk.decline(request.id, None, at=NOW)
        outcome = _flow(desk, auth, clock, notices, waits).confirm(_plan(), by="owner",
                                                                  log=_Log())
        assert isinstance(outcome, Declined) and outcome.request.id == request.id
        assert outcome.note is None
        assert notices == [] and waits == [] and clock.sleeps == 0
        assert len(list((desk.root / "requests").iterdir())) == 1

    def test_after_the_expiry_it_files_afresh(self, desk):
        auth, notices = Authenticator(), []
        request = desk.file(_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID, now=NOW)
        desk.decline(request.id, "no", at=NOW)
        clock = _Clock(NOW + REQUEST_HOURS * 3600 + 1)
        outcome = _flow(desk, auth, clock, notices).confirm(_plan(), by="owner", log=_Log())
        assert isinstance(outcome, Waiting) and outcome.request.id != request.id
        assert len(notices) == 1

    def test_a_changed_plan_is_a_new_request(self, desk):
        auth, clock, notices = Authenticator(), _Clock(), []
        request = desk.file(_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID, now=NOW)
        desk.decline(request.id, "no", at=NOW)
        outcome = _flow(desk, auth, clock, notices).confirm(
            _plan(question="Retire it, narrowly?"), by="owner", log=_Log())
        assert isinstance(outcome, Waiting) and outcome.request.id != request.id

    def test_a_signature_still_wins_when_it_is_there(self, desk):
        auth, clock, notices, log = Authenticator(), _Clock(), [], _Log()
        request = desk.file(_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID, now=NOW)
        desk.put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                           at=NOW)
        outcome = _flow(desk, auth, clock, notices).confirm(_plan(), by="owner", log=log)
        assert isinstance(outcome, Signed) and len(log.records) == 1


# -- the page and its route (oracle/signing, oracle/web, D30) ------------------------------------


class _Audit:
    def __init__(self, fails: bool = False) -> None:
        self.lines: list[dict] = []
        self.fails = fails

    def __call__(self, line: dict) -> None:
        from invariant.core.errors import StateError

        self.lines.append(line)
        if self.fails:
            raise StateError("the audit log is full")


class _Device:
    id = "dev1"
    name = "phone"


def _page(desk, auth, audit=None, now=NOW):
    return SigningPage(desk, lambda: [_signer(auth)], clock=lambda: now, audit=audit)


class TestThePage:
    def test_a_decline_is_kept_audited_and_leaves_the_view(self, desk):
        auth, audit = Authenticator(), _Audit()
        request = _filed(desk, auth)
        page = _page(desk, auth, audit)
        assert [r["id"] for r in page.view(RP_ID)["requests"]] == [request.id]
        status, body = page.decline({"request": request.id, "note": "  not this path "},
                                    _Device())
        assert status == 200
        assert body == {"declined": True, "request": request.id, "note": "not this path"}
        assert desk.declined(request.id).note == "not this path"
        assert page.view(RP_ID)["requests"] == []
        assert audit.lines == [{
            "event": "signing-declined", "device": "dev1", "device_name": "phone",
            "request": request.id, "command": "guidelines retire",
            "project": "example.org/acme/widgets", "note": "not this path"}]

    @pytest.mark.parametrize("sent", [{}, {"note": None}, {"note": "   "}])
    def test_no_note_declines_with_none(self, desk, sent):
        auth = Authenticator()
        request = _filed(desk, auth)
        status, body = _page(desk, auth).decline({"request": request.id, **sent})
        assert status == 200 and body["note"] is None
        assert desk.declined(request.id) == Decline(at=NOW, note=None)

    def test_an_audit_that_fails_does_not_undo_the_decline(self, desk):
        auth = Authenticator()
        request = _filed(desk, auth)
        status, _ = _page(desk, auth, _Audit(fails=True)).decline({"request": request.id})
        assert status == 200 and desk.declined(request.id) is not None

    def test_with_no_device_the_audit_names_none(self, desk):
        auth, audit = Authenticator(), _Audit()
        request = _filed(desk, auth)
        _page(desk, auth, audit).decline({"request": request.id, "note": "x"})
        assert "device" not in audit.lines[0] and audit.lines[0]["note"] == "x"

    @pytest.mark.parametrize("note", ["x" * 281, 3, ["no"]])
    def test_a_bad_note_is_400(self, desk, note):
        auth = Authenticator()
        request = _filed(desk, auth)
        assert _page(desk, auth).decline({"request": request.id, "note": note})[0] == 400
        assert desk.declined(request.id) is None

    def test_a_note_of_280_characters_is_taken(self, desk):
        auth = Authenticator()
        request = _filed(desk, auth)
        assert _page(desk, auth).decline({"request": request.id, "note": "y" * 280})[0] == 200

    def test_an_unknown_request_is_404(self, desk):
        auth = Authenticator()
        assert _page(desk, auth).decline({"request": "abcdefabcdef"})[0] == 404
        assert _page(desk, auth).decline({})[0] == 404

    def test_a_verdict_signed_expired_or_declined_request_is_409(self, desk):
        auth = Authenticator()
        page = _page(desk, auth)
        verdicts = _filed(desk, auth, kind=VERDICTS)
        assert page.decline({"request": verdicts.id})[0] == 409
        signed = _filed(desk, auth)
        desk.put_signature(signed.id, Assertion.from_dict(auth.get(signed.challenge())),
                           at=NOW)
        assert page.decline({"request": signed.id})[0] == 409
        declined = _filed(desk, auth)
        assert page.decline({"request": declined.id})[0] == 200
        assert page.decline({"request": declined.id})[0] == 409
        old = _filed(desk, auth, now=NOW - REQUEST_HOURS * 3600 - 10)
        assert page.decline({"request": old.id})[0] == 409

    def test_a_declined_request_cannot_be_signed_on_the_page(self, desk):
        auth = Authenticator()
        request = _filed(desk, auth)
        page = _page(desk, auth)
        page.decline({"request": request.id})
        sent = {"request": request.id, "assertion": auth.get(request.challenge())}
        assert page.sign(sent, RP_ID)[0] == 409


class TestTheRoute:
    def test_the_web_app_routes_decline_with_the_signing_cap(self):
        assert SIGNING_DECLINE_PATH == "/api/signing/decline"
        assert SIGNING_DECLINE_PATH in SIGNING_PATHS
        assert body_cap(SIGNING_DECLINE_PATH) == 16 << 10

    def test_a_decline_through_the_route_is_audited_with_the_device(self, tmp_path, desk):
        auth, audit = Authenticator(), _Audit()
        request = _filed(desk, auth, now=int(time.time()))
        served, _ = _served(tmp_path)
        store = DeviceStore(tmp_path / "home", clock=Clock())
        token = _paired(store)
        page = SigningPage(desk, lambda: [_signer(auth)], audit=audit)
        app = WebApp(store, lambda: _loaded({"projects": []}), [TS4], clock=Clock(),
                     nonce=lambda: "N0NCE", served=served, signing=page)
        got = _post(app, SIGNING_DECLINE_PATH, {"request": request.id, "note": "no"}, token)
        assert got.status == 200, got.body
        assert audit.lines[0]["event"] == "signing-declined" and audit.lines[0]["device"]
        assert _post(app, SIGNING_DECLINE_PATH, {"request": request.id}, token,
                     origin="https://evil.example").status == 403
        assert HOST


# -- doctor's row (cli/main, D29) ---------------------------------------------------------------


def test_doctor_no_longer_counts_a_declined_request(toy):
    auth = Authenticator()
    _config([_signer(auth)])
    desk = signing_home()
    request = desk.file(_plan(), who="owner", keys=[auth.key_id], rp_id=RP_ID,
                        now=int(time.time()))
    desk.decline(request.id, None, at=int(time.time()))
    rows = {label: (ok, detail, warns) for label, ok, detail, warns in cli_main._signing_rows()}
    ok, detail, warns = rows["signing requests"]
    assert ok and not warns and detail == "none open"


# -- a ruling command declined (cli/main._signed, D31) -------------------------------------------


class Phone:
    """The sleep seam: the first sleep declines every open request, with ``note``."""

    def __init__(self, monkeypatch, note: str | None = "narrow it to app/m.py",
                 *, decline: bool = True) -> None:
        self.now = float(NOW)
        self.note = note
        self.decline = decline
        self.announced: list = []
        monkeypatch.setattr(cli_main, "_signing_clock", lambda: self.now)
        monkeypatch.setattr(cli_main, "_signing_sleep", self.sleep)
        monkeypatch.setattr(cli_main, "_signing_announce", self.announced.append)

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        if self.decline:
            self.decline_open()

    def decline_open(self) -> None:
        desk = signing_home()
        for request in desk.open_requests(int(self.now)):
            desk.decline(request.id, self.note, at=int(self.now))


class TestARulingCommand:
    def test_declined_it_exits_1_with_the_note_and_writes_nothing(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator())], wait_minutes=1)
        Phone(monkeypatch)
        before = (repo / RULESET_REL).read_text()
        code, text = run(capsys, "guidelines", "retire", OCP, "--to", "owner", "--reason", "r",
                         "--json")
        out = json.loads(text[text.index("{"):text.rindex("}") + 1])
        assert code == 1
        assert out["written"] is False and out["refused"] == "declined"
        assert out["declined"] == {"note": "narrow it to app/m.py"} and out["signed"] is None
        assert re.fullmatch(r"[0-9a-f]{12}", out["request"])
        assert (repo / RULESET_REL).read_text() == before and _log(repo) == []

    def test_the_text_names_the_note(self, repo, capsys, no_terminal, monkeypatch):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator())], wait_minutes=1)
        Phone(monkeypatch)
        code, text = run(capsys, "guidelines", "retire", OCP, "--to", "owner", "--reason", "r")
        assert code == 1
        assert ("declined on the oracle page: narrow it to app/m.py. Nothing was written."
                in text)

    def test_with_no_note_the_text_says_so_plainly(self, repo, capsys, no_terminal,
                                                   monkeypatch):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator())], wait_minutes=1)
        Phone(monkeypatch, note=None)
        code, text = run(capsys, "guidelines", "retire", OCP, "--to", "owner", "--reason", "r")
        assert code == 1 and "declined on the oracle page. Nothing was written." in text

    def test_a_rerun_answers_declined_at_once_until_the_expiry(
        self, repo, capsys, no_terminal, monkeypatch
    ):
        monkeypatch.chdir(repo)
        _config([_signer(Authenticator())], wait_minutes=1)
        phone = Phone(monkeypatch)
        argv = ("guidelines", "retire", OCP, "--to", "owner", "--reason", "r")
        assert run(capsys, *argv)[0] == 1
        assert len(phone.announced) == 1
        phone.decline = False
        code, text = run(capsys, *argv)
        assert code == 1 and "declined on the oracle page" in text
        assert len(phone.announced) == 1
        assert len(list((signing_home().root / "requests").iterdir())) == 1
        phone.now += REQUEST_HOURS * 3600 + 120
        code, text = run(capsys, *argv)
        assert code == 1 and "not signed" in text and len(phone.announced) == 2


# -- queue add --model and queue model declined (cli/signed_entries, D31, D32) ------------------


def _run_json(capsys, *argv: str) -> tuple[int, dict]:
    capsys.readouterr()
    code = cli_main.main([*argv, "--json"])
    out = capsys.readouterr().out
    return code, (json.loads(out) if out.strip() else {})


class TestQueueEntries:
    def test_a_declined_add_writes_nothing_and_names_the_note(self, project, monkeypatch,
                                                              capsys):
        _config([_signer(Authenticator())], wait_minutes=1)
        Phone(monkeypatch, note="opus will do")
        code, out = _run_json(capsys, "queue", "add", "design it", "--model", "fable")
        assert code == 1
        assert out["refused"] == "declined" and out["written"] is False
        assert out["declined"] == {"note": "opus will do"} and out["signed"] is None
        assert re.fullmatch(r"[0-9a-f]{12}", out["request"])
        assert _queue(project).entries == []

    def test_the_text_says_declined(self, project, monkeypatch, capsys):
        _config([_signer(Authenticator())], wait_minutes=1)
        Phone(monkeypatch, note=None)
        capsys.readouterr()
        code = cli_main.main(["queue", "add", "design it", "--model", "fable"])
        out = capsys.readouterr().out
        assert code == 1 and "declined on the oracle page. Nothing was written." in out

    def test_a_declined_switch_changes_nothing(self, project, monkeypatch, capsys):
        _config([_signer(Authenticator())], wait_minutes=1)
        assert _run_json(capsys, "queue", "add", "design it")[0] == 0
        Phone(monkeypatch)
        code, out = _run_json(capsys, "queue", "model", "Q1", "fable")
        assert code == 1 and out["refused"] == "declined"
        (entry,) = _queue(project).entries
        assert entry.model is None and entry.signed is None


class TestTheContinuation:
    def _started(self, project, models):
        domain = _domain(project, models)
        first = domain.add("work", model="fable")
        manifest = Manifest.locate(project)
        with queue_record.editing(lambda: queue_record.queue_path(manifest),
                                  JsonStore(manifest.state_root)) as q:
            q.mark(first.id, "started", session="s1")
        return domain

    def test_declined_it_is_queued_on_the_default_model_saying_so(self, project):
        models = FakeModels(record=_record)
        domain = self._started(project, models)
        models.refuse = SigningDeclined("abcdefabcdef", "opus is enough")
        cont = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert cont.model is None and cont.signed is None and cont.resumes == "s1"
        assert "fable was declined on the oracle page: opus is enough" in cont.reason
        assert "default model" in cont.reason
        assert domain.told == [cont.reason]
        stored = next(e for e in domain.list().entries if e.id == cont.id)
        assert stored.reason == cont.reason and stored.model is None

    def test_declined_with_no_note(self, project):
        models = FakeModels(record=_record)
        domain = self._started(project, models)
        models.refuse = SigningDeclined("abcdefabcdef")
        cont = domain.add_continuation("s1", "the-task-s1", "resume it")
        assert cont.reason.startswith("fable was declined on the oracle page;")

    def test_any_other_refusal_still_queues_nothing(self, project):
        models = FakeModels(record=_record)
        domain = self._started(project, models)
        models.refuse = SigningRefused("not signed yet: request abc still waits")
        with pytest.raises(SigningRefused, match="not signed yet"):
            domain.add_continuation("s1", "the-task-s1", "resume it")
        assert len(domain.list().entries) == 1

    def test_the_hand_over_tells_the_note_and_goes_ahead(self):
        from test_adr_038_inc1 import FakeQueue, _order, _parts

        from invariant.cli import session_next
        from invariant.oracle.chain import Candidate

        class Told(FakeQueue):
            def add_continuation(self, session_id, name, brief):
                self.told.append("fable was declined on the oracle page; it runs on the "
                                 "default model")
                return super().add_continuation(session_id, name, brief)

        notices: list = []
        parts, step, _q = _parts(queue_=Told(), notices=notices)
        hands = session_next.CliHandOverHands(parts)
        claim = hands.claim(_order(), Candidate("queue", "work-s0", brief="resume work-s0",
                                                resumes="s0"))
        assert claim["entry"] == "Q9" and step.calls[0][0] == "start"
        assert len(notices) == 1 and "declined on the oracle page" in notices[0]
        assert "Q9" in notices[0] and parts.said == notices

    def test_a_notice_that_fails_is_said_and_the_claim_stands(self):
        from test_adr_038_inc1 import FakeQueue, _order, _parts

        from invariant.cli import session_next
        from invariant.oracle.chain import Candidate

        class Told(FakeQueue):
            def add_continuation(self, session_id, name, brief):
                self.told.append("declined")
                return super().add_continuation(session_id, name, brief)

        parts, _step, _q = _parts(queue_=Told(), notify_error=RuntimeError("no banner"))
        claim = session_next.CliHandOverHands(parts).claim(
            _order(), Candidate("queue", "work-s0", brief="b", resumes="s0"))
        assert claim["entry"] == "Q9"
        assert any("no banner" in line for line in parts.said)


# -- the page's card (oracle/webpage, oracle/panel, D30) ----------------------------------------


@_needs_engine
class TestTheDeclineButton:
    def test_a_ruling_card_offers_decline_beside_sign(self):
        result = _drive({"/api/state": [200, _signing_state([_request()])]}, r"""
  say({sign: !!button("Sign…"), decline: !!button("Decline…")});""")
        assert result == {"sign": True, "decline": True}

    def test_decline_posts_the_note_with_no_passkey(self):
        result = _drive({"/api/state": [200, _signing_state([_request()])],
                         "/api/signing/decline": [200, {"declined": True}]}, r"""
  const card = () => withClass(screen(), "sign-card")[0];
  tap(button("Decline…"));
  const field = find(card(), (n) => n.tagName === "INPUT");
  field.fire("focus");
  field.value = "narrow it";
  field.fire("input");
  tap(button("Decline"));
  await settle();
  say({posted: posted, gets: gets.length, notes: texts(card(), "note")});""")
        assert result["posted"] == [{"request": "a1b2c3d4e5f6", "note": "narrow it"}]
        assert result["gets"] == 0
        assert panel.WORDS["signing_declined"] in result["notes"]

    def test_an_empty_note_declines_with_none(self):
        result = _drive({"/api/state": [200, _signing_state([_request()])],
                         "/api/signing/decline": [200, {"declined": True}]}, r"""
  tap(button("Decline…"));
  tap(button("Decline"));
  await settle();
  say({posted: posted});""")
        assert result["posted"] == [{"request": "a1b2c3d4e5f6", "note": None}]

    def test_a_refused_decline_is_a_problem_inset(self):
        result = _drive({"/api/state": [200, _signing_state([_request()])],
                         "/api/signing/decline": [409, {"error": "signed already"}]}, r"""
  tap(button("Decline…"));
  tap(button("Decline"));
  await settle();
  say({failures: failures()});""")
        (failure,) = result["failures"]
        assert failure["role"] == "alert" and "Not declined: signed already" in failure["text"]

    def test_a_signed_card_offers_no_decline(self):
        result = _drive({"/api/state": [200, _signing_state([_request(signed=True)])]}, r"""
  say({decline: !!button("Decline…")});""")
        assert result == {"decline": False}

    def test_a_verdict_card_offers_no_decline(self):
        from test_adr_037_signed_verdicts import _verdict_request

        result = _drive({"/api/state": [200, _signing_state([_verdict_request()])]}, r"""
  say({decline: !!button("Decline…")});""")
        assert result == {"decline": False}


def test_every_decline_word_is_in_the_panel():
    for key in ("signing_decline", "signing_decline_note", "signing_decline_send",
                "signing_declined", "signing_decline_failed"):
        assert panel.WORDS.get(key), key


# -- the agents (data/agents, D33) ----------------------------------------------------------------


AGENTS = Path(cli_main.__file__).resolve().parent.parent / "data" / "agents"
RENDERED = Path(__file__).resolve().parent.parent / ".claude" / "agents"


@pytest.mark.parametrize("folder", [AGENTS, RENDERED])
@pytest.mark.parametrize("agent", ["feature-architect", "compliance-reviewer"])
def test_the_agents_act_on_a_declines_note(folder, agent):
    text = re.sub(r"\s+", " ", (folder / f"{agent}.md").read_text())
    assert "**Declined.**" in text and 'refused: "declined"' in text
    assert "never run the same command again" in text
    assert '--outcome needs-user --note "declined: <command> <rule or plug-in>: <note>"' in text
    assert "quoting the note" in text
