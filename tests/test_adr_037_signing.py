"""ADR-037 increment 1: the signing core, the signing home and the signed flow.

``core/signing`` (the planned confirmation, its digest, the challenge, the
CBOR reader and the WebAuthn checks), ``core/signingstore`` (the signing home
and the log) and ``domains/signing`` (the flow behind ``_confirmed``, the
enrolment) are driven with a passkey the test makes (``webauthn_fake``).
"""

from __future__ import annotations

import json
import os
import stat

import pytest
from webauthn_fake import AT, ORIGIN, RP_ID, UP, UV, Authenticator, b64url, cbor

from invariant.core import signing
from invariant.core.home import invariant_home
from invariant.core.signing import (
    Assertion,
    Confirmation,
    Signer,
    SigningRefused,
    SigningRequest,
    challenge,
    file_change,
    read_cbor,
    read_registration,
    verify_assertion,
)
from invariant.core.signingstore import RulingLog, SigningHome
from invariant.domains.signing import (
    Enrolled,
    RulingSigning,
    Signed,
    SignerEnrolment,
    Waiting,
)

NOW = 1_764_500_000


def _plan(**extra) -> Confirmation:
    fields = {
        "command": "guidelines except", "project": "example.org/acme/widgets",
        "files": (file_change("docs/guidelines/ruleset.yaml", "a: 1\n", "a: 2\n"),),
        "shown": ("guidelines except: in docs/guidelines/ruleset.yaml",),
        "question": "Record this exception?", "payload": {"file": "docs/guidelines/ruleset.yaml"},
    }
    fields.update(extra)
    return Confirmation(**fields)


def _signer(auth: Authenticator, name: str = "Ada") -> Signer:
    return Signer(name=name, key_id=auth.key_id, public_key=auth.public_key, rp_id=auth.rp_id,
                  added="2026-11-30")


# -- the planned confirmation and its digest ----------------------------------------


def test_the_digest_is_sha256_over_the_canonical_plan_and_moves_with_any_field():
    plan = _plan()
    assert plan.digest() == signing.sha256_hex(plan.canonical())
    assert json.loads(plan.canonical()) == plan.to_dict()
    assert b'": ' not in plan.canonical() and b'", ' not in plan.canonical()
    assert Confirmation.from_dict(plan.to_dict()) == plan
    for change in ({"question": "Other?"}, {"project": "x"}, {"payload": {"file": "y"}},
                   {"files": (file_change("docs/guidelines/ruleset.yaml", "a: 1\n", "a: 3\n"),)},
                   {"shown": ("another line",)}):
        assert _plan(**change).digest() != plan.digest()


def test_a_file_change_hashes_its_texts_and_spells_an_absent_file_null():
    change = file_change("r.yaml", None, "x")
    assert change.before is None
    assert change.after == signing.sha256_hex(b"x")
    assert change.to_dict() == {"path": "r.yaml", "before": None, "after": change.after}


def test_the_challenge_binds_the_digest_the_nonce_who_and_when():
    one = challenge("d" * 64, "n", "Ada", NOW)
    assert len(one) == 32
    assert one == signing.hashlib.sha256(f"{'d' * 64}|n|Ada|{NOW}".encode()).digest()
    assert challenge("d" * 64, "n", "Bob", NOW) != one
    assert challenge("d" * 64, "m", "Ada", NOW) != one
    assert challenge("d" * 64, "n", "Ada", NOW + 1) != one


def test_base64url_round_trips_and_refuses_what_it_cannot_read():
    assert signing.unb64url(signing.b64url(b"\x00\xff abc")) == b"\x00\xff abc"
    with pytest.raises(SigningRefused):
        signing.unb64url("not base64!")


# -- CBOR ---------------------------------------------------------------------------


@pytest.mark.parametrize("value", [
    0, 23, 24, 255, 256, 65535, 65536, 2**32, -1, -7, -300, b"", b"\x01" * 30, "fmt", "é" * 20,
    [], [1, [2, 3]], {"a": 1, 3: -7}, True, False, None,
])
def test_cbor_reads_what_an_authenticator_writes(value):
    assert read_cbor(cbor(value)) == value


@pytest.mark.parametrize("raw", [
    b"", b"\x18", b"\x5f", b"\x9f", b"\xf9\x00\x00", b"\x41", b"\x01\x02", b"\xc1\x00",
    b"\xa1\xa0\x01",
])
def test_cbor_refuses_what_it_does_not_read(raw):
    with pytest.raises(SigningRefused):
        read_cbor(raw)


