"""``invariant oracle web pair``: the code a new device needs, and its link (ADR-008 D3).

With ``--to <signer>`` it is done on the word of a device that is trusted already
(ADR-045 I19, I19B): a passkey is asked for first, on the oracle page, and only a
signature makes the code. A Mac no other device could reach is refused before anybody is
asked, and again once it is signed, before that is spent.

The code and the link are secrets for as long as they work. They are in what the command
answers and nowhere else: not in the request, not in the record of it, not in a line that
says what is waited for.
"""

from __future__ import annotations

import sys
import time
from collections.abc import Callable, Iterable
from typing import Any

from ..core import home
from ..core.errors import InvariantError
from ..core.signing import Confirmation, SigningRefused, SigningRequest
from ..core.signingstore import LOG_NAME, RulingLog, signing_home
from ..domains.signing import Declined, Held, RulingSigning, Waiting
from ..oracle.devices import DeviceStore, checked_wish, display_code

#: The command as a signed plan names it.
COMMAND = "oracle web pair"
#: What can go wrong, for the request and its lines alike.
WARNING = "That device can then read every project and talk to its agents."
#: What its ``blocked`` says of a Mac no other device could reach.
NO_ADDRESS = "no-address"
_NO_ADDRESS = ("this Mac has no address in your private network now, so no other device could "
               "open Oracle. Connect it, then run this again")

#: The links a path has on this Mac, none where no other device could open one.
Links = Callable[[str], list[str]]


def links_of(addresses: Callable[[], Iterable[str]], port: int, *,
             loopback: bool = False) -> Links:
    """Where the page is served: over HTTPS at its name and nowhere else once a
    certificate is kept (ADR-008 D22), else at each address in the private network, else
    with ``loopback`` on this Mac alone."""
    from ..oracle.home import oracle_home
    from ..oracle.tls import read_certificate
    from ..oracle.web import LOOPBACK, tailnet_addresses, url_for

    def links(path: str) -> list[str]:
        found = tailnet_addresses(addresses())
        if not found:
            return [url_for(LOOPBACK, port, path)] if loopback else []
        kept = read_certificate(oracle_home())
        if kept is not None and kept.not_after > time.time():
            return [f"https://{kept.name}:{port}{path}"]
        return [url_for(address, port, path) for address in found]

    return links


def pair(store: DeviceStore, name: str | None, ttl: float, links: Links, to: str | None = None,
         *, announce: Callable[[SigningRequest], None] = lambda _: None,
         clock: Callable[[], float] = time.time, sleep: Callable[[float], None] = time.sleep,
         run: str | None = None) -> dict[str, Any]:
    """Ask ``to`` for the yes, where one is named, then make the code. ``run`` is the
    page's run it belongs to, whose user is looking: nobody is told of it then."""
    name = checked_wish(name, ttl)
    signed: dict[str, Any] = {}
    if to is not None:
        signed = _signed(store, name, ttl, links, to, announce, clock, sleep, run)
        if not signed["written"]:
            return signed
    made = store.issue(name, ttl)
    return {**signed, "id": made.id, "code": made.code, "name": made.name,
            "expires": made.expires, "links": links(f"/pair?code={display_code(made.code)}")}


def _signed(store: DeviceStore, name: str | None, ttl: float, links: Links, to: str,
            announce: Callable[[SigningRequest], None], clock: Callable[[], float],
            sleep: Callable[[float], None], run: str | None) -> dict[str, Any]:
    """The request and its signature, whose record is in this Mac's own log by then."""
    def refused(why: str, **more: Any) -> dict[str, Any]:
        return {"written": False, "refused": why, "signed": None, **more}

    def ready() -> str | None:
        """Why no code could be made now, or one nobody could use."""
        try:
            store.pending()
        except InvariantError as exc:
            return str(exc)
        return None if links("/") else _NO_ADDRESS

    def not_ready(why: str, **more: Any) -> dict[str, Any]:
        return refused(why, **({"blocked": NO_ADDRESS} if why == _NO_ADDRESS else {}), **more)

    why = ready()
    if why is not None:
        return not_ready(why)
    config = home.load_user_config()
    minutes = home.wait_minutes(config)
    plan = Confirmation(
        command=COMMAND, project="", files=(), question="Trust one more device?",
        shown=("Trust one more device",
               f"  it goes by: {name or 'what its browser says it is'}",
               f"  a link and a code, which work once, for {minutes_of(ttl)}",
               f"WARNING: {WARNING}"),
        # Each of the page's runs is a plan of its own, so a "Go back" answers for one.
        payload={"name": name, "ttl": ttl, "warning": WARNING,
                 **({"run": run} if run is not None else {})})

    def waiting(request: SigningRequest) -> None:
        print("\n".join([*plan.shown, (
            f"waiting for a signature: request {request.id} asks {request.who} to sign it on "
            f"the oracle page (up to {minutes:g} min)")]), file=sys.stderr, flush=True)

    flow = RulingSigning(signing_home(), home.signers_of(config), announce, clock=clock,
                         sleep=sleep, wait_seconds=minutes * 60, waiting=waiting)
    try:
        outcome = flow.confirm(plan, by=to, run=run, ready=ready)
    except SigningRefused as exc:
        return refused(str(exc))
    if isinstance(outcome, Declined):
        return refused("declined", request=outcome.request.id, declined={"note": outcome.note})
    if isinstance(outcome, Waiting):
        return refused("not signed yet", request=outcome.request.id)
    if isinstance(outcome, Held):
        return not_ready(outcome.why, request=outcome.request.id)
    RulingLog(home.invariant_home() / LOG_NAME).append(outcome.record)
    return {"written": True, "refused": None, "signed": outcome.record.id}


def minutes_of(seconds: float) -> str:
    if seconds >= 60 and seconds % 60 == 0:
        minutes = int(seconds // 60)
        return f"{minutes} minute{'' if minutes == 1 else 's'}"
    return f"{seconds:g} seconds"


def said(done: dict[str, Any], ttl: float) -> str:
    """What the command answers, as a person reads it."""
    if done.get("written") is False:
        return f"refused: {done['refused']}. No code was made."
    lines = [f"pairing code for {done['name'] or 'one device'}: {display_code(done['code'])}",
             f"  it works once, for {minutes_of(ttl)}"]
    if done["links"]:
        lines.append("  open on the device, while the page is served "
                     "('invariant oracle install --web', or 'invariant oracle web'):")
        lines.extend(f"    {link}" for link in done["links"])
    else:
        lines.append(
            "  no Tailscale address on this Mac yet; start Tailscale, run "
            "'invariant oracle web', and open its address with /pair on the device")
    if done.get("signed"):
        lines.append(f"  signed: {done['signed']}")
    return "\n".join(lines)
