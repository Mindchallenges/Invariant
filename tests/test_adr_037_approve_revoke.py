# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""ADR-037 increment 3: a further key approved on the page, a key revoked, doctor's rows.

Rulings 5 to 7 (DEC_ADR_037_D12 to D15): a pending registration under a name
that already has a signer is approved on the oracle page by a signature from
one of that name's keys, and the Mac writes the signer itself; ``invariant
guidelines signer revoke`` removes a key at a terminal and remembers it, and a
revoked key verifies nothing; ``doctor`` names the signers and the open
signing requests. The phones are ``webauthn_fake``'s passkeys.
"""

from __future__ import annotations

import datetime
import json
import time

import pytest
import yaml
from test_adr_032_user_rules import (  # noqa: F401 - the fixtures, imported to be used
    context,
    gate,
    no_terminal,
    repo,
    run,
    terminal,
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
from test_adr_037_signed_rulings import _config, _signer
from test_oracle_web import TS4, Clock, _get, _loaded, _paired, _served
from webauthn_fake import RP_ID, Authenticator

from invariant.cli import main as cli_main
from invariant.core import home
from invariant.core.errors import ManifestError, StateError
from invariant.core.signing import (
    REQUEST_HOURS,
    Assertion,
    Confirmation,
    Registration,
    Signer,
    SigningRefused,
    canonical_json,
    challenge,
    file_change,
    sha256_hex,
    verify_record,
)
from invariant.core.signingstore import SigningHome, signing_home
from invariant.domains.signing import (
    ApprovalConflict,
    RulingSigning,
    Signed,
    SignerApproval,
    SignerEnrolment,
    approval_refusal,
    revocable,
)
from invariant.oracle import panel, webpage
from invariant.oracle.devices import DeviceStore
from invariant.oracle.signing import SigningPage
from invariant.oracle.web import SIGNING_APPROVE_PATH, WebApp, body_cap

NOW = 1_792_640_000
TODAY = datetime.datetime.fromtimestamp(NOW, datetime.UTC).astimezone().date().isoformat()
HOOK = "config.rulings_by_user"


def _file(desk: SigningHome, auth: Authenticator, name: str = "owner",
          now: int = NOW) -> dict:
    return desk.add_registration(name=name, key_id=auth.key_id, public_key=auth.public_key,
                                 rp_id=RP_ID, now=now)


def _approval(desk, entry: dict, auth: Authenticator) -> dict:
    """What the approving device posts: its assertion over the approval's challenge."""
    return {"pending": entry["id"],
            "assertion": auth.get(Registration.from_dict(entry).challenge())}


class Book:
    """The user config, as the page's writer sees it: the signers and the revoked keys."""

    def __init__(self, signers=(), revoked=None, refuse: str | None = None) -> None:
        self.signers = list(signers)
        self.revoked = dict(revoked or {})
        self.refuse = refuse
        self.audited: list[dict] = []

    def write(self, signer: Signer) -> None:
        if self.refuse:
            raise SigningRefused(self.refuse)
        self.signers.append(signer)

    def page(self, desk, *, write=True, clock=lambda: NOW) -> SigningPage:
        return SigningPage(desk, lambda: list(self.signers), clock=clock,
                           revoked=lambda: dict(self.revoked),
                           write=self.write if write else None, audit=self.audited.append)


@pytest.fixture
def desk(tmp_path):
    return SigningHome(tmp_path / "home" / "signing")


# -- core/signing: a pending registration as a value ---------------------------------------


class TestRegistration:
    def test_the_approval_binds_the_id_the_key_the_name_and_the_rp_id(self, desk):
        entry = _file(desk, Authenticator())
        registration = Registration.from_dict(entry)
        plan = {"approve": entry["id"], "name": "owner", "key_id": entry["key_id"],
                "public_key": entry["public_key"], "rp_id": RP_ID}
        assert registration.plan() == plan
        assert registration.digest() == sha256_hex(canonical_json(plan))
        assert registration.challenge() == challenge(
            registration.digest(), entry["nonce"], "owner", entry["created"])
        assert registration.expires == NOW + REQUEST_HOURS * 3600
        for field in ("name", "key_id", "public_key", "rp_id", "id"):
            other = Registration.from_dict({**entry, field: entry[field] + "x"})
            assert other.challenge() != registration.challenge(), field

    def test_it_becomes_the_signer_of_its_name(self, desk):
        entry = _file(desk, Authenticator())
        signer = Registration.from_dict(entry).signer("2026-12-04")
        assert signer == Signer(name="owner", key_id=entry["key_id"],
                                public_key=entry["public_key"], rp_id=RP_ID,
                                added="2026-12-04")

    def test_one_filed_before_increment_3_has_no_challenge(self, desk):
        entry = {k: v for k, v in _file(desk, Authenticator()).items() if k != "nonce"}
        registration = Registration.from_dict(entry)
        assert registration.nonce is None
        with pytest.raises(SigningRefused, match="no nonce"):
            registration.challenge()

    @pytest.mark.parametrize("raw", [None, [], {"id": "x"}, {"id": "a", "name": "", "key_id": "k",
                                                             "public_key": "p", "rp_id": "r",
                                                             "created": 1}])
    def test_a_registration_that_does_not_read_is_refused(self, raw):
        with pytest.raises(SigningRefused):
            Registration.from_dict(raw)

    def test_a_created_that_is_no_number_is_refused(self, desk):
        entry = _file(desk, Authenticator())
        with pytest.raises(SigningRefused, match="created"):
            Registration.from_dict({**entry, "created": "soon"})
        with pytest.raises(SigningRefused, match="nonce"):
            Registration.from_dict({**entry, "nonce": 7})


