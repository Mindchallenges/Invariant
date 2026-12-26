"""What an agent asks the user to sign, and who can sign, for the app (ADR-045 I13).

The engine's half of the feature ``oracle-signing``, and its entry. A request is
answered whole, in one read: how it stands, what it does and what follows, what
the passkey is asked, the line for the Mac where this page cannot ask, the other
ways through, and what became of it. ``oracle/signoffwords`` words it and
``oracle/signerkeys`` is the screen of who can sign.

**Nothing is checked here.** A yes, a no and another way go to the page's own
desk (:class:`SignDesk`), which today's page asks as well, so whatever is taken
is taken in one place. A no and another way need no passkey, over plain HTTP too.

**A request nobody is looking at has a card,** the first of all. One that a page
of this Mac began itself is left out by the desk, since its user has it before
them.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from http import HTTPStatus
from typing import Any, Literal, Protocol

from ..core.errors import InvariantError
from ..core.signing import SigningRequest, b64url
from . import signoffwords as words
from . import slots
from .contract import signing as contract
from .contract.shared import Action, Card, Detail, Opens, SettingAsk, SigningOffer
from .reads import NO_TITLE, Project, Reads
from .routes import Answer, Call, Data, Endpoint, Refused, RouteGroup
from .signedruns import SignedRuns
from .signerkeys import MISFIT, NO_SECURE, Kept, KeyBook, KeyDesk, SignerKeys, assertion

#: The feature's id, in the app and here, and its two screens there.
FEATURE = "oracle-signing"
SIGNOFF, SIGNERS = "signoff", "signers"

NO_REQUEST = "This request is not here any more."
NOT_OFFERED = "This way cannot be asked for here."
TOO_LONG = "Say it in at most 280 letters."
#: What an answer is told that came after another.
OVER = {"signed": "This was signed already.", "declined": "This was declined already.",
        "ended": "This request has ended. Nothing was written."}
WRITTEN = "What you signed is written now, and the agent carries on. You need do nothing more."
#: The first line of one that is over.
_SAYS = {"signed": "You signed this.", "declined": "You declined this. Nothing was written.",
         "ended": "Nobody answered this in time. Nothing was written."}

State = Literal["open", "signed", "declined", "ended"]


class Requests(Kept, Protocol):
    """The requests as the signing home keeps them, each with its signature or its
    no: a Repository's port (``patterns.rst#enterprise.repository``)."""

    def request(self, request_id: str) -> SigningRequest | None: ...

    def signature(self, request_id: str) -> Any: ...

    def declined(self, request_id: str) -> Any: ...


class SignDesk(KeyDesk, Protocol):
    """What the feature needs of the page's signing: an Adapter's port
    (``patterns.rst#gof.adapter``) that the CLI fills with ``oracle/signing``'s
    page."""

    @property
    def desk(self) -> Requests: ...

    def way(self, request: SigningRequest) -> Mapping[str, Any] | None: ...

    def decline(self, sent: Mapping[str, Any], device: Any) -> tuple[int, Mapping[str, Any]]: ...