# -- registration -------------------------------------------------------------------


def test_a_passkey_made_on_the_page_reads_as_its_credential():
    auth = Authenticator()
    nonce = os.urandom(32)
    attestation, client = auth.create(nonce)
    credential = read_registration(attestation, client, rp_id=RP_ID, challenge=nonce)
    assert credential.key_id == auth.key_id
    assert credential.public_key == auth.public_key
    assert credential.rp_id == RP_ID


@pytest.mark.parametrize("change, why", [
    ({"kind": "webauthn.get"}, "webauthn.create"),
    ({"origin": "https://evil.example"}, "origin"),
    ({"origin": f"http://{RP_ID}"}, "origin"),
    ({"rp_id": "other.ts.net"}, "RP id"),
    ({"flags": AT | UP}, "user verification"),
    ({"flags": AT | UV}, "user presence"),
    ({"flags": UP | UV}, "attested"),
    ({"cose": {1: 2, 3: -8, -1: 1, -2: b"x" * 32, -3: b"y" * 32}}, "ES256"),
    ({"cose": {1: 1, 3: -7}}, "EC2"),
    ({"cose": {1: 2, 3: -7, -1: 1, -2: b"x" * 31, -3: b"y" * 32}}, "coordinates"),
    ({"cose": {1: 2, 3: -7, -1: 1, -2: b"\x00" * 32, -3: b"\x00" * 32}}, "P-256"),
])
def test_a_registration_that_does_not_hold_is_refused(change, why):
    auth = Authenticator()
    nonce = os.urandom(32)
    attestation, client = auth.create(nonce, **change)
    with pytest.raises(SigningRefused, match=why):
        read_registration(attestation, client, rp_id=RP_ID, challenge=nonce)


def test_a_registration_for_another_challenge_or_malformed_is_refused():
    auth = Authenticator()
    attestation, client = auth.create(b"1" * 32)
    with pytest.raises(SigningRefused, match="challenge"):
        read_registration(attestation, client, rp_id=RP_ID, challenge=b"2" * 32)
    with pytest.raises(SigningRefused, match="client data"):
        read_registration(attestation, b"not json", rp_id=RP_ID, challenge=b"1" * 32)
    with pytest.raises(SigningRefused, match="attestation"):
        read_registration(cbor([1]), client, rp_id=RP_ID, challenge=b"1" * 32)
    with pytest.raises(SigningRefused, match="authenticator data"):
        read_registration(cbor({"fmt": "none", "authData": b"short"}), client, rp_id=RP_ID,
                          challenge=b"1" * 32)


# -- assertions ---------------------------------------------------------------------


def test_an_assertion_from_the_signers_key_verifies():
    auth = Authenticator()
    nonce = os.urandom(32)
    assertion = Assertion.from_dict(auth.get(nonce))
    verify_assertion(assertion, auth.public_key, rp_id=RP_ID, challenge=nonce)


@pytest.mark.parametrize("change, why", [
    ({"kind": "webauthn.create"}, "webauthn.get"),
    ({"origin": "https://evil.example"}, "origin"),
    ({"rp_id": "other.ts.net"}, "RP id"),
    ({"flags": UP}, "user verification"),
    ({"flags": UV}, "user presence"),
])
def test_an_assertion_that_does_not_hold_is_refused(change, why):
    auth = Authenticator()
    nonce = os.urandom(32)
    assertion = Assertion.from_dict(auth.get(nonce, **change))
    with pytest.raises(SigningRefused, match=why):
        verify_assertion(assertion, auth.public_key, rp_id=RP_ID, challenge=nonce)


def test_a_signature_of_another_challenge_or_key_is_refused():
    auth, other = Authenticator(), Authenticator()
    assertion = Assertion.from_dict(auth.get(b"1" * 32))
    with pytest.raises(SigningRefused, match="challenge"):
        verify_assertion(assertion, auth.public_key, rp_id=RP_ID, challenge=b"2" * 32)
    with pytest.raises(SigningRefused, match="signature"):
        verify_assertion(assertion, other.public_key, rp_id=RP_ID, challenge=b"1" * 32)
    forged = Assertion.from_dict({**auth.get(b"1" * 32), "signature": b64url(b"\x30\x00")})
    with pytest.raises(SigningRefused, match="signature"):
        verify_assertion(forged, auth.public_key, rp_id=RP_ID, challenge=b"1" * 32)
    with pytest.raises(SigningRefused, match="public key"):
        verify_assertion(assertion, b64url(b"\x04" + b"\x00" * 64), rp_id=RP_ID,
                         challenge=b"1" * 32)


