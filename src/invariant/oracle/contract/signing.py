"""A request to sign something, and who can sign (ADR-045 I13).

What is signed is a plan the engine wrote down; nothing here carries it back.
An answer names the request alone, by the 12 hex digits of its id, so what is
written is what was shown. Times are in seconds since 1970, by the Mac's
clock, and what a passkey takes and gives is base64url text.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .core import Feature, Route
from .shared import Change, Detail, Follows, SettingAsk, SigningOffer, Ways

# -- a request -------------------------------------------------------------------------


@dataclass(frozen=True)
class Answered:
    """What became of a request once it was answered.

    ``over`` stands above ``title``, "Signed as Ada" over "A one-time pass".
    ``note`` is what the user wrote with a no and ``way`` the title of the way
    they asked for instead, each null where there is none.
    """

    over: str
    title: str
    says: tuple[str, ...]
    facts: tuple[Detail, ...]
    note: str | None
    way: str | None


@dataclass(frozen=True)
class Signoff:
    """What an agent asks the user to sign, whole.

    ``project``, ``name`` and ``tint`` are null for the Mac itself. ``says`` is
    the first line. ``follows``, ``recorded``, ``reason`` and ``warning`` are
    null where there is nothing to say, and ``more`` is what stands behind
    "More about this choice". ``signs`` is the plain table of what is signed,
    empty where the engine has no words for it, and ``lines`` the plan's own
    lines, always whole. ``ask`` is what the passkey is asked, null where this
    page cannot sign it, which ``signing`` explains. ``others`` are the other
    ways through, null where the request came with none. ``said`` is null
    while ``state`` is ``open``.
    """

    id: str
    project: str | None
    name: str | None
    tint: int | None
    state: Literal["open", "signed", "declined", "ended"]
    title: str
    says: str
    since: float
    ends: float
    does: str
    follows: Follows | None
    recorded: str | None
    more: tuple[Detail, ...]
    who: str
    reason: str | None
    warning: str | None
    signs: tuple[Detail, ...]
    lines: tuple[str, ...]
    signing: SigningOffer
    ask: SettingAsk | None
    others: Ways | None
    said: Answered | None
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Signature:
    """What the passkey gave, and the request it is for. For a new passkey that
    waits for a yes, ``request`` is that key's own waiting id."""

    request: str
    key_id: str
    authenticator_data: str
    client_data_json: str
    signature: str


@dataclass(frozen=True)
class Declining:
    """A no. ``note`` is what the agent reads, or null, and ``way`` the id of the
    way asked for instead, one the request offers, or null."""

    request: str
    note: str | None
    way: str | None


# -- who can sign ----------------------------------------------------------------------


@dataclass(frozen=True)
class Here:
    """This device: whether it can make a passkey and why not, or null, and
    whether it ``has`` one that can sign already."""

    can: bool
    why_not: str | None
    has: bool


@dataclass(frozen=True)
class NewKey:
    """A passkey that was made and signs nothing until somebody says yes.
    ``device`` is null where the Mac does not know it. ``ask`` is null where
    this page cannot approve it; ``line`` approves it at the Mac."""

    pending: str
    name: str
    device: str | None
    at: float
    ask: SettingAsk | None
    line: str


@dataclass(frozen=True)
class SigningKey:
    """One passkey that can sign. ``devices`` are the devices known to hold it,
    ``here`` says that this is one. ``added`` is a day as it is read, ``last``
    when it signed last, or null."""

    signer: str
    name: str
    devices: tuple[str, ...]
    here: bool
    added: str
    last: float | None


@dataclass(frozen=True)
class Signers:
    """Who can sign, what waits for a yes, and what this device can do."""

    says: str
    here: Here
    waiting: tuple[NewKey, ...]
    keys: tuple[SigningKey, ...]
    technical: tuple[Detail, ...]


@dataclass(frozen=True)
class Making:
    """What the browser takes to make a passkey, good until ``expires``."""

    challenge_id: str
    challenge: str
    rp_id: str
    user_id: str
    expires: float


@dataclass(frozen=True)
class Made:
    """A passkey the browser made, and the name it signs with."""

    challenge_id: str
    name: str
    attestation_object: str
    client_data_json: str


@dataclass(frozen=True)
class Refusing:
    """"It is not mine": the waiting passkey goes at once."""

    pending: str


@dataclass(frozen=True)
class Removing:
    """The wish to remove a passkey, which another one signs."""

    signer: str


@dataclass(frozen=True)
class Stopping:
    """"Go back" from the passkey while a removal asks for it. The removal ends
    before this is answered."""

    turn: str


GET_REQUEST = Route("GET", "/signing/request", answer=Signoff)
POST_SIGN = Route("POST", "/signing/sign", answer=Signoff, request=Signature)
POST_DECLINE = Route("POST", "/signing/decline", answer=Signoff, request=Declining)
GET_SIGNERS = Route("GET", "/signing/signers", answer=Signers)
POST_BEGIN = Route("POST", "/signing/signers/begin", answer=Making)
POST_ADD = Route("POST", "/signing/signers/add", answer=Signers, request=Made)
POST_APPROVE = Route("POST", "/signing/signers/approve", answer=Signers, request=Signature)
POST_REFUSE = Route("POST", "/signing/signers/refuse", answer=Signers, request=Refusing)
POST_REMOVE = Route("POST", "/signing/signers/remove", answer=Change, request=Removing)
GET_REMOVAL = Route("GET", "/signing/signers/removal", answer=Change)
POST_REMOVAL_SIGN = Route("POST", "/signing/signers/removal/sign", answer=Change, request=Signature)
POST_REMOVAL_STOP = Route("POST", "/signing/signers/removal/stop", answer=Change, request=Stopping)

FEATURE = Feature("signing", "oracle-signing", (
    GET_REQUEST, POST_SIGN, POST_DECLINE, GET_SIGNERS, POST_BEGIN, POST_ADD, POST_APPROVE,
    POST_REFUSE, POST_REMOVE, GET_REMOVAL, POST_REMOVAL_SIGN, POST_REMOVAL_STOP))