# -- core/signingstore: the nonce filed and spent -----------------------------------------


class TestTheLedger:
    def test_a_registration_is_filed_with_its_own_nonce(self, desk):
        one, two = _file(desk, Authenticator()), _file(desk, Authenticator())
        assert len(one["nonce"]) == 43 and one["nonce"] != two["nonce"]
        assert one["created"] == NOW

    def test_a_nonce_is_spent_once(self, desk):
        assert not desk.nonce_spent("n1")
        desk.spend_nonce("n1")
        assert desk.nonce_spent("n1")
        with pytest.raises(SigningRefused, match="spent already"):
            desk.spend_nonce("n1")

    def test_a_ledger_that_is_not_one_is_refused(self, desk):
        desk.write("spent.json", {"nonces": "no"})
        with pytest.raises(StateError):
            desk.spend_nonce("n1")
        with pytest.raises(StateError):
            desk.nonce_spent("n1")

    def test_a_request_and_an_approval_share_the_ledger(self, desk):
        plan = Confirmation(command="c", project="p", files=(file_change("a", None, "b"),),
                            shown=("s",), question="q")
        request = desk.file(plan, who="owner", keys=("k",), rp_id=RP_ID, now=NOW)
        desk.spend(request, "sr-" + request.id)
        assert desk.nonce_spent(request.nonce)
        with pytest.raises(SigningRefused):
            desk.spend(request, "sr-" + request.id)


# -- core/home: the revoked keys ---------------------------------------------------------


def _write_config(body: dict) -> None:
    path = home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(body))


class TestTheUserConfig:
    def test_it_reads_the_revoked_keys(self):
        auth = Authenticator()
        _config([_signer(auth)], revoked=[{"key_id": "gone", "revoked": "2026-12-04"}])
        config = home.load_user_config()
        assert home.revoked_of(config) == {"gone": "2026-12-04"}
        assert [s.key_id for s in home.signers_of(config)] == [auth.key_id]

    def test_no_block_revokes_nothing(self):
        assert home.revoked_of(home.load_user_config()) == {}

    @pytest.mark.parametrize("revoked, why", [
        ("x", "must be a list"),
        ([{"key_id": "k"}], "exactly key_id, revoked"),
        ([{"key_id": "", "revoked": "2026-12-04"}], "non-empty"),
        ([{"key_id": "k", "revoked": "today"}], "a date"),
        ([{"key_id": "k", "revoked": "2026-12-04"}, {"key_id": "k", "revoked": "2026-12-05"}],
         "revoked twice"),
    ])
    def test_a_malformed_revoked_list_is_refused(self, revoked, why):
        _config([], revoked=revoked)
        with pytest.raises(ManifestError, match=why):
            home.load_user_config()

    def test_a_key_both_a_signer_and_revoked_is_refused(self):
        auth = Authenticator()
        _config([_signer(auth)], revoked=[{"key_id": auth.key_id, "revoked": "2026-12-04"}])
        with pytest.raises(ManifestError, match="both a signer and revoked"):
            home.load_user_config()

    def test_revoke_moves_the_key_and_keeps_every_other(self):
        keep, drop = Authenticator(), Authenticator()
        _write_config({"version": 1, "chain": {"machine_cap": 3}, "signing": {
            "wait_minutes": 5, "signers": [_signer(keep).to_dict(), _signer(drop).to_dict()]}})
        written = home.revoke_signer(drop.key_id, "2026-12-04")
        assert written.written
        config = home.load_user_config()
        assert [s.key_id for s in home.signers_of(config)] == [keep.key_id]
        assert home.revoked_of(config) == {drop.key_id: "2026-12-04"}
        assert config.chain == {"machine_cap": 3} and home.wait_minutes(config) == 5

    def test_revoking_the_last_key_leaves_no_signer(self):
        auth = Authenticator()
        _config([_signer(auth)])
        assert home.revoke_signer(auth.key_id, "2026-12-04").written
        config = home.load_user_config()
        assert home.signers_of(config) == [] and auth.key_id in home.revoked_of(config)

    def test_revoke_of_a_key_no_signer_holds_is_refused(self):
        _config([_signer(Authenticator())])
        with pytest.raises(SigningRefused, match="no signer holds"):
            home.revoke_signer("nobody", "2026-12-04")

    def test_revoke_never_rewrites_a_file_with_comments(self):
        auth = Authenticator()
        path = home.user_config_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        body = yaml.safe_dump({"version": 1, "signing": {"signers": [_signer(auth).to_dict()]}})
        path.write_text("# mine\n" + body)
        written = home.revoke_signer(auth.key_id, "2026-12-04")
        assert not written.written and "comments" in written.reason
        assert "revoked" in written.by_hand and auth.key_id in written.by_hand
        assert path.read_text() == "# mine\n" + body

    def test_add_signer_refuses_a_revoked_or_registered_key_before_it_writes(self):
        auth, gone = Authenticator(), Authenticator()
        _config([_signer(auth)], revoked=[{"key_id": gone.key_id, "revoked": "2026-12-04"}])
        before = home.user_config_path().read_text()
        with pytest.raises(SigningRefused, match="revoked on 2026-12-04"):
            home.add_signer(_signer(gone))
        with pytest.raises(SigningRefused, match="registered already"):
            home.add_signer(_signer(auth))
        assert home.user_config_path().read_text() == before