@pytest.mark.parametrize("raw", [
    None, [], {"key_id": "a"}, {"key_id": "", "authenticator_data": "a", "client_data_json": "a",
                                "signature": "a"},
])
def test_an_assertion_of_another_shape_is_refused(raw):
    with pytest.raises(SigningRefused):
        Assertion.from_dict(raw)


def test_origin_must_be_https_on_the_rp_host():
    assert signing.origin_matches(ORIGIN, RP_ID)
    assert signing.origin_matches(f"https://{RP_ID}", RP_ID)
    assert not signing.origin_matches(f"https://{RP_ID}.evil.example", RP_ID)
    assert not signing.origin_matches(42, RP_ID)


def test_a_signer_and_a_record_round_trip():
    auth = Authenticator()
    signer = _signer(auth)
    assert Signer.from_dict(signer.to_dict()) == signer
    with pytest.raises(SigningRefused):
        Signer.from_dict({"name": "Ada"})
    request = SigningRequest(id="a" * 12, digest="d" * 64, nonce="n", who="Ada", when=NOW,
                             expires=NOW + 10, keys=(auth.key_id,), rp_id=RP_ID,
                             plan=_plan().to_dict())
    assert SigningRequest.from_dict(request.to_dict()) == request
    record = request.record(Assertion.from_dict(auth.get(request.challenge())))
    assert record.id == "sr-" + "a" * 12
    assert signing.SignedRecord.from_dict(record.to_dict()) == record
    with pytest.raises(SigningRefused):
        SigningRequest.from_dict({"id": "x"})


# -- the signing home ---------------------------------------------------------------


def _home() -> SigningHome:
    return SigningHome(invariant_home() / "signing")


def test_the_signing_home_is_private_and_files_finds_and_spends_a_request():
    home = _home()
    plan = _plan()
    request = home.file(plan, who="Ada", keys=("k",), rp_id=RP_ID, now=NOW)
    assert stat.S_IMODE(home.root.stat().st_mode) == 0o700
    path = home.root / "requests" / f"{request.id}.json"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert len(request.id) == 12 and request.expires == NOW + signing.REQUEST_HOURS * 3600
    assert home.find(plan.digest(), "Ada") == request
    assert home.find(plan.digest(), "Bob") is None
    assert [r.id for r in home.open_requests(NOW)] == [request.id]
    assert home.open_requests(request.expires + 1) == []
    home.spend(request, "sr-" + request.id)
    assert home.find(plan.digest(), "Ada") is None
    with pytest.raises(SigningRefused, match="spent"):
        home.spend(request, "sr-" + request.id)


def test_a_request_keeps_one_signature():
    home = _home()
    request = home.file(_plan(), who="Ada", keys=("k",), rp_id=RP_ID, now=NOW)
    assert home.signature(request.id) is None
    assertion = Assertion(key_id="k", authenticator_data="a", client_data_json="b",
                          signature="c")
    home.put_signature(request.id, assertion, at=NOW + 5)
    stored, at = home.signature(request.id)
    assert stored == assertion and at == NOW + 5
    with pytest.raises(SigningRefused, match="already"):
        home.put_signature(request.id, assertion, at=NOW + 6)
    with pytest.raises(SigningRefused, match="no signing request"):
        home.put_signature("ffffffffffff", assertion, at=NOW)
    assert home.request("ffffffffffff") is None
    assert home.request("../x") is None


def test_registrations_and_challenges_are_kept_and_dropped():
    home = _home()
    issued = home.issue_challenge(now=NOW)
    assert home.take_challenge(issued.id, now=NOW + 1) == issued.challenge
    assert home.take_challenge(issued.id, now=NOW + 1) is None
    late = home.issue_challenge(now=NOW)
    assert home.take_challenge(late.id, now=NOW + signing.CHALLENGE_SECONDS + 1) is None
    pending = home.add_registration(name="Ada", key_id="k", public_key="p", rp_id=RP_ID,
                                    now=NOW)
    assert home.registration(pending["id"]) == pending
    assert [p["id"] for p in home.registrations()] == [pending["id"]]
    assert home.drop_registration(pending["id"])
    assert home.registrations() == []


