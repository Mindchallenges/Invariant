"""ADR-040 increment 5: the verdict request retired, no shim (DEC_ADR_040_D10, I5).

Ruling 10, the user's: ``guidelines verdicts propose``, the verdict flow of
``domains/signing`` and the oracle's Verdicts-to-sign card with its routes go.
A judgement verdict is recorded with ``verdicts submit`` and overseen after
the fact, so nothing is left to answer to the old names:

- **The command** is unknown to the parser, refused as any unknown command is.
- **The module** ``cli/signed_verdicts`` is gone.
- **The routes** ``POST /api/signing/reject`` and ``/api/signing/return``
  answer as an unknown path does, refused with nothing kept.
- **The words** of the card are gone from the panel.
- **Data on the Mac.** A request file an earlier version wrote with
  ``kind: verdicts`` still reads, the key ignored, and is written back without
  it; an expired one is neither open nor declinable.
"""

from __future__ import annotations

import importlib.util

import pytest
from test_adr_037_oracle_signing import HOST, NOW, _app, _post, _signer
from test_oracle_web import _paired
from webauthn_fake import Authenticator

from invariant.cli.main import main
from invariant.core.signing import REQUEST_HOURS, SigningRefused, SigningRequest
from invariant.core.signingstore import SigningHome
from invariant.oracle import panel, web
from invariant.oracle.devices import DeviceStore

#: The card's twelve words (ADR-037 D18), none of which the panel holds now.
CARD_WORDS = ("signing_verdicts", "signing_reject", "signing_reject_note",
              "signing_reject_send", "signing_rejected", "signing_keep",
              "signing_sign_kept", "signing_return", "signing_returned",
              "signing_note_needed", "signing_reject_failed", "signing_read")


def test_propose_is_no_command(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["guidelines", "verdicts", "propose", "verdicts.json"])
    assert raised.value.code == 2
    assert "invalid choice: 'propose'" in capsys.readouterr().err


def test_the_module_is_gone():
    assert importlib.util.find_spec("invariant.cli.signed_verdicts") is None


def test_the_card_words_are_gone():
    assert [word for word in CARD_WORDS if word in panel.WORDS] == []


@pytest.mark.parametrize("path", ["/api/signing/reject", "/api/signing/return"])
def test_the_card_routes_answer_as_an_unknown_path(tmp_path, path):
    assert path not in web.SIGNING_PATHS
    store = DeviceStore(tmp_path / "home")
    token = _paired(store)
    app = _app(store, SigningHome(tmp_path / "signing"), [_signer(Authenticator())])
    sent = {"request": "abcdefabcdef", "rule": "r", "note": "n"}
    got = _post(app, path, sent, token)
    unknown = _post(app, "/api/signing/nothing", sent, token)
    assert (got.status, got.body) == (unknown.status, unknown.body)
    assert got.status != 200
    assert HOST


def test_an_old_request_file_with_a_kind_still_reads(tmp_path):
    desk = SigningHome(tmp_path / "signing")
    raw = {"id": "a1b2c3d4e5f6", "digest": "d" * 64, "nonce": "n" * 32, "who": "owner",
           "when": NOW, "expires": NOW + REQUEST_HOURS * 3600, "keys": ["k"],
           "rp_id": "mac.example", "plan": {"command": "guidelines verdicts propose"},
           "spent": None, "kind": "verdicts"}
    request = SigningRequest.from_dict(raw)
    assert request.id == "a1b2c3d4e5f6"
    assert "kind" not in request.to_dict()
    desk.write(f"requests/{request.id}.json", raw)
    assert desk.request(request.id) == request
    after = NOW + REQUEST_HOURS * 3600 + 1
    assert desk.open_requests(after) == []
    with pytest.raises(SigningRefused, match="expired"):
        desk.decline(request.id, None, at=after)