# -- domains/signing ---------------------------------------------------------------------


class TestTheDomain:
    def _approval(self, desk, book):
        return SignerApproval(desk, desk, book.write)

    def test_a_second_device_signs_once_approved(self, desk):
        # The deliverable: approved by the first key, the second key's
        # signature on a ruling verifies and is logged.
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        entry = _file(desk, second)
        sent = _approval(desk, entry, first)
        enrolled = self._approval(desk, book).approve(
            entry["id"], Assertion.from_dict(sent["assertion"]), signers=book.signers,
            revoked={}, now=NOW, today=TODAY)
        assert enrolled.signer.key_id == second.key_id and enrolled.signer.added == TODAY
        assert [s.key_id for s in book.signers] == [first.key_id, second.key_id]
        assert desk.registrations() == []

        class Log:
            def __init__(self) -> None:
                self.records: list = []

            def append(self, record):
                self.records.append(record)

        plan = Confirmation(command="guidelines adopt", project="p",
                            files=(file_change("r.yaml", None, "x"),), shown=("s",),
                            question="q")
        clock = Clock()

        def sleep(seconds):
            clock.now += seconds
            for request in desk.open_requests(int(clock.now)):
                if desk.signature(request.id) is None:
                    desk.put_signature(request.id, Assertion.from_dict(
                        second.get(request.challenge())), at=int(clock.now))

        flow = RulingSigning(desk, book.signers, lambda r: None, clock=clock, sleep=sleep,
                             wait_seconds=60)
        log = Log()
        outcome = flow.confirm(plan, by="owner", log=log)
        assert isinstance(outcome, Signed) and outcome.record.key_id == second.key_id
        assert verify_record(outcome.record, book.signers).key_id == second.key_id

    def test_a_replayed_approval_is_refused(self, desk):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        before = [_signer(first)]
        entry = _file(desk, second)
        sent = Assertion.from_dict(_approval(desk, entry, first)["assertion"])
        approval = self._approval(desk, book)
        approval.approve(entry["id"], sent, signers=before, revoked={}, now=NOW, today=TODAY)
        desk.write(f"registrations/{entry['id']}.json", entry)
        with pytest.raises(ApprovalConflict, match="spent"):
            approval.approve(entry["id"], sent, signers=before, revoked={}, now=NOW,
                             today=TODAY)
        assert len(book.signers) == 2

    @pytest.mark.parametrize("case, kind, why", [
        ("stranger", SigningRefused, "not one of owner's"),
        ("other-name", SigningRefused, "not one of owner's"),
        ("wrong-challenge", SigningRefused, "another challenge"),
        ("expired", ApprovalConflict, "expired"),
        ("revoked", ApprovalConflict, "revoked on 2026-12-01"),
        ("registered", ApprovalConflict, "registered already"),
        ("no-nonce", ApprovalConflict, "before"),
        ("unknown", SigningRefused, "no pending registration"),
    ])
    def test_an_approval_that_does_not_hold_writes_nothing(self, desk, case, kind, why):
        first, second, stranger = Authenticator(), Authenticator(), Authenticator()
        signers = [_signer(first), _signer(stranger, "someone-else")]
        book = Book(signers)
        entry = _file(desk, second, now=NOW - (REQUEST_HOURS * 3600 + 1)
                      if case == "expired" else NOW)
        approver = {"stranger": Authenticator(), "other-name": stranger}.get(case, first)
        assertion = approver.get(Registration.from_dict(entry).challenge())
        revoked = {}
        pending_id = entry["id"]
        if case == "wrong-challenge":
            assertion = first.get(b"x" * 32)
        elif case == "revoked":
            revoked = {second.key_id: "2026-12-01"}
        elif case == "registered":
            book.signers.append(_signer(second))
        elif case == "no-nonce":
            desk.write(f"registrations/{pending_id}.json",
                       {k: v for k, v in entry.items() if k != "nonce"})
        elif case == "unknown":
            pending_id = "ffffffffffff"
        before = list(book.signers)
        with pytest.raises(kind, match=why):
            self._approval(desk, book).approve(
                pending_id, Assertion.from_dict(assertion), signers=book.signers,
                revoked=revoked, now=NOW, today=TODAY)
        assert book.signers == before
        assert not desk.nonce_spent(entry["nonce"])

    def test_a_writer_that_refuses_keeps_the_registration_and_spends_the_nonce(self, desk):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)], refuse="the user config holds comments")
        entry = _file(desk, second)
        with pytest.raises(ApprovalConflict, match="holds comments"):
            self._approval(desk, book).approve(
                entry["id"], Assertion.from_dict(_approval(desk, entry, first)["assertion"]),
                signers=book.signers, revoked={}, now=NOW, today=TODAY)
        assert desk.registration(entry["id"]) is not None
        assert desk.nonce_spent(entry["nonce"])

    def test_who_may_approve_is_the_names_keys_on_this_rp(self, desk):
        first, second, elsewhere = Authenticator(), Authenticator(), Authenticator()
        far = Signer(name="owner", key_id=elsewhere.key_id, public_key=elsewhere.public_key,
                     rp_id="other.example", added="2026-11-30")
        registration = Registration.from_dict(_file(desk, second))
        signers = [_signer(first), far, _signer(Authenticator(), "other")]
        assert approval_refusal(registration, signers, revoked={}, now=NOW) is None
        from invariant.domains.signing import approvers

        assert [s.key_id for s in approvers(registration, signers, rp_id=RP_ID)] == [
            first.key_id]
        assert len(approvers(registration, signers)) == 2
        lonely = Registration.from_dict(_file(desk, Authenticator(), name="newcomer"))
        assert "at a terminal" in approval_refusal(lonely, signers, revoked={}, now=NOW)
        assert "spent" in approval_refusal(registration, signers, revoked={}, now=NOW,
                                           spent=lambda nonce: True)

    def test_revocable_names_the_key_or_why_not(self):
        auth = Authenticator()
        signers = [_signer(auth)]
        assert revocable(auth.key_id, signers, {}) == signers[0]
        with pytest.raises(SigningRefused, match="revoked on 2026-12-01"):
            revocable("gone", signers, {"gone": "2026-12-01"})
        with pytest.raises(SigningRefused, match=auth.key_id):
            revocable("nobody", signers, {})
        with pytest.raises(SigningRefused, match="no signer is registered"):
            revocable("nobody", [], {})

    def test_enrolment_refuses_a_revoked_key(self, desk):
        auth = Authenticator()
        entry = _file(desk, auth)
        written = []
        enrol = SignerEnrolment(desk, written.append)
        with pytest.raises(SigningRefused, match="revoked on 2026-12-01"):
            enrol.add(entry["id"], existing=[], today=TODAY,
                      revoked={auth.key_id: "2026-12-01"})
        assert written == [] and desk.registration(entry["id"]) is not None