def test_issuing_a_challenge_drops_the_expired_ones():
    # BUG_175: the page fetches options before the tap, so a challenge an
    # attempt left behind is never taken; the next issue drops it.
    home = _home()
    stale = home.issue_challenge(now=NOW)
    live = home.issue_challenge(now=NOW + signing.CHALLENGE_SECONDS - 10)
    home.write("challenges/abcdefabcdef.json", ["not a challenge"])
    fresh = home.issue_challenge(now=NOW + signing.CHALLENGE_SECONDS + 1)
    assert home.list_ids("challenges") == sorted([live.id, fresh.id])
    assert home.take_challenge(stale.id, now=NOW + 1) is None
    assert home.take_challenge(live.id, now=NOW + signing.CHALLENGE_SECONDS + 1) == live.challenge


def test_the_log_appends_one_record_a_line_after_admitting_it(tmp_path):
    admitted = []
    log = RulingLog(tmp_path / "docs" / "guidelines" / "signed-rulings.jsonl", admitted.extend)
    auth = Authenticator()
    request = SigningRequest(id="b" * 12, digest="d" * 64, nonce="n", who="Ada", when=NOW,
                             expires=NOW + 10, keys=(auth.key_id,), rp_id=RP_ID,
                             plan=_plan().to_dict())
    record = request.record(Assertion.from_dict(auth.get(request.challenge())))
    log.append(record)
    log.append(record)
    lines = log.path.read_text().splitlines()
    assert [json.loads(line)["id"] for line in lines] == [record.id, record.id]
    assert admitted == [log.path, log.path]


# -- the flow -----------------------------------------------------------------------


class Clock:
    def __init__(self) -> None:
        self.now = float(NOW)
        self.slept: list[float] = []
        self.on_sleep = None

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds
        if self.on_sleep is not None:
            self.on_sleep()


class MemoryLog:
    def __init__(self) -> None:
        self.records = []

    def append(self, record) -> None:
        self.records.append(record)


def _flow(signers, clock, notices=None, wait=60.0):
    notices = [] if notices is None else notices
    return RulingSigning(_home(), signers, notices.append, clock=clock, sleep=clock.sleep,
                         wait_seconds=wait)


def test_a_signature_given_while_waiting_is_verified_spent_and_logged():
    auth = Authenticator()
    clock, notices, log = Clock(), [], MemoryLog()
    flow = _flow([_signer(auth)], clock, notices)

    def sign_on_the_phone():
        home = _home()
        (request,) = home.open_requests(int(clock.now))
        home.put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                           at=int(clock.now))

    clock.on_sleep = sign_on_the_phone
    outcome = flow.confirm(_plan(), by="Ada", log=log)
    assert isinstance(outcome, Signed)
    assert outcome.record.who == "Ada" and outcome.record.digest == _plan().digest()
    assert log.records == [outcome.record]
    assert [n.id for n in notices] == [outcome.record.id[3:]]
    assert _home().find(_plan().digest(), "Ada") is None


def test_a_timeout_names_the_request_and_a_rerun_uses_a_later_signature():
    auth = Authenticator()
    clock, notices, log = Clock(), [], MemoryLog()
    outcome = _flow([_signer(auth)], clock, notices, wait=10).confirm(_plan(), by="Ada",
                                                                      log=log)
    assert isinstance(outcome, Waiting)
    assert clock.slept and sum(clock.slept) >= 10
    request = outcome.request
    _home().put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                          at=int(clock.now))
    again = _flow([_signer(auth)], clock, notices, wait=10).confirm(_plan(), by="Ada", log=log)
    assert isinstance(again, Signed) and again.record.id == "sr-" + request.id
    assert len(notices) == 1


def test_a_tampered_plan_is_another_digest_and_never_uses_the_signature():
    auth = Authenticator()
    clock = Clock()
    first = _flow([_signer(auth)], clock, wait=0).confirm(_plan(), by="Ada", log=MemoryLog())
    request = first.request
    _home().put_signature(request.id, Assertion.from_dict(auth.get(request.challenge())),
                          at=NOW)
    changed = _flow([_signer(auth)], clock, wait=0).confirm(_plan(question="Other?"), by="Ada",
                                                            log=MemoryLog())
    assert isinstance(changed, Waiting) and changed.request.id != request.id


