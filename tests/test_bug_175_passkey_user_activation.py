"""Repro for BUG_175 — see the work-item entry.

Register... shows a name prompt and then does nothing: WebKit opens the passkey
sheet only when ``navigator.credentials.create`` (or ``.get``) runs inside the
tap's transient user activation, and a modal prompt or an awaited round trip
before the call spends it. The tap handler must therefore reach the credential
call with no ``await`` and no modal prompt (prompt, confirm, alert) before it.

Fails while the defect is live. When the fix lands, delete the expected-failure
marker on the register case; the assertion must then pass unchanged. The Sign...
case holds today and must keep holding.
"""

from __future__ import annotations

import re

import pytest

from invariant.oracle import panel, webpage


def _script() -> str:
    text = webpage.page("N", panel.WORDS)
    script = text[text.index('<script nonce="N">') + len('<script nonce="N">'):]
    return script[:script.index("</script>")]


def _handler_body(script: str, name: str) -> str:
    start = script.index(f"async function {name}(")
    open_at = script.index("{", start)
    depth = 0
    for at in range(open_at, len(script)):
        if script[at] == "{":
            depth += 1
        elif script[at] == "}":
            depth -= 1
            if depth == 0:
                return script[open_at + 1:at]
    raise AssertionError(f"{name} has no closing brace")


def _spent_before(body: str, call: str) -> list[str]:
    """What, before the credential call, spends the tap's user activation."""
    assert call in body, f"the handler never calls {call}"
    before = body[:body.index(call)].rstrip()
    before = re.sub(r"\bawait$", "", before)  # the await on the credential call itself
    spent = [f"await #{n + 1}" for n, _ in enumerate(re.findall(r"\bawait\b", before))]
    spent += [f"modal {m}()" for m in re.findall(r"\b(prompt|confirm|alert)\s*\(", before)]
    spent += ["promise .then()" for _ in re.findall(r"\.then\s*\(", before)]
    return spent


@pytest.mark.parametrize("handler, call", [
    pytest.param("registerPasskey", "navigator.credentials.create"),
    pytest.param("signRequest", "navigator.credentials.get"),
])
def test_BUG_175_credential_call_runs_inside_the_taps_user_activation(handler, call):
    spent = _spent_before(_handler_body(_script(), handler), call)
    assert spent == [], (
        f"{handler} spends the tap's user activation before {call}: {spent}; "
        "Safari then shows no passkey sheet")