# -- oracle/signing: the page ------------------------------------------------------------


class TestThePage:
    def test_an_approvable_registration_carries_only_what_the_tap_needs(self, desk):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        entry = _file(desk, second)
        (pending,) = book.page(desk).view(RP_ID)["pending"]
        assert pending["approvable"] is True
        assert pending["challenge"] == _b64(Registration.from_dict(entry).challenge())
        assert pending["keys"] == [first.key_id] and pending["rp_id"] == RP_ID
        assert pending["expires"] == NOW + REQUEST_HOURS * 3600
        text = json.dumps(pending)
        assert second.key_id not in text and second.public_key not in text
        assert pending["line"] == f"invariant guidelines signer add {entry['id']}"

    @pytest.mark.parametrize("case", ["new-name", "no-writer", "spent", "expired"])
    def test_a_registration_the_page_cannot_approve_offers_only_the_line(self, desk, case):
        first = Authenticator()
        book = Book([_signer(first)])
        entry = _file(desk, Authenticator(), name="newcomer" if case == "new-name" else "owner",
                      now=NOW - REQUEST_HOURS * 3600 - 1 if case == "expired" else NOW)
        if case == "spent":
            desk.spend_nonce(entry["nonce"])
        (pending,) = book.page(desk, write=case != "no-writer").view(RP_ID)["pending"]
        assert pending["approvable"] is False and "challenge" not in pending
        assert pending["line"].endswith(entry["id"])

    def test_a_request_offers_only_the_keys_still_registered(self, desk):
        first, gone = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        plan = Confirmation(command="c", project="p", files=(), shown=(), question="q")
        desk.file(plan, who="owner", keys=(first.key_id, gone.key_id), rp_id=RP_ID, now=NOW)
        (card,) = book.page(desk).view(RP_ID)["requests"]
        assert card["keys"] == [first.key_id]

    def test_approve_writes_the_signer_drops_the_registration_and_audits(self, desk):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        entry = _file(desk, second)

        class Device:
            id, name = "dev1", "phone"

        status, body = book.page(desk).approve(_approval(desk, entry, first), RP_ID, Device())
        assert status == 200, body
        assert body == {"approved": True, "pending": entry["id"], "name": "owner"}
        assert book.signers[-1].key_id == second.key_id and book.signers[-1].added == TODAY
        assert desk.registrations() == []
        assert book.audited == [{"event": "signer-approved", "device": "dev1",
                                 "device_name": "phone", "pending": entry["id"],
                                 "name": "owner", "key_id": second.key_id}]

    def test_an_audit_that_fails_does_not_undo_the_approval(self, desk):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        entry = _file(desk, second)

        def broken(_line):
            raise StateError("disk full")

        page = SigningPage(desk, lambda: list(book.signers), clock=lambda: NOW,
                           write=book.write, audit=broken)
        status, _body = page.approve(_approval(desk, entry, first), RP_ID)
        assert status == 200 and book.signers[-1].key_id == second.key_id

    @pytest.mark.parametrize("case, status", [
        ("unknown", 404), ("expired", 409), ("revoked", 409), ("comments", 409),
        ("stranger", 400), ("shape", 400), ("no-writer", 409),
    ])
    def test_an_approval_that_cannot_be_kept_is_refused(self, desk, case, status):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)],
                    refuse="the user config holds comments" if case == "comments" else None)
        entry = _file(desk, second, now=NOW - REQUEST_HOURS * 3600 - 1
                      if case == "expired" else NOW)
        sent = _approval(desk, entry, first)
        if case == "unknown":
            sent["pending"] = "ffffffffffff"
        elif case == "revoked":
            book.revoked = {second.key_id: "2026-12-01"}
        elif case == "stranger":
            sent["assertion"] = Authenticator().get(Registration.from_dict(entry).challenge())
        elif case == "shape":
            sent["assertion"] = {"key_id": first.key_id}
        got, body = book.page(desk, write=case != "no-writer").approve(sent, RP_ID)
        assert got == status and "error" in body
        assert [s.key_id for s in book.signers] == [first.key_id]
        if case in ("comments", "expired", "revoked", "no-writer"):
            assert f"invariant guidelines signer add {entry['id']}" in body["error"]

    def test_a_revoked_key_signs_nothing_on_the_page(self, desk):
        first, gone = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        plan = Confirmation(command="c", project="p", files=(), shown=(), question="q")
        request = desk.file(plan, who="owner", keys=(first.key_id, gone.key_id), rp_id=RP_ID,
                            now=NOW)
        status, body = book.page(desk).sign(
            {"request": request.id, "assertion": gone.get(request.challenge())}, RP_ID)
        assert status == 400 and "not one of owner's" in body["error"]