@dataclass
class Signoffs:
    """The feature: its routes, its screens and its cards."""

    desk: SignDesk
    keys: SignerKeys
    reads: Callable[[], Reads]
    #: The engine's ways and sentences as the app has them.
    wording: words.WayMaker
    #: How a command is told a project, by the identity a plan has of it.
    named: Callable[[str], str | None]
    #: What one of the host's effort levels is called.
    effort_words: Callable[[str], str]
    #: What a route is called.
    route_words: Callable[[str], str]

    def contribution(self) -> slots.Contribution:
        """The feature as the host is handed it."""
        return slots.Contribution(FEATURE, routes=self.routes(), cards=self.cards,
                                  screens=(SIGNOFF, SIGNERS))

    def routes(self) -> RouteGroup:
        return RouteGroup(contract.FEATURE.id, (
            Endpoint(contract.GET_REQUEST, self._one),
            Endpoint(contract.POST_SIGN, self._sign),
            Endpoint(contract.POST_DECLINE, self._decline),
            *self.keys.endpoints(),
        ))

    # -- a request ------------------------------------------------------------------------

    def _one(self, call: Call) -> Answer:
        request = self.desk.desk.request(call.query.get("id", ""))
        if request is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_REQUEST)
        return Data(self._whole(request, call))

    def _state(self, request: SigningRequest, now: float) -> State:
        if self.desk.desk.signature(request.id) is not None:
            return "signed"
        if self.desk.desk.declined(request.id) is not None:
            return "declined"
        return "ended" if request.expires < int(now) else "open"

    def _set(self, said: str) -> str:
        return self.wording.said(said)

    def _whole(self, request: SigningRequest, call: Call) -> contract.Signoff:
        plan, now = request.plan, call.clock()
        payload = plan.get("payload") or {}
        name = words.project_name(plan.get("project"))
        project = _known(self.reads(), name)
        state = self._state(request, now)
        way = self.desk.way(request)
        it = self._asking(request, way, project)
        what = words.asked(it)
        signing, ask = self._signing(request, call.rp_id, state, what)
        signs = words.signs(what, it, name)
        return contract.Signoff(
            id=request.id, project=project.key if project is not None else None, name=name,
            tint=project.tint if project is not None else None, state=state, title=what.title,
            says=_SAYS.get(state) or (
                "The agent waits for your yes or no. Nothing is written until you answer, and the "
                f"request ends in {words.left(request.expires - now)} if you do not."),
            since=float(request.when), ends=float(request.expires),
            does=self._set(what.does),
            follows=self.wording.follows(way["follows"]) if way is not None else None,
            recorded=self._set(way["recorded"]) if way is not None else None,
            more=words.more(way, self.wording),
            who=(f"An agent working in {name} asks you to sign this as {request.who}." if name
                 else f"An agent asks you to sign this as {request.who}."),
            reason=words.reason_of(payload),
            warning=self._set(payload["warning"]) if payload.get("warning") else None, signs=signs,
            lines=tuple(str(line) for line in plan.get("shown") or ()), signing=signing, ask=ask,
            others=words.others(request, it.session, self.wording) if state == "open" else None,
            said=self._said(request, state, what, signs),
            technical=tuple(Detail(called, str(value)) for called, value in (
                ("Request", request.id), ("Command", plan.get("command")),
                ("Project", plan.get("project")), ("House rule", it.about.get("rule")),
                ("Plug-in", it.about.get("plugin"))) if value))

    def _signing(self, request: SigningRequest, rp_id: str | None, state: State, what: words.Said
                 ) -> tuple[SigningOffer, SettingAsk | None]:
        """Whether this page can sign it, why not, and what the passkey is asked."""
        mine = {s.key_id for s in self.desk.signers() if s.rp_id == request.rp_id}
        keys = tuple(key for key in request.keys if key in mine)
        why = None
        if state != "open":
            why = OVER[state]
        elif rp_id is None:
            why = NO_SECURE
        elif rp_id != request.rp_id:
            why = "This page has another address than the one your passkey was made for."
        elif not keys:
            why = f"No passkey that signs as {request.who} is registered for this page."
        line = what.line or words.NO_LINE
        if why is not None:
            if state == "open" and what.line is None:
                why = f"{why} {what.no_line}"
            return SigningOffer(False, why, line), None
        return SigningOffer(True, None, line), SettingAsk(
            request.id, b64url(request.challenge()), keys, request.rp_id)

    def _said(self, request: SigningRequest, state: State, what: words.Said,
              signs: tuple[Detail, ...]) -> contract.Answered | None:
        """What became of it."""
        if state == "open":
            return None
        facts = tuple(one for one in signs if one.name not in (words.SIGNED_BY, words.PASS))
        if state == "signed":
            says = (WRITTEN,)
            if what.lands:
                says += ("Once the work has landed it is named under Inspections.",)
            return contract.Answered(f"Signed as {request.who}", what.signed, says, facts,
                                     None, None)
        if state == "ended":
            return contract.Answered("Nothing was written", "It has ended", (
                "Nobody answered within a day. If the agent still needs it, it asks again.",),
                facts, None, None)
        told = self.desk.desk.declined(request.id)
        way = told.route or {}
        if way:
            first = words.after_asking(request, str(way.get("id")))
        else:
            first = (("The agent reads your note" if told.note else "The agent learns of it")
                     + " and goes on from there. You need do nothing more.")
        return contract.Answered("Nothing was written", "Declined", (first,), facts, told.note,
                                 self._set(way["title"]) if way else None)

    def _asking(self, request: SigningRequest, way: Mapping[str, Any] | None,
                project: Project | None) -> words.Asking:
        """The signed plan as the tables read it, with the line's word on its tasks and
        the commands' on its projects."""
        def task(key: Any) -> str | None:
            if project is None or not key:
                return None
            found = project.task(str(key)) or project.session(str(key))
            return found.title if found is not None and found.title != NO_TITLE else None

        plan, parts = request.plan, [part.project for part in request.parts]
        return words.Asking(
            str(plan.get("command") or ""), plan.get("payload") or {}, request.who, way,
            tuple(one for part in parts if (one := words.project_name(part))), task,
            lambda: tuple(map(self.named, parts or [str(plan.get("project") or "")])),
            for_task=self.wording.for_task, effort_words=self.effort_words,
            route_words=self.route_words)

    # -- the answers ----------------------------------------------------------------------

    def _open(self, call: Call) -> SigningRequest | Refused:
        """The request an answer is for, or why it takes none."""
        request = self.desk.desk.request(call.request.request)
        if request is None:
            return Refused(HTTPStatus.NOT_FOUND, NO_REQUEST)
        state = self._state(request, call.clock())
        return request if state == "open" else Refused(HTTPStatus.CONFLICT, OVER[state])

    def _sign(self, call: Call) -> Answer:
        sent: contract.Signature = call.request
        request = self._open(call)
        if isinstance(request, Refused):
            return request
        if call.rp_id is None:
            return Refused(HTTPStatus.CONFLICT, NO_SECURE)
        status, _said = self.desk.sign(
            {"request": sent.request, "assertion": assertion(sent)}, call.rp_id)
        if status != HTTPStatus.OK:
            # Another device may have answered in the same moment.
            now = self._open(call)
            return now if isinstance(now, Refused) else Refused(HTTPStatus.CONFLICT, MISFIT)
        self.keys.note(call, sent.key_id)
        return Data(self._whole(request, call))

    def _decline(self, call: Call) -> Answer:
        sent: contract.Declining = call.request
        request = self._open(call)
        if isinstance(request, Refused):
            return request
        if sent.way is not None and not words.askable(request, sent.way):
            return Refused(HTTPStatus.BAD_REQUEST, NOT_OFFERED)
        status, _said = self.desk.decline(
            {"request": sent.request, "note": sent.note, "way": sent.way}, call.device)
        if status == HTTPStatus.OK:
            return Data(self._whole(request, call))
        now = self._open(call)
        return now if isinstance(now, Refused) else Refused(HTTPStatus.BAD_REQUEST, TOO_LONG)

    # -- what waits -----------------------------------------------------------------------

    def cards(self, reads: Reads) -> Iterable[Card]:
        try:
            asked = [one for one in self.desk.view(None)["requests"] if not one["signed"]]
            waiting = list(self.keys.can_wait())
        except InvariantError:
            return [Card(f"{slots.MACHINE}|signing:unread", "problem", None, None, None,
                         "The sign-offs asked of you cannot be read.", None, None, None,
                         slots.ELSEWHERE, None, ())]
        return [*(self._card(reads, one) for one in asked),
                *(Card(f"{slots.MACHINE}|signing:key:{pending}", "signature", None, None, None,
                       f"A new device wants to sign as {name}.",
                       "Until you answer it cannot sign anything.", since,
                       Action("signers", "Look at it", None, Opens("screen", SIGNERS, {}), None),
                       None, None, ())
                  for pending, name, since in waiting)]

    def _card(self, reads: Reads, asked: Mapping[str, Any]) -> Card:
        name = words.project_name(asked["project"])
        project = _known(reads, name)
        request = self.desk.desk.request(asked["id"])
        what = (words.ANY if request is None
                else words.asked(self._asking(request, asked["way"], project)))
        return Card(
            f"{project.key if project is not None else slots.MACHINE}|signing:{asked['id']}",
            "signature", project.key if project is not None else None, name,
            project.tint if project is not None else None,
            f"{name or 'An agent'} asks for your sign-off: {what.card}.",
            "What it allows waits until you have signed.", float(asked["when"]),
            Action("sign", "Look at it", None,
                   Opens("screen", SIGNOFF, {"id": asked["id"]}), None), None, None, ())


def _known(reads: Reads, name: str | None) -> Project | None:
    """The project of a plan, which names it as whoever clones it does: found by
    the last part of that name."""
    return next((one for one in reads.projects if one.name == name), None) if name else None


def feature(desk: SignDesk, book: KeyBook, runs: SignedRuns,
            refuse: Callable[[str, Any], bool], command: Sequence[str],
            reads: Callable[[], Reads], wording: words.WayMaker,
            named: Callable[[str], str | None],
            effort_words: Callable[[str], str],
            route_words: Callable[[str], str]) -> Signoffs:
    """The feature put together from what the composition root lends it."""
    return Signoffs(desk, SignerKeys(desk, book, runs, refuse, command), reads, wording, named,
                    effort_words, route_words)