def test_a_bad_signature_a_foreign_key_a_late_one_and_a_replay_are_refused():
    auth, stranger = Authenticator(), Authenticator()
    clock = Clock()
    home = _home()
    request = _flow([_signer(auth)], clock, wait=0).confirm(_plan(), by="Ada",
                                                            log=MemoryLog()).request
    home.put_signature(request.id, Assertion.from_dict(stranger.get(request.challenge())),
                       at=NOW)
    with pytest.raises(SigningRefused, match="not one of Ada's keys"):
        _flow([_signer(auth)], clock, wait=0).confirm(_plan(), by="Ada", log=MemoryLog())

    request2 = home.file(_plan(question="Two?"), who="Ada", keys=(auth.key_id,), rp_id=RP_ID,
                         now=NOW)
    home.put_signature(request2.id, Assertion.from_dict(auth.get(b"x" * 32)), at=NOW)
    with pytest.raises(SigningRefused, match="challenge"):
        _flow([_signer(auth)], clock, wait=0).confirm(_plan(question="Two?"), by="Ada",
                                                      log=MemoryLog())

    request3 = home.file(_plan(question="Three?"), who="Ada", keys=(auth.key_id,), rp_id=RP_ID,
                         now=NOW)
    home.put_signature(request3.id, Assertion.from_dict(auth.get(request3.challenge())),
                       at=request3.expires + 1)
    with pytest.raises(SigningRefused, match="after the request expired"):
        _flow([_signer(auth)], clock, wait=0).confirm(_plan(question="Three?"), by="Ada",
                                                      log=MemoryLog())

    request4 = home.file(_plan(question="Four?"), who="Ada", keys=(auth.key_id,), rp_id=RP_ID,
                         now=NOW)
    home.put_signature(request4.id, Assertion.from_dict(auth.get(request4.challenge())), at=NOW)
    flow = _flow([_signer(auth)], clock, wait=0)
    assert isinstance(flow.confirm(_plan(question="Four?"), by="Ada", log=MemoryLog()), Signed)
    with pytest.raises(SigningRefused, match="spent"):
        home.spend(request4, "sr-" + request4.id)


def test_who_signs_is_the_named_signer_or_the_only_one():
    ada, bob = Authenticator(), Authenticator()
    clock = Clock()
    both = [_signer(ada), _signer(bob, "Bob")]
    with pytest.raises(SigningRefused, match="names no registered signer"):
        _flow(both, clock, wait=0).confirm(_plan(), by="Eve", log=MemoryLog())
    with pytest.raises(SigningRefused, match="several signers"):
        _flow(both, clock, wait=0).confirm(_plan(), by=None, log=MemoryLog())
    only = _flow([_signer(ada)], clock, wait=0).confirm(_plan(), by=None, log=MemoryLog())
    assert only.request.who == "Ada" and only.request.keys == (ada.key_id,)
    with pytest.raises(SigningRefused, match="no signer"):
        _flow([], clock, wait=0).confirm(_plan(), by="Ada", log=MemoryLog())


def test_an_expired_open_request_is_filed_again():
    auth = Authenticator()
    clock = Clock()
    first = _flow([_signer(auth)], clock, wait=0).confirm(_plan(), by="Ada", log=MemoryLog())
    clock.now = first.request.expires + 1
    second = _flow([_signer(auth)], clock, wait=0).confirm(_plan(), by="Ada", log=MemoryLog())
    assert second.request.id != first.request.id


def test_a_notice_that_fails_does_not_stop_the_wait():
    auth = Authenticator()
    clock = Clock()

    def broken(_request):
        raise RuntimeError("no push")

    flow = RulingSigning(_home(), [_signer(auth)], broken, clock=clock, sleep=clock.sleep,
                         wait_seconds=0)
    outcome = flow.confirm(_plan(), by="Ada", log=MemoryLog())
    assert isinstance(outcome, Waiting) and "no push" in outcome.note


# -- enrolment ----------------------------------------------------------------------


def test_a_pending_registration_becomes_a_signer_once():
    written = []
    home = _home()
    pending = home.add_registration(name="Ada", key_id="k1", public_key="p", rp_id=RP_ID,
                                    now=NOW)
    enrol = SignerEnrolment(home, written.append)
    assert enrol.pending(pending["id"])["name"] == "Ada"
    outcome = enrol.add(pending["id"], existing=[], today="2026-11-30")
    assert isinstance(outcome, Enrolled)
    assert written == [Signer(name="Ada", key_id="k1", public_key="p", rp_id=RP_ID,
                              added="2026-11-30")]
    assert home.registrations() == []
    with pytest.raises(SigningRefused, match="no pending registration"):
        enrol.add(pending["id"], existing=[], today="2026-11-30")
    again = home.add_registration(name="Ada", key_id="k1", public_key="p", rp_id=RP_ID, now=NOW)
    with pytest.raises(SigningRefused, match="already registered"):
        enrol.add(again["id"], existing=written, today="2026-11-30")