def _b64(data: bytes) -> str:
    from invariant.core.signing import b64url

    return b64url(data)


# -- oracle/web: the route ---------------------------------------------------------------


class TestTheRoute:
    def _app(self, tmp_path, desk, book):
        served, _ = _served(tmp_path)
        store = DeviceStore(tmp_path / "home", clock=Clock())
        token = _paired(store)
        app = WebApp(store, lambda: _loaded({"projects": []}), [TS4], clock=Clock(),
                     nonce=lambda: "N0NCE", served=served, signing=book.page(desk))
        return app, token

    def test_approve_through_the_route_is_audited_with_the_device(self, tmp_path, desk):
        first, second = Authenticator(), Authenticator()
        book = Book([_signer(first)])
        entry = _file(desk, second)
        app, token = self._app(tmp_path, desk, book)
        state = json.loads(_get(app, "/api/state", token=token, host=HOST).body)
        assert state["view"]["signing"]["pending"][0]["approvable"] is True
        posted = _post(app, SIGNING_APPROVE_PATH, _approval(desk, entry, first), token)
        assert posted.status == 200, posted.body
        assert book.signers[-1].key_id == second.key_id
        assert book.audited[0]["device"] and book.audited[0]["event"] == "signer-approved"

    def test_the_route_wants_the_pages_origin_and_https(self, tmp_path, desk):
        book = Book([_signer(Authenticator())])
        app, token = self._app(tmp_path, desk, book)
        assert _post(app, SIGNING_APPROVE_PATH, {}, token, origin="https://evil.example"
                     ).status == 403
        assert _post(app, SIGNING_APPROVE_PATH, {}, token).status == 404
        store = DeviceStore(tmp_path / "plain", clock=Clock())
        plain_token = _paired(store)
        plain = WebApp(store, lambda: _loaded({"projects": []}), [TS4], clock=Clock(),
                       nonce=lambda: "N0NCE", signing=book.page(desk))
        from invariant.oracle.devices import COOKIE_NAME
        from invariant.oracle.web import Request

        got = plain.handle(Request("POST", SIGNING_APPROVE_PATH, {
            "host": f"{TS4}:7341", "content-type": "application/json",
            "origin": f"http://{TS4}:7341", "cookie": f"{COOKIE_NAME}={plain_token}"}, b"{}"))
        assert got.status == 409

    def test_the_route_takes_the_signing_cap(self):
        assert body_cap(SIGNING_APPROVE_PATH) == body_cap("/api/signing/sign")


