"""ADR-045 increment 17: one signature over several projects, and one that is
not used up by a project that is busy.

The plan that is signed names no project, only the fingerprint of each part;
the record in a project's log holds its own part and proves itself. ``ready``
is asked once the signature is there and before it is spent.
"""

from __future__ import annotations

import dataclasses

import pytest
from webauthn_fake import Authenticator

from invariant.core.signing import (
    Assertion,
    Confirmation,
    Part,
    SignedRecord,
    Signer,
    SigningRefused,
    own_part,
    verify_record,
)
from invariant.core.signingstore import SigningHome
from invariant.domains.signing import Held, RulingSigning, Signed


@pytest.fixture
def key():
    return Authenticator()


@pytest.fixture
def desk(tmp_path):
    return SigningHome(tmp_path / "signing")


def parts(*projects):
    return tuple(Part(project=name, file="invariant.yaml", before="a" * 64, after="b" * 64,
                      digits=f"{at:016d}") for at, name in enumerate(projects))


def plan(*of):
    return Confirmation("config set", "", (), ("Usual route: A new feature -> A fix",),
                        "Change it?", {"key": "k", "parts": [part.fingerprint() for part in of]})


def flow(desk, key, *, sign=True):
    clock = [1_764_500_000.0]

    def sleep(seconds):
        clock[0] += seconds
        for request in desk.open_requests(int(clock[0])) if sign else ():
            if desk.signature(request.id) is None:
                desk.put_signature(request.id, Assertion.from_dict(key.get(request.challenge())),
                                   at=int(clock[0]))

    told = []
    signer = Signer("Ada", key.key_id, key.public_key, key.rp_id, "2026-01-02")
    made = RulingSigning(desk, [signer], told.append, clock=lambda: clock[0], sleep=sleep,
                         wait_seconds=30)
    return made, signer, told


class TestPart:
    def test_its_fingerprint_covers_every_field(self):
        (one,) = parts("billing")
        prints = {one.fingerprint()} | {
            dataclasses.replace(one, **{field.name: "x"}).fingerprint()
            for field in dataclasses.fields(one)}
        assert len(prints) == 1 + len(dataclasses.fields(one))
        assert Part.from_dict(one.to_dict()) == one

    def test_the_digits_are_new_each_time(self):
        made = {Part.of("billing", "f", "a", "b").digits for _ in range(20)}
        assert len(made) == 20 and all(len(d) == 16 and d.isdigit() for d in made)
        one = Part.of("billing", "f", None, "b")
        assert one.before is None and len(one.after) == 64

    @pytest.mark.parametrize("raw", [None, [], {}, {"project": "a"}, {
        "project": 1, "file": "f", "before": None, "after": None, "digits": "0"}])
    def test_one_that_cannot_be_read(self, raw):
        with pytest.raises(SigningRefused):
            Part.from_dict(raw)


class TestOneSignatureForSeveral:
    def test_each_record_proves_itself_and_names_no_other(self, desk, key):
        both = parts("billing", "website")
        made, signer, _ = flow(desk, key)
        signed = made.confirm(plan(*both), by=None, parts=both)
        assert isinstance(signed, Signed)
        for part, other in (both, both[::-1]):
            record = SignedRecord.from_dict(signed.record.with_part(part).to_dict())
            assert verify_record(record, [signer]) == signer
            assert own_part(record, part.project) == part
            assert other.project not in str(record.to_dict())
            with pytest.raises(SigningRefused, match="another project"):
                own_part(record, other.project)

    def test_a_part_that_was_changed_or_put_in_does_not_hold(self, desk, key):
        both = parts("billing", "website")
        made, _, _ = flow(desk, key)
        record = made.confirm(plan(*both), by=None, parts=both).record
        (stranger,) = parts("shop")
        for wrong in (stranger, dataclasses.replace(both[0], after="c" * 64)):
            with pytest.raises(SigningRefused, match="not one the signature covers"):
                own_part(record.with_part(wrong), wrong.project)
        with pytest.raises(SigningRefused, match="names no part"):
            own_part(record, "billing")

    def test_a_record_without_a_part_reads_as_before(self, desk, key):
        made, _, _ = flow(desk, key)
        record = made.confirm(plan(), by=None).record
        assert "part" not in record.to_dict()
        assert SignedRecord.from_dict(record.to_dict()) == record

    def test_the_request_holds_every_part_and_who_asked_for_it(self, desk, key):
        both = parts("billing", "website")
        made, _, told = flow(desk, key, sign=False)
        made.confirm(plan(*both), by=None, parts=both, run="r1")
        (request,) = desk.open_requests(0)
        assert (request.parts, request.run) == (both, "r1")
        # Whoever started it is looking at it, so nobody is told.
        assert told == []
        made.confirm(plan(), by=None)
        plain = next(one for one in desk.open_requests(0) if one.run is None)
        assert len(told) == 1 and not {"parts", "run"} & set(plain.to_dict())

    def test_the_same_change_asked_again_finds_its_request(self, desk, key):
        """The digits are random, so the plan is made with the ones asked before."""
        asked = parts("billing")
        made, _, _ = flow(desk, key, sign=False)
        made.confirm(plan(*asked), by=None, parts=asked)
        again = [Part.of("billing", "invariant.yaml", None, None)]
        again = [dataclasses.replace(again[0], before="a" * 64, after="b" * 64)]
        assert made.asked_before(tuple(again)) == asked
        other = [dataclasses.replace(again[0], after="c" * 64)]
        assert made.asked_before(tuple(other)) == tuple(other)


class TestReady:
    def test_a_busy_project_leaves_the_signature_unspent(self, desk, key):
        made, _, _ = flow(desk, key)
        held = made.confirm(plan(), by=None, ready=lambda: "It is busy.")
        assert isinstance(held, Held) and held.why == "It is busy."
        assert desk.request(held.request.id).spent is None
        asked = []
        signed = made.confirm(plan(), by=None, ready=lambda: asked.append(1))
        assert isinstance(signed, Signed) and asked == [1]
        assert desk.request(held.request.id).spent == signed.record.id

    def test_it_is_asked_once_the_signature_holds(self, desk, key):
        made, _, _ = flow(desk, key, sign=False)
        asked = []
        made.confirm(plan(), by=None, ready=lambda: asked.append(1))
        assert asked == []
        (request,) = desk.open_requests(0)
        bad = {**key.get(request.challenge()), "signature": "AAAA"}
        desk.put_signature(request.id, Assertion.from_dict(bad), at=request.when)
        with pytest.raises(SigningRefused):
            made.confirm(plan(), by=None, ready=lambda: asked.append(1))
        assert asked == []