# -- the page's words and script ---------------------------------------------------------


def test_every_approval_word_is_in_the_panel():
    for key in ("signing_approve", "signing_approve_line", "signing_approved",
                "signing_approve_failed"):
        assert panel.WORDS.get(key), key
    assert "{name}" in panel.WORDS["signing_approve_line"]
    text = webpage.page("N", panel.WORDS)
    assert "approvePending" in text and "/api/signing/approve" in text


def _pending(**over):
    return {"id": "f00dfeed0001", "name": "owner", "line": "invariant guidelines signer add "
            "f00dfeed0001", "approvable": True, "challenge": "AQID", "keys": ["CQ"],
            "rp_id": RP_ID, "expires": 0, **over}


@_needs_engine
class TestTheApproveTap:
    def _state(self, *pending):
        state = _signing_state()
        state["view"]["signing"]["pending"] = list(pending)
        return state

    @pytest.mark.parametrize("fails, answer, note, failed", [
        (None, [200, {"approved": True, "name": "owner"}], True, []),
        ("{name: 'NotAllowedError', message: 'cancelled'}", [200, {}], False,
         ["Not approved: NotAllowedError: cancelled"]),
        (None, [409, {"error": "the user config holds comments"}], False,
         ["Not approved: the user config holds comments"]),
    ])
    def test_approve_gets_in_the_tap_and_says_how_it_went(self, fails, answer, note, failed):
        result = _drive({"/api/state": [200, self._state(_pending())],
                         "/api/signing/approve": answer}, r"""
  credentialFails = FAILS;
  tap(button("Approve…"));
  const inTheTap = gets.slice();
  await settle();
  say({gets: inTheTap, posted: posted, notes: texts(screen(), "note"),
       failed: failures().map((f) => f.text)});"""
                        .replace("FAILS", fails or "null"))
        assert result["gets"] == [{"inTap": True}]
        approved = panel.WORDS["signing_approved"].replace("{name}", "owner")
        assert (approved in result["notes"]) is note
        assert result["failed"] == failed
        if fails is None:
            (sent,) = result["posted"]
            assert sent["pending"] == "f00dfeed0001" and sent["assertion"]["key_id"] == "CQ"

    def test_a_registration_that_is_not_approvable_offers_no_pill(self):
        result = _drive({"/api/state": [200, self._state(_pending(approvable=False))]}, r"""
  say({pill: !!button("Approve…"), lines: texts(screen(), "row-line")});""")
        assert result["pill"] is False
        assert panel.WORDS["signing_pending_line"].replace("{name}", "owner") in result["lines"]

    def test_an_approvable_one_says_both_ways(self):
        result = _drive({"/api/state": [200, self._state(_pending())]}, r"""
  say({lines: texts(screen(), "row-line")});""")
        assert panel.WORDS["signing_approve_line"].replace("{name}", "owner") in result["lines"]

    def test_a_sign_card_still_signs_beside_an_approvable_registration(self):
        state = self._state(_pending())
        state["view"]["signing"]["requests"] = [_request()]
        result = _drive({"/api/state": [200, state], "/api/signing/sign": [200, {}]}, r"""
  tap(button("Sign…"));
  await settle();
  say({gets: gets.length});""")
        assert result["gets"] == 1


# -- the CLI: signer revoke, add, list -----------------------------------------------------


class TestSignerRevoke:
    def test_at_a_terminal_it_asks_then_revokes_and_remembers(self, toy, capsys, terminal):
        keep, drop = Authenticator(), Authenticator()
        _config([_signer(keep), _signer(drop)])
        asked = terminal("y")
        code, text = run(capsys, "guidelines", "signer", "revoke", drop.key_id)
        assert code == 0, text
        assert asked and "Revoke this key?" in asked[0]
        assert "owner" in text and drop.key_id in text and RP_ID in text
        config = home.load_user_config()
        assert [s.key_id for s in home.signers_of(config)] == [keep.key_id]
        assert drop.key_id in home.revoked_of(config)

    def test_the_last_key_is_revoked_and_says_what_follows(self, toy, capsys, terminal):
        auth = Authenticator()
        _config([_signer(auth)])
        terminal("y")
        code, text = run(capsys, "guidelines", "signer", "revoke", auth.key_id)
        assert code == 0 and "last" in text
        assert home.signers_of(home.load_user_config()) == []

    def test_with_no_terminal_or_json_it_refuses_and_writes_nothing(self, toy, capsys,
                                                                    no_terminal):
        auth = Authenticator()
        _config([_signer(auth)])
        before = home.user_config_path().read_text()
        code, text = run(capsys, "guidelines", "signer", "revoke", auth.key_id)
        assert code == 1 and "terminal" in text
        code, text = run(capsys, "guidelines", "signer", "revoke", auth.key_id, "--json")
        assert code == 1
        assert home.user_config_path().read_text() == before

    def test_json_at_a_terminal_still_refuses(self, toy, capsys, terminal):
        auth = Authenticator()
        _config([_signer(auth)])
        asked = terminal("y")
        code, _text = run(capsys, "guidelines", "signer", "revoke", auth.key_id, "--json")
        assert code == 1 and not asked

    def test_declined_writes_nothing(self, toy, capsys, terminal):
        auth = Authenticator()
        _config([_signer(auth)])
        terminal("n")
        code, _text = run(capsys, "guidelines", "signer", "revoke", auth.key_id)
        assert code == 1 and home.revoked_of(home.load_user_config()) == {}

    @pytest.mark.parametrize("case, why", [
        ("unknown", "no signer holds"),
        ("revoked", "revoked on 2026-12-01"),
        ("comments", "comments"),
    ])
    def test_a_revocation_that_does_not_hold_is_refused_exit_2(self, toy, capsys, terminal,
                                                                case, why):
        auth = Authenticator()
        key = auth.key_id
        if case == "revoked":
            _config([_signer(Authenticator())],
                    revoked=[{"key_id": "gone", "revoked": "2026-12-01"}])
            key = "gone"
        elif case == "comments":
            path = home.user_config_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# mine\n" + yaml.safe_dump(
                {"version": 1, "signing": {"signers": [_signer(auth).to_dict()]}}))
        else:
            _config([_signer(auth)])
            key = "nobody"
        terminal("y")
        code, text = run(capsys, "guidelines", "signer", "revoke", key)
        assert code == 2 and why in text, text

    def test_a_revoked_key_verifies_nothing(self, toy, capsys, terminal, no_terminal,
                                            monkeypatch):
        # The deliverable's second half: once revoked, the key that signed a
        # ruling is no key to the command's wait, nor to the landing.
        auth = Authenticator()
        _config([_signer(auth)])
        plan = Confirmation(command="c", project="p", files=(), shown=(), question="q")
        desk = signing_home()
        request = desk.file(plan, who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=NOW)
        record = request.record(Assertion.from_dict(auth.get(request.challenge())))
        assert verify_record(record, home.signers_of(home.load_user_config()))
        home.revoke_signer(auth.key_id, "2026-12-04")
        with pytest.raises(SigningRefused):
            verify_record(record, home.signers_of(home.load_user_config()))

    def test_a_revoked_key_is_refused_by_signer_add(self, toy, capsys, terminal):
        auth = Authenticator()
        _config([], revoked=[{"key_id": auth.key_id, "revoked": "2026-12-01"}])
        pending = _file(signing_home(), auth)
        terminal("y")
        code, text = run(capsys, "guidelines", "signer", "add", pending["id"])
        assert code == 2 and "revoked on 2026-12-01" in text

    def test_list_names_the_revoked_keys(self, toy, capsys, no_terminal):
        _config([_signer(Authenticator())],
                revoked=[{"key_id": "gone", "revoked": "2026-12-01"}])
        code, text = run(capsys, "guidelines", "signer", "list")
        assert code == 0 and "revoked  gone  on 2026-12-01" in text
        code, text = run(capsys, "guidelines", "signer", "list", "--json")
        assert json.loads(text)["revoked"] == [{"key_id": "gone", "revoked": "2026-12-01"}]


# -- the CLI: the page's composition ---------------------------------------------------------


def test_the_page_the_oracle_serves_writes_into_the_user_config(toy):
    first, second = Authenticator(), Authenticator()
    _config([_signer(first)])
    audited: list[dict] = []
    page = cli_main._oracle_signing_page(audit=audited.append)
    entry = _file(page.desk, second, now=int(page.clock()))
    status, body = page.approve(_approval(page.desk, entry, first), RP_ID)
    assert status == 200, body
    assert [s.key_id for s in home.signers_of(home.load_user_config())] == [
        first.key_id, second.key_id]
    assert audited and audited[0]["key_id"] == second.key_id


def test_the_page_names_the_terminal_line_over_a_commented_config(toy):
    first, second = Authenticator(), Authenticator()
    path = home.user_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# mine\n" + yaml.safe_dump(
        {"version": 1, "signing": {"signers": [_signer(first).to_dict()]}}))
    page = cli_main._oracle_signing_page()
    entry = _file(page.desk, second, now=int(page.clock()))
    status, body = page.approve(_approval(page.desk, entry, first), RP_ID)
    assert status == 409 and "comments" in body["error"]
    assert f"invariant guidelines signer add {entry['id']}" in body["error"]
    assert page.desk.registration(entry["id"]) is not None


# -- the CLI: doctor's rows ----------------------------------------------------------------


def _rows(text: str) -> dict:
    return {row["check"]: row for row in json.loads(text)["checks"]}


class TestDoctorRows:
    def test_with_no_signer_both_rows_pass_quietly(self, toy):
        rows = {label: (ok, detail, warns)
                for label, ok, detail, warns in cli_main._signing_rows()}
        ok, detail, warns = rows["signers"]
        assert ok and not warns and "none registered" in detail
        ok, detail, warns = rows["signing requests"]
        assert ok and not warns and detail == "none open"

    def test_signers_revoked_requests_and_registrations_are_named(self, toy):
        one, two, three = Authenticator(), Authenticator(), Authenticator()
        _config([_signer(one), _signer(two), _signer(Authenticator(), "lin")],
                revoked=[{"key_id": "gone", "revoked": "2026-12-01"}])
        desk = signing_home()
        plan = Confirmation(command="guidelines adopt", project="example.org/acme",
                            files=(), shown=(), question="q")
        now = int(time.time())
        request = desk.file(plan, who="owner", keys=(one.key_id,), rp_id=RP_ID, now=now)
        approvable = _file(desk, three, now=now)
        newcomer = _file(desk, Authenticator(), name="newcomer", now=now)
        rows = {label: (ok, detail, warns)
                for label, ok, detail, warns in cli_main._signing_rows()}
        ok, detail, warns = rows["signers"]
        assert ok and not warns
        assert "owner (2 keys" in detail and "lin (1 key" in detail and RP_ID in detail
        assert "1 key revoked" in detail and "invariant guidelines signer list" in detail
        ok, detail, warns = rows["signing requests"]
        assert ok and warns
        assert request.id in detail and "guidelines adopt" in detail and "unsigned" in detail
        assert approvable["id"] in detail and "approvable on the oracle page" in detail
        assert newcomer["id"] in detail and f"signer add {newcomer['id']}" in detail

    def test_a_signed_request_alone_does_not_warn(self, toy):
        auth = Authenticator()
        _config([_signer(auth)])
        desk = signing_home()
        plan = Confirmation(command="c", project="p", files=(), shown=(), question="q")
        now = int(time.time())
        request = desk.file(plan, who="owner", keys=(auth.key_id,), rp_id=RP_ID, now=now)
        desk.put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                           at=now)
        rows = {label: (ok, detail, warns)
                for label, ok, detail, warns in cli_main._signing_rows()}
        ok, detail, warns = rows["signing requests"]
        assert ok and not warns and "signed" in detail

    def test_state_that_cannot_be_read_warns_and_never_fails(self, toy, monkeypatch):
        _config([], revoked="nope")
        signing_home().write("requests/abcdefabcdef.json", {"id": "abcdefabcdef"})
        rows = {label: (ok, detail, warns)
                for label, ok, detail, warns in cli_main._signing_rows()}
        assert rows["signers"][0] and rows["signers"][2]
        assert "could not be read" in rows["signers"][1]
        assert rows["signing requests"][0] and rows["signing requests"][2]
        assert "could not be read" in rows["signing requests"][1]

    def test_doctor_shows_both_rows(self, toy, capsys, monkeypatch):
        monkeypatch.setattr(cli_main, "_doctor_host_environments", list)
        _code, text = run(capsys, "doctor", "--json")
        rows = _rows(text)
        assert rows["signers"]["ok"] and rows["signing requests"]["ok"]


# -- the hook --------------------------------------------------------------------------


def test_an_agents_edit_of_the_revoked_list_is_refused(repo):
    auth = Authenticator()
    _config([_signer(auth)])
    after = yaml.safe_load(home.user_config_path().read_text())
    after["signing"]["revoked"] = [{"key_id": "x", "revoked": "2026-12-04"}]
    payload = {"tool_name": "Write", "tool_input": {
        "file_path": str(home.user_config_path()), "content": yaml.safe_dump(after)}}
    judged = gate(context(repo, payload=payload), HOOK)
    assert judged.blocks
    assert any("signer revoke" in fix for fix in judged.verdict.fixes)
    assert any("Approve" in fix for fix in judged.verdict.fixes)

