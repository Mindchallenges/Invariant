"""The queue: one project's ordered record of the work that runs next.

ADR-027 D2 and D10. A record type with a location (``records.queue``,
``paths.queue``), committed like the backlog, so it holds no clock time. This
module owns the format, reading it, writing it, and the pure edits on it; which
``ref`` may go on it and how a ``brief`` is vetted are ``domains/queue``'s. The
oracle reads it and never writes it (D9).

The file is one JSON document::

    {"version": 1, "next": 3,
     "entries": [{"id": "Q1", "ref": "IDEA_057", "added_by": "user",
                  "state": "queued", "brief": "..."}]}

An entry's position in ``entries`` is its place in the queue. ``next`` is the
number the next id is minted from, so a removed id is never issued again. A key
this build does not know, on the document or on an entry, is written back as
it was read (``core/store.PreservesUnknownKeys``, BUG_061).

Increment 5 (ADR-027 rulings 18 to 20) adds what the backlog mirror and the
reproduce-first start need: an entry ``added_by`` :data:`BACKLOG`, an entry's
``serves`` (the work item a free label serves) and ``blind`` (the reproduce
runs that recorded nothing), the document's ``mirrored`` list (the items the
mirror has put on the queue in their current open spell), the backlog's rank
(:func:`rank_key`, D12's, which the engine now needs too) and the words a
reproduction's verdict is routed by.

ADR-031 increment 3 (D10, ruling 9) adds what a session's follow-up placed by
rank needs: an entry's ``rank`` (the tier and priority it was placed by) and
``placed`` (:data:`RANK`), a free label's rank (:func:`label_key`), the rank
that comes after every other (:data:`LAST`) and :func:`ranks_after`, which
compares two ranks. Where an entry goes is ``domains/queue``'s.

ADR-032 increment 6 (D11) adds the plan page's text and where it lives: the
record's digest (:func:`queue_digest`), the page (:func:`render_page`) under
the managed marker the rules page carries, naming that digest, and how a page
on disk stands against the record (:func:`page_standing`), which
``docs.plan_current`` asks. Writing it is ``domains/queue``'s.

ADR-031 increment 7 (BUG_172, D17, D20) adds an entry's ``increment``, the
decision record's increment it carries (``<record id>#<increment>``,
:data:`INCREMENT_RE`), :func:`serving_session`, the started entry naming a
session, and :func:`carrier_problems`, the one judgement of what carries the
rest of a brief, which ``session brief`` and ``session.brief_accounted`` ask.

ADR-027 ruling 22 (IDEA_082, D63 to D70) adds an entry's ``waits_on``, the
entries and work items it waits on, and the pure judgement of each: a
:class:`Wait` per dependency (:func:`waits`), ``met``, ``pending`` or
``never``, following a failed entry to its retry and a done entry that left a
remainder to its carriers (whose form, :func:`carried_reason` and
:func:`carriers_of`, is owned here); every queued entry's unmet dependencies
(:func:`waiting`); the work items' standing (:func:`item_standings`), which
the judgement is handed; ranges (:func:`expand_waits`) and the entries waiting
on one (:func:`waiters`). Which wait may be written is ``domains/queue``'s;
what the chain does with one is ``oracle/chain``'s.

ADR-027 ruling 25 (BUG_194, D79 to D81) and ADR-038 ruling 14 (BUG_195, D11,
D12) add the dependency graph: a :class:`Link` is a wait, a done entry's
carrier or a failed entry's newest retry, everything a wait follows, and a
:class:`Loop` is one cycle of them, holding only with two waits or more
(:data:`LOOP_WAITS`). :func:`loop_through` is the loop a write would close
(the check ``cycle`` was, now over every link), :func:`loops` every loop
standing, :func:`held_by` the loop an entry is in or waits into,
:func:`drop_link` and :func:`drop_command` the wait to drop and how, and
:func:`needs_of` the queued entries a waiting entry's waits need that wait on
nothing. :func:`carrier_problems` refuses a carrier that closes a loop.

ADR-027 ruling 23 (BUG_162, D77) adds :func:`live_retry`, the queued or
started retry of a failed entry's work, found when it is needed rather than
baked into a triage brief.

ADR-035 increment 2 (D7, D8, D12) adds a queue kept in an in-repo project's
data store: :func:`in_data_store` says so, :func:`plan_page` answers the page
beside the queue file there, :func:`editing` resolves the path only once the
lock is held, and a queue that is not on this machine (:func:`unavailable`)
is refused by :func:`queue_path` as :class:`QueueUnavailable` rather than read
from the repository's ``paths.queue``. Committing a write is the injected
committer's (``domains/queue``); nothing here commits.

ADR-037 increment 7 (IDEA_087, D23 to D26) adds an entry's ``model``, the
host's own text for the model its window runs on, and ``signed``, the user's
signature on it (``{by, request, record}``, the record ADR-037 D5's);
:func:`session_entry`, the entry a session's model is taken from; and
:func:`signature_problem`, why an entry's record does not hold its model at
the launch. Whether a model needs a signature is ``core/modelline``'s; asking
for one is ``domains/queue``'s.

ADR-046 increment 3 (D2) adds what an entry's work changes: ``parts``, or
``looked``, why nobody can say it, set together by :meth:`Queue.declare`. What
a part is and whether two overlap is ``core/parts``'. Increment 8 (D23) adds ``joined``, the
entries whose work an entry's session does too, which ``core/joining`` writes.

ADR-045 increment 7 (I7) adds what the actions of a task on its line need:
:meth:`Queue.expect_unchanged`, the guard that names the whole queue an edit
was asked about by its digest; :meth:`Queue.unwait`, one wait of an entry
dropped, or all; and :func:`retry_place`, where a retry of failed work stands.

ADR-045 increment 18 (I18B) adds an entry's ``effort`` beside its ``model``, one
of the host's own levels. One signature is for both, so :func:`signature_problem`
holds an entry to the effort its record names, and to the entries joined into it
where it names those.

ADR-045 increment 24 (I24B, ruling 46) orders by the priority first, then the tier, a bug
after the ideas of its priority (:func:`rank_key`), and marks an entry the user moved up
(:data:`HAND`), which no new item is put before.

BUG_287 (DEC_ADR_045_B287) adds a suggestion's ``put_off`` and the document's ``dismissed``; what is done with a suggestion is
``core/suggestions``'.
"""

from __future__ import annotations

import json
import re
import string
from collections.abc import Callable, Container, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from . import git, needs
from . import guidelines as managed
from . import plan as plan_reader
from .errors import StateError, UsageError
from .signing import SignedRecord, SigningRefused
from .store import UNKNOWN_KEYS, JsonStore, PreservesUnknownKeys

VERSION = 1
#: Where the queue lives when ``paths.queue`` is not set (D10).
DEFAULT_PATH = "docs/queue.json"
#: The lock a read-modify-write holds, in the project's state root.
LOCK = "queue"

QUEUED = "queued"
STARTED = "started"
DONE = "done"
FAILED = "failed"
#: Every state an entry may be in (D2).
STATES = (QUEUED, STARTED, DONE, FAILED)
#: The states in which an entry still holds its piece of work.
OPEN_STATES = (QUEUED, STARTED)

#: An entry's own mode (ADR-027 ruling 9): ``propose`` is never started
#: automatically, whatever ``oracle.chain.queue`` says; ``oracle chain start``
#: starts it. Unset, the project's setting decides.
PROPOSE = "propose"
MODES = (PROPOSE,)
#: An entry's ``put_off`` where it names no day: until the user looks for it (BUG_287).
NO_DAY = "open"

#: Who added an entry the backlog mirror wrote (ADR-027 ruling 18).
BACKLOG = "backlog"
#: Who added an entry when no session did: the user, by hand (ADR-027 D2).
USER = "user"
#: An entry's ``placed`` when a session's ``queue add`` placed it by rank
#: (ADR-031 D10): the mirror ranks its own inserts around such an entry.
RANK = "rank"
#: An entry's ``placed`` once the user moved it up (ADR-045 I24B): no new item is put before it. A
#: continuation and a requeue, which the engine moves, have none.
HAND = "hand"
#: The ``ref`` of the one open entry that sorts a project's notes (ADR-045 I24B).
SORTING = "Sort your notes"

#: What a reproduce-first session's end says of its bug (ruling 20), read from
#: the item by the oracle and routed by :meth:`Queue.after_reproduce`:
#: proven red (the fix runs next), closed by the verdict, a live-environment
#: leg owed (offered to the user), or nothing recorded (run once more).
REPRO_RED = "red"
REPRO_CLOSED = "closed"
REPRO_OWED = "owed"
REPRO_BLIND = "blind"
REPRO_OUTCOMES = (REPRO_RED, REPRO_CLOSED, REPRO_OWED, REPRO_BLIND)
#: The reproduce runs that may record nothing before the entry is offered
#: instead of run again (ruling 20: a second HARNESS-BLIND is a proposal).
BLIND_RUNS = 2

#: Priorities in rank order; any other comes after them (D12).
PRIORITIES = ("high", "medium", "low")
#: Words that count as one of them: a bug may be more than high (ADR-045 I24B).
_COUNTS_AS = {"critical": "high"}
#: A tier as an item has it: a number, or the letter and a number ("T2").
_TIER = re.compile(r"[Tt]?(-?\d+(?:\.\d+)?)")

#: How one dependency of an entry stands (ADR-027 ruling 22, D63): finished,
#: not yet, or never, so the waiting entry is offered instead (D65).
MET = "met"
PENDING = "pending"
NEVER = "never"
#: The state role an item machine marks the states that deliver an item with
#: (D66), and how an item stands for a wait: delivered, still open, or closed
#: in a state that does not deliver it.
DELIVERED_ROLE = "delivered"
DELIVERED = "delivered"
ITEM_OPEN = "open"
ITEM_CLOSED = "closed"


@dataclass(frozen=True)
class Wait:
    """One dependency of an entry as judged now: a value (D63)."""

    on: str
    state: str
    why: str

    def to_dict(self) -> dict[str, str]:
        return {"on": self.on, "state": self.state, "why": self.why}

#: The optional keys an entry leaves out of its document while they are unset.
#: ``mode``, ``triage_of`` and ``retry_of`` came with increment 2; an older
#: build keeps them as unknown keys (BUG_061), so it writes them back intact.
_OPTIONAL = ("brief", "session", "reason", "mode", "triage_of", "retry_of", "serves",
             "blind", "rank", "placed", "increment", "waits_on", "resumes", "model", "effort",
             "signed", "parts", "looked", "joined", "methodology", "words", "confirmed",
             "put_off")
#: An increment reference (ADR-031 D20): a decision record's need id, ``#``,
#: then the increment's id as its row names it (``DEC_ADR_035#2``).
INCREMENT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*#[^#\s][^#]*$")
#: A run of one record's increments that one session builds: ``<record>#<a>-<b>``.
_INCREMENT_RUN = re.compile(r"^([^#]+)#(\d+)-(\d+)$")
_ID = re.compile(r"^Q(\d+)$")
#: A range of entry ids, ``Q<a>-Q<b>`` (ruling 22).
RANGE_RE = re.compile(r"^Q(\d+)\s*-\s*Q(\d+)$")
#: The words a done entry's reason opens with when its session left the rest
#: of its brief to other work (ADR-031 D18); what follows names the carriers.
CARRIED = "the rest is carried by "


@dataclass
class Entry(PreservesUnknownKeys):
    """One row of the queue."""

    id: str
    ref: str
    added_by: str = USER
    state: str = QUEUED
    #: The first prompt for the session that takes it up.
    brief: str | None = None
    #: The session a ``started`` entry started.
    session: str | None = None
    #: Why a ``failed`` entry failed; on a queued proposal, why it was made one
    #: (ADR-027 D65); on a done entry, the carriers of what its session left.
    reason: str | None = None
    #: ``propose``, or ``None`` for the project's setting.
    mode: str | None = None
    #: On a triage entry: the failed entry it triages.
    triage_of: str | None = None
    #: On a retry: the entry whose work it tries again.
    retry_of: str | None = None
    #: The work item this entry serves when its ref is not that item's id,
    #: e.g. a label ``ADR-029 inc 1`` serving ``IDEA_060`` (ruling 18).
    serves: str | None = None
    #: The reproduce-first runs of this entry that recorded nothing (ruling 20).
    blind: int | None = None
    #: ``{"tier", "priority"}`` a session's entry was ranked by (ADR-031 D10).
    rank: Any = None
    #: :data:`RANK` when a session's ``queue add`` placed it by rank, :data:`HAND`
    #: once the user moved it up.
    placed: str | None = None
    #: The decision record's increment this entry carries,
    #: ``<record id>#<increment>`` (ADR-031 D20).
    increment: str | None = None
    #: The entries (``Q<n>``) and work items this entry waits on (ADR-027
    #: ruling 22, D63): explicit ids, a range already expanded.
    waits_on: list[str] | None = None
    #: On a session's continuation (ADR-038 D5): the session it resumes in a
    #: new window. ``triage_of`` and ``retry_of`` are no longer written since
    #: ADR-038 ruling 5, and are read on the entries already there.
    resumes: str | None = None
    #: The model the entry's window runs on, the host's own text (ADR-037
    #: D23); ``None`` runs on ``host.window_model``.
    model: str | None = None
    #: How long the entry's agent thinks before it acts, one of the host's own
    #: levels as text (ADR-045 I18B); ``None`` runs at ``host.window_effort``.
    effort: str | None = None
    #: The user's signature on ``model`` and ``effort`` where one was asked
    #: (ADR-037 D23): ``{by, request, record}``, read as written and judged at
    #: the launch (:func:`signature_problem`).
    signed: Any = None
    #: What the entry's work changes, each a part (``core/parts``, ADR-046 D2);
    #: ``None`` while nobody has said it, which is not "nothing".
    parts: list[str] | None = None
    #: Why nobody can say its parts. An entry has one of the two, or neither.
    looked: str | None = None
    #: The entries whose work this one's session does too, each ``{"entry", "ref"[,
    #: "brief"]}`` (ADR-046 D23); ``core/joining`` writes it.
    joined: list[dict[str, Any]] | None = None
    #: The route the entry's pipeline runs on (ADR-045 I26C); ``None`` is the project's own.
    methodology: str | None = None
    #: Whether ``brief`` is the user's own words, line breaks and all: its first prompt is then
    #: the project's own with them after it.
    words: bool | None = None
    #: The user's yes to a route with fewer checkpoints that no signature is for: ``{by}``, typed
    #: at the Mac, or ``{by, of}``, the yes of entry ``of``, whose work this is again. Read as
    #: written and judged at the launch (:func:`route_problem`).
    confirmed: Any = None
    #: On a suggestion: the day it is counted again, ``2027-01-07``, or :data:`NO_DAY`. What
    #: that means today is ``core/suggestions``' (BUG_287).
    put_off: str | None = None
    _extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        body = super().to_dict()
        for key in _OPTIONAL:
            if body.get(key) is None:
                body.pop(key, None)
        return body


@dataclass
class Queue:
    """The whole record: its entries in order, and the next id's number."""

    entries: list[Entry] = field(default_factory=list)
    next: int = 1
    #: The items the backlog mirror has put on the queue in their current open
    #: spell, so an entry the user removed is not mirrored again (ruling 18).
    mirrored: list[str] = field(default_factory=list)
    #: The items whose suggestion the user dismissed, while they are open (BUG_287): neither the
    #: mirror nor the backlog's fallback takes one up. ``mirrored`` cannot say it, since a bug
    #: that went back to the backlog is there too and comes back by the fallback.
    dismissed: list[str] = field(default_factory=list)
    _extra: dict[str, Any] = field(default_factory=dict)

    # -- questions -------------------------------------------------------

    def head(self) -> Entry | None:
        """The first ``queued`` entry: what runs next."""
        return next((e for e in self.entries if e.state == QUEUED), None)

    def holding(self, ref: str) -> Entry | None:
        """The ``queued`` or ``started`` entry holding ``ref``, if any."""
        return next(
            (e for e in self.entries if e.ref == ref and e.state in OPEN_STATES), None
        )

    def serving(self, item: str) -> Entry | None:
        """The ``queued`` or ``started`` entry naming ``item`` or serving it, if any."""
        return next((e for e in self.entries if e.state in OPEN_STATES
                     and item in (e.ref, e.serves)), None)

    def find(self, entry_id: str) -> Entry:
        for entry in self.entries:
            if entry.id == entry_id:
                return entry
        known = ", ".join(e.id for e in self.entries) or "none"
        raise UsageError(f"the queue has no entry {entry_id!r}; its entries: {known}")

    def expect(self, entry_id: str, position: int) -> Entry:
        """Entry ``entry_id``, refused unless it is still ``queued`` at ``position``.

        The guard a confirmed edit from the phone carries (ADR-027 increment 3):
        the queue may have changed between the confirm and the edit, and an
        edit computed from a position no longer true would move or remove the
        wrong place. Positions count from 1 over the whole list.
        """
        entry = self.find(entry_id)
        where = self.entries.index(entry) + 1
        if entry.state != QUEUED or where != position:
            raise UsageError(
                f"{entry_id} is no longer queued at position {position}: it is {entry.state} "
                f"at position {where}. The queue changed since this was confirmed"
            )
        return entry

    def expect_unchanged(self, digest: str | None) -> None:
        """Refuse an edit that was asked about another state of the queue (ADR-045
        I7): ``digest`` is :func:`queue_digest`'s as the asker saw it, ``None``
        for an edit that names none.

        :meth:`expect` guards one entry's place. An edit of several entries, or
        one that depends on what others wait for, holds only for the whole.
        """
        if digest is not None and queue_digest(self) != digest:
            raise UsageError("the queue changed since this was confirmed; nothing was changed")

    # -- edits -----------------------------------------------------------

    def add(
        self,
        ref: str,
        *,
        added_by: str,
        brief: str | None = None,
        at: int | None = None,
        mode: str | None = None,
        state: str = QUEUED,
        triage_of: str | None = None,
        retry_of: str | None = None,
        serves: str | None = None,
        increment: str | None = None,
        waits_on: list[str] | None = None,
        resumes: str | None = None,
        model: str | None = None,
        effort: str | None = None,
        signed: Any = None,
        parts: list[str] | None = None,
        looked: str | None = None,
        methodology: str | None = None,
        words: bool | None = None,
        confirmed: Any = None,
    ) -> Entry:
        """Mint an entry for ``ref`` and place it, at the end or at ``at``. An item that was
        dismissed is so no more: whoever names it wants it done."""
        if mode is not None and mode not in MODES:
            raise UsageError(f"an entry's mode is {', '.join(MODES)} or unset, not {mode!r}")
        if state not in STATES:
            raise UsageError(f"an entry's state is one of {', '.join(STATES)}, not {state!r}")
        index = len(self.entries) if at is None else self._index(at, len(self.entries) + 1)
        entry = Entry(id=f"Q{self.next}", ref=ref, added_by=added_by, brief=brief, mode=mode,
                      state=state, triage_of=triage_of, retry_of=retry_of, serves=serves,
                      increment=increment, waits_on=list(waits_on) if waits_on else None,
                      resumes=resumes, model=model, effort=effort, signed=signed,
                      parts=list(parts) if parts else None, looked=looked,
                      methodology=methodology, words=words, confirmed=confirmed)
        self.next += 1
        self.entries.insert(index, entry)
        self.dismissed = [item for item in self.dismissed if item != ref]
        return entry

    def declare(self, entry_id: str, parts: list[str] | None = None,
                looked: str | None = None) -> Entry:
        """Replace what an entry says it changes (ADR-046 D2): its ``parts``, or in
        ``looked`` why nobody can say them, or neither. The other is dropped."""
        entry = self.find(entry_id)
        entry.parts, entry.looked = (list(parts) if parts else None), looked
        return entry

    def remove(self, entry_id: str) -> Entry:
        entry = self.find(entry_id)
        self.entries.remove(entry)
        return entry

    def mark(
        self,
        entry_id: str,
        state: str,
        *,
        session: str | None = None,
        reason: str | None = None,
    ) -> Entry:
        """Move entry ``entry_id`` to ``state``; ``session`` and ``reason`` set when given.

        The chain's writes (ADR-027 D4, increment 2): ``started`` with the
        session once one is bound, ``done``, or ``failed`` with the reason.
        A reason is dropped when the entry leaves ``failed``, and what it was put
        off until when it leaves ``queued``.
        """
        if state not in STATES:
            raise UsageError(f"an entry's state is one of {', '.join(STATES)}, not {state!r}")
        entry = self.find(entry_id)
        entry.state = state
        if state != QUEUED:
            entry.put_off = None
        if session is not None:
            entry.session = session
        if reason is not None:
            entry.reason = reason
        elif state != FAILED:
            entry.reason = None
        return entry

    def requeue(self, entry_id: str, to: int | None = None) -> Entry:
        """Put an entry back ``queued`` with no session, at ``to``, or where it
        stands when ``to`` is ``None`` (ADR-027 D75); its waits stay as they were."""
        entry = self.mark(entry_id, QUEUED)
        entry.session = None
        if to is not None:
            self.move(entry_id, to)
        return entry

    def after_reproduce(self, entry_id: str, outcome: str) -> Entry:
        """Route a reproduce-first session's verdict (ADR-027 ruling 20).

        ``red``: the same entry back at the head, ``queued`` with no session,
        so the fix starts next. ``closed``: the verdict closed the item, so the
        entry is ``done``. ``owed``: a live-environment leg is owed, so the
        entry leaves the queue and the bug stays on the backlog with its
        residue (ADR-027 ruling 24, D78). ``blind``: nothing was recorded, so
        it runs once more at the head; a second such run takes it off the
        queue the same way.
        """
        if outcome not in REPRO_OUTCOMES:
            raise UsageError(
                f"a reproduction's outcome is one of {', '.join(REPRO_OUTCOMES)}, "
                f"not {outcome!r}"
            )
        if outcome == REPRO_CLOSED:
            return self.mark(entry_id, DONE)
        if outcome == REPRO_OWED or (
                outcome == REPRO_BLIND
                and (self.find(entry_id).blind or 0) + 1 >= BLIND_RUNS):
            return self._to_backlog(entry_id)
        entry = self.requeue(entry_id, 1)
        if outcome == REPRO_RED:
            entry.mode = None
        else:
            entry.blind = (entry.blind or 0) + 1
        return entry

    def unwait(self, entry_id: str, on: str | None = None) -> Entry:
        """Drop queued entry ``entry_id``'s wait on ``on``, or every wait of it
        (ADR-045 I7). Refused where there is no such wait to drop."""
        entry = self.find(entry_id)
        if entry.state != QUEUED:
            raise UsageError(f"{entry_id} is {entry.state}; only a queued entry waits, so "
                             f"nothing was changed")
        if not entry.waits_on:
            raise UsageError(f"{entry_id} waits on nothing; nothing was changed")
        if on is not None and on not in entry.waits_on:
            raise UsageError(f"{entry_id} does not wait on {on}; nothing was changed")
        entry.waits_on = [w for w in entry.waits_on if on is not None and w != on] or None
        return entry

    def _to_backlog(self, entry_id: str) -> Entry:
        """Take ``entry_id`` off the queue, its bug left on the backlog (D78).

        The bug is remembered as mirrored in its open spell, so the backlog
        mirror does not put it straight back, as with an entry the user
        removed.
        """
        entry = self.remove(entry_id)
        if entry.ref not in self.mirrored:
            self.mirrored.append(entry.ref)
        return entry

    def move(self, entry_id: str, to: int) -> Entry:
        entry = self.find(entry_id)
        index = self._index(to, len(self.entries))
        self.entries.remove(entry)
        self.entries.insert(index, entry)
        return entry

    @staticmethod
    def _index(position: int, last: int) -> int:
        """A position counted from 1, as a list index; refused outside 1..last."""
        if not 1 <= position <= last:
            raise UsageError(
                f"position {position} is outside the queue: use 1 to {last}"
            )
        return position - 1

    # -- the document ----------------------------------------------------

    def to_dict(self) -> dict:
        body = {
            **self._extra,
            "version": VERSION,
            "next": self.next,
            "entries": [entry.to_dict() for entry in self.entries],
        }
        if self.mirrored:
            body["mirrored"] = sorted(set(self.mirrored), key=natural)
        if self.dismissed:
            body["dismissed"] = sorted(set(self.dismissed), key=natural)
        return body


def check_increment(ref: str) -> str:
    """``ref`` when it is an increment reference, else refused (ADR-031 D20)."""
    ref = (ref or "").strip()
    if not INCREMENT_RE.match(ref):
        raise UsageError(
            f"an increment is named <record need id>#<increment>, e.g. DEC_ADR_035#2; "
            f"got {ref!r}"
        )
    return ref


def increments_of(ref: str | None) -> tuple[str, ...]:
    """The increments ``ref`` names: itself, or each of a run of whole numbers
    (``DEC_ADR_045#2-3``, one session for both), so that an entry for several
    increments carries every one of them (ADR-031 D20)."""
    run = _INCREMENT_RUN.match(ref or "")
    if run is None:
        return (ref,) if ref else ()
    record, first, last = run.group(1), int(run.group(2)), int(run.group(3))
    return tuple(f"{record}#{n}" for n in range(first, last + 1)) or (str(ref),)


def serving_session(queue: Queue, session_id: str | None) -> Entry | None:
    """The ``started`` entry whose session is ``session_id`` (ADR-031 D17), if any."""
    if not session_id:
        return None
    return next((e for e in queue.entries
                 if e.state == STARTED and e.session == session_id), None)


def session_entry(queue: Queue, session_id: str | None) -> Entry | None:
    """The newest entry that started session ``session_id`` or continued it
    (``session`` or ``resumes`` naming it): the one a continuation takes its
    model and its effort from (ADR-037 D25, ADR-045 I18B)."""
    if not session_id:
        return None
    named = [e for e in queue.entries if session_id in (e.session, e.resumes)]
    return max(named, key=lambda e: _number(e.id)) if named else None


def entry_named(queue: Queue, name: str | None, state: str) -> Entry | None:
    """The entry in ``state`` a session's ``name`` names: by a last ``-Q<n>`` (the chain
    prompt's ``{ref}-{entry}``), else by a part equal to its ref."""
    parts = [p for p in re.split(r"[-\s]+", name or "") if p]
    if not parts:
        return None
    standing = [e for e in queue.entries if e.state == state]
    by_id = next((e for e in standing if e.id == parts[-1]), None)
    return by_id or next((e for e in standing if e.ref in parts), None)


def taken_up(queue: Queue, session_id: str, name: str,
             states: Container[str] = (STARTED,)) -> Entry | None:
    """The started entry a session runs: the one that names it, else, while the chain has
    not seen its window yet, the one its own name ends with. A session's name has small
    letters and its id at the end. With :data:`OPEN_STATES` a queued entry counts too,
    which a session somebody started by hand has taken up (ADR-046 I8)."""
    named = name.removesuffix(f"-{session_id}")
    return serving_session(queue, session_id) or next(
        (e for e in queue.entries if e.state in states
         and (named == e.id.casefold() or named.endswith(f"-{e.id.casefold()}"))), None)


#: The commands whose signed plan names one entry's model (ADR-037 D23 to D25).
ENTRY_COMMANDS = ("queue add", "queue model", "session next")


def signature_problem(entry: Entry, queue: Queue, project: str,
                      verify: Callable[[SignedRecord], Any]) -> str | None:
    """Why ``entry``'s signed record does not hold its model, effort and route, or ``None``
    (ADR-037 D26, ADR-045 I18B, I26C).

    The record must read; no other entry of ``queue`` may carry it, since one
    signature covers one entry; its plan must name ``project``, a command of
    :data:`ENTRY_COMMANDS`, and the entry's own ref, brief, model, effort and route (its
    id for a switch, the session it resumes for a continuation, the entries
    joined into it where it names those); and ``verify`` (the machine's signers'
    check, handed in) must not refuse it. A plan that names no effort or no route
    holds an entry that has none.
    """
    record, problem = _signed_record(entry)
    if record is None:
        return problem
    carried = [e.id for e in queue.entries if e is not entry and _record_id(e) == record.id]
    if carried:
        return (f"its signature {record.id} is carried by {', '.join(carried)} too, and one "
                f"signature covers one entry")
    plan = record.plan
    payload = plan.get("payload") if isinstance(plan.get("payload"), Mapping) else {}
    if plan.get("project") != project:
        return f"its signature {record.id} is for another project"
    if plan.get("command") not in ENTRY_COMMANDS:
        return f"its signature {record.id} signs {plan.get('command')!r}, not an entry"
    for key, value in (("ref", entry.ref), ("brief", entry.brief), ("model", entry.model),
                       ("effort", entry.effort), ("methodology", entry.methodology)):
        if payload.get(key) != value:
            return f"its signature {record.id} is for another {key}"
    if "entry" in payload and payload["entry"] != entry.id:
        return f"its signature {record.id} is for another entry"
    if "resumes" in payload and payload["resumes"] != entry.resumes:
        return f"its signature {record.id} is for another session"
    if "joined" in payload and payload["joined"] != entry.joined:
        return f"its signature {record.id} is for other joined entries"
    try:
        verify(record)
    except SigningRefused as exc:
        return f"its signature {record.id} does not verify ({exc})"
    return None


def route_problem(entry: Entry, queue: Queue, project: str,
                  verify: Callable[[SignedRecord], Any]) -> str | None:
    """Why the user's yes to ``entry``'s route does not hold, or ``None`` (ADR-045 I26C).

    A signed entry is held to its record (:func:`signature_problem`). Another names in
    ``confirmed`` who said yes; with ``of``, that is the yes of the entry whose work this is
    again, which must be on ``queue`` with the same route and hold by itself. One that leads
    back to itself holds nothing.
    """
    asked, seen = entry, {entry.id}
    while True:
        if asked.signed is not None:
            return signature_problem(asked, queue, project, verify)
        yes = asked.confirmed
        who = yes.get("by") if isinstance(yes, Mapping) else None
        if not isinstance(who, str) or not who.strip():
            return f"nobody's yes to that route is on {asked.id}"
        if "of" not in yes:
            return None
        found = next((e for e in queue.entries if e.id == yes["of"]), None)
        if found is None:
            return f"the yes it goes by is {yes['of']}'s, which is not on the queue"
        if found.id in seen:
            return f"the yes it goes by is {found.id}'s, which leads back to itself"
        if found.methodology != entry.methodology:
            return f"the yes it goes by is {found.id}'s, which is for another route"
        seen.add(found.id)
        asked = found


def _signed_record(entry: Entry) -> tuple[SignedRecord | None, str]:
    raw = entry.signed.get("record") if isinstance(entry.signed, Mapping) else None
    if not isinstance(raw, Mapping):
        return None, "it carries no signature"
    try:
        return SignedRecord.from_dict(raw), ""
    except SigningRefused as exc:
        return None, f"its signature does not read ({exc})"


def _record_id(entry: Entry) -> Any:
    raw = entry.signed.get("record") if isinstance(entry.signed, Mapping) else None
    return raw.get("id") if isinstance(raw, Mapping) else None


def carrier_problems(queue: Queue, open_items: Container[str], carriers: Sequence[str],
                     own: str | None = None) -> list[str]:
    """Why each of ``carriers`` does not carry the rest of a brief (ADR-031 D17).

    A carrier is a queue entry in ``queued`` or ``started`` other than
    ``own``, or a backlog item ``open_items`` holds. One line per carrier that
    is neither; none at all is one line too. Carriers that hold, but would
    close a loop of waits once ``own`` is done carried by them, are one line
    naming it and the wait to drop (ADR-027 ruling 25, D80).
    """
    if not carriers:
        return ["no carrier is named"]
    by_id = {e.id: e for e in queue.entries}
    problems: list[str] = []
    for carrier in carriers:
        entry = by_id.get(carrier)
        if entry is not None:
            if entry.id == own:
                problems.append(f"{carrier} is the entry whose brief this is")
            elif entry.state not in OPEN_STATES:
                problems.append(f"{carrier} is {entry.state}, not queued or started")
            continue
        if carrier in open_items:
            continue
        problems.append(f"{carrier} is neither an entry on the queue nor an open work item")
    if own is not None and not problems:
        loop = loop_through(queue, own, [Link(own, CARRIED_BY, c)
                                         for c in carriers if is_entry_id(c)])
        if loop is not None:
            problems.append(f"{own} done with the rest carried by {', '.join(carriers)} "
                            + loop_words(queue, loop, own))
    return problems


# -- waits (ADR-027 ruling 22) --------------------------------------------------


def is_entry_id(text: str) -> bool:
    """Whether ``text`` is shaped like a queue entry's id, ``Q<n>``."""
    return _ID.match(text) is not None


def carried_reason(carriers: Sequence[str]) -> str:
    """The reason a done entry carries when its session left the rest of its
    brief to ``carriers`` (ADR-031 D18): the one form :func:`carriers_of` reads."""
    return CARRIED + ", ".join(str(c) for c in carriers)


def carriers_of(entry: Entry) -> list[str]:
    """The carriers a ``done`` entry's reason names; none for any other entry."""
    if entry.state != DONE or not (entry.reason or "").startswith(CARRIED):
        return []
    named = entry.reason[len(CARRIED):]
    return [c.strip() for c in named.split(",") if c.strip()]


def expand_waits(queue: Queue, specs: Sequence[str]) -> list[str]:
    """Each of ``specs`` split at commas, a range ``Q<a>-Q<b>`` expanded to the
    entries the queue holds between the two, in id order; repeats dropped.

    A range endpoint the queue does not hold is refused. Every other token is
    kept as it is: whether it may be waited on is the domain's to judge.
    """
    held = {e.id for e in queue.entries}
    out: list[str] = []
    for spec in specs:
        for token in (t.strip() for t in str(spec).split(",")):
            if not token:
                continue
            found = RANGE_RE.match(token)
            if found is None:
                ids = [token]
            else:
                missing = [f"Q{n}" for n in found.groups() if f"Q{n}" not in held]
                if missing:
                    raise UsageError(
                        f"the range {token} names {', '.join(missing)}, which the queue does "
                        f"not hold; nothing was written"
                    )
                low, high = sorted(int(n) for n in found.groups())
                ids = sorted((e.id for e in queue.entries if low <= _number(e.id) <= high),
                             key=_number)
            out.extend(i for i in ids if i not in out)
    return out


def waiters(queue: Queue, entry_id: str) -> list[Entry]:
    """The ``queued`` entries whose ``waits_on`` names entry ``entry_id``."""
    return [e for e in queue.entries
            if e.state == QUEUED and entry_id in (e.waits_on or ())]


# -- links and loops (ADR-027 ruling 25, BUG_194; ADR-038 ruling 14) ----------------

#: The kinds of link of the dependency graph (D79): an entry's wait, a done
#: entry's carrier, a failed entry's newest retry. Each is what a wait follows
#: (D64), so each is a link of a cycle.
WAITS_ON = "waits on"
CARRIED_BY = "carried by"
RETRIED_AS = "retried as"
#: The waits a cycle needs to hold: one that comes back to its own entry
#: through carriers or retries alone is met (D64: it carries the rest itself).
LOOP_WAITS = 2


@dataclass(frozen=True)
class Link:
    """One link of the dependency graph, ``source`` ``kind`` ``target``: a value."""

    source: str
    kind: str
    target: str


@dataclass(frozen=True)
class Loop:
    """The links of one cycle, in order, told from its first link's source."""

    links: tuple[Link, ...]

    @property
    def entries(self) -> list[str]:
        """The entries of the loop, in its order."""
        return [link.source for link in self.links]

    def waits(self) -> list[Link]:
        """The loop's waits: the links a ``queue wait-on`` can drop."""
        return [link for link in self.links if link.kind == WAITS_ON]

    def said(self) -> str:
        """The loop in words: ``Q1 → Q2 carried by Q3 → Q1``."""
        words = self.links[0].source
        for link in self.links:
            words += (f" → {link.target}" if link.kind == WAITS_ON
                      else f" {link.kind} {link.target}")
        return words


@dataclass(frozen=True)
class Needs:
    """What a waiting entry's unmet waits need (ADR-038 D12): the queued entries
    that wait on nothing unmet, in queue order, and the outside work met on the
    way (a started entry, a work item still open or not read)."""

    entries: tuple[str, ...] = ()
    outside: tuple[str, ...] = ()


def _links(entry: Entry, entries: Sequence[Entry], running: bool) -> list[Link]:
    """The links out of ``entry``: what a wait on it follows (D64), or what it
    waits on itself. ``running`` keeps a started entry's waits, which a requeue
    makes live again; without it a started entry is running work, linking
    nowhere."""
    if entry.state == DONE:
        return [Link(entry.id, CARRIED_BY, c) for c in carriers_of(entry) if is_entry_id(c)]
    if entry.state == FAILED:
        retry = newest_retry(entry, entries)
        return [Link(entry.id, RETRIED_AS, retry.id)] if retry is not None else []
    if entry.state == STARTED and not running:
        return []
    return [Link(entry.id, WAITS_ON, d) for d in entry.waits_on or () if is_entry_id(d)]


def _graph(queue: Queue, running: bool) -> dict[str, list[Link]]:
    return {e.id: _links(e, queue.entries, running) for e in queue.entries}


def _loop_from(graph: Mapping[str, Sequence[Link]], start: str) -> Loop | None:
    """A cycle through ``start`` with :data:`LOOP_WAITS` waits or more, as the
    links from it back to it; ``None`` when there is none."""
    back: dict[str, set[str]] = {}
    for links in graph.values():
        for link in links:
            back.setdefault(link.target, set()).add(link.source)
    reaches, todo = {start}, [start]
    while todo:
        for source in back.get(todo.pop(), ()):
            if source not in reaches:
                reaches.add(source)
                todo.append(source)

    def walk(node: str, path: tuple[Link, ...], on_path: frozenset) -> Loop | None:
        for link in graph.get(node, ()):
            if link.target == start:
                closed = (*path, link)
                if sum(x.kind == WAITS_ON for x in closed) >= LOOP_WAITS:
                    return Loop(closed)
                continue
            if link.target in on_path or link.target not in reaches:
                continue
            found = walk(link.target, (*path, link), on_path | {link.target})
            if found is not None:
                return found
        return None

    return walk(start, (), frozenset({start}))


def loop_through(queue: Queue, entry_id: str,
                 links: Sequence[Link] | None = None) -> Loop | None:
    """The loop a write would close through entry ``entry_id`` (D79, D80).

    ``links`` replaces the entry's own links: the waits ``queue wait-on``
    would write, or the carriers a done entry would name. A started entry's
    waits count, since a requeue makes them live again. ``None`` when no loop
    of :data:`LOOP_WAITS` waits or more runs through it.
    """
    graph = _graph(queue, running=True)
    if links is not None:
        graph[entry_id] = list(links)
    return _loop_from(graph, entry_id)


def loops(queue: Queue) -> list[Loop]:
    """Every loop standing on the queue now, each once, in the order of its
    first entry (D81). A started entry is running work and links nowhere."""
    graph = _graph(queue, running=False)
    found: list[Loop] = []
    seen: set[frozenset] = set()
    for entry in queue.entries:
        if entry.state != QUEUED or not graph.get(entry.id):
            continue
        loop = _loop_from(graph, entry.id)
        if loop is not None and frozenset(loop.links) not in seen:
            seen.add(frozenset(loop.links))
            found.append(loop)
    return found


def held_by(queue: Queue, entry_id: str, found: Sequence[Loop] | None = None) -> Loop | None:
    """The loop entry ``entry_id`` is in, or waits into, else ``None`` (ADR-038
    D11). ``found`` is :func:`loops` when the caller has it already."""
    member = {e: loop for loop in (loops(queue) if found is None else found)
              for e in loop.entries}
    if entry_id in member:
        return member[entry_id]
    graph = _graph(queue, running=False)
    seen, todo = {entry_id}, [entry_id]
    while todo:
        for link in graph.get(todo.pop(), ()):
            if link.target in member:
                return member[link.target]
            if link.target not in seen:
                seen.add(link.target)
                todo.append(link.target)
    return None


def drop_link(queue: Queue, loop: Loop, written: str | None = None) -> Link:
    """The wait to drop to undo ``loop`` (D79): of its waits not ``written``
    by the refused write, the one whose entry ranks highest, so the queue runs
    in its own order once it is gone."""
    place = {e.id: n for n, e in enumerate(queue.entries)}
    waits = [w for w in loop.waits() if w.source != written] or loop.waits()
    return min(waits, key=lambda w: place.get(w.source, len(place)))


def drop_command(queue: Queue, link: Link) -> str:
    """The ``queue wait-on`` that drops ``link``, keeping the entry's other waits."""
    entry = next((e for e in queue.entries if e.id == link.source), None)
    rest = [d for d in (entry.waits_on if entry is not None else None) or ()
            if d != link.target]
    return (f"invariant queue wait-on {link.source} {' '.join(rest)}" if rest
            else f"invariant queue wait-on {link.source} --clear")


def loop_words(queue: Queue, loop: Loop, written: str | None = None) -> str:
    """``closes a cycle: <loop>``, then the wait to drop and the command that
    drops it: what a refusal names (D80)."""
    link = drop_link(queue, loop, written)
    other = "first drop" if written is not None else "drop"
    lead = "Leave it out, or " if written is not None else ""
    return (f"closes a cycle: {loop.said()}. {lead}{other} {link.source}'s wait on "
            f"{link.target} ({drop_command(queue, link)})")


def loop_document(queue: Queue, loop: Loop) -> dict[str, Any]:
    """A standing loop as ``queue list`` and the phone read it (D81)."""
    link = drop_link(queue, loop)
    return {"entries": loop.entries, "loop": loop.said(),
            "drop": f"{link.source}'s wait on {link.target}",
            "command": drop_command(queue, link)}


def needs_of(queue: Queue, entry_id: str,
          items: Mapping[str, tuple[str, str]] | None) -> Needs:
    """What queued entry ``entry_id``'s unmet waits need, followed through
    queued entries' own waits, done entries' carriers and failed entries'
    retries (ADR-038 D12). A dependency that can never finish needs nothing."""
    by_id = {e.id: e for e in queue.entries}
    place = {e.id: n for n, e in enumerate(queue.entries)}
    unmet = waiting(queue, items)
    leaves: set[str] = set()
    outside: list[str] = []
    seen = {entry_id}
    todo = [w.on for w in unmet.get(entry_id, ())]
    while todo:
        dep = todo.pop()
        if not is_entry_id(dep):
            if _judge(dep, by_id, items, entry_id, frozenset()).state == PENDING:
                outside.append(dep)
            continue
        found = by_id.get(dep)
        if found is None or dep in seen:
            continue
        seen.add(dep)
        if found.state == STARTED:
            outside.append(dep)
        elif found.state == QUEUED:
            if dep in unmet:
                todo.extend(w.on for w in unmet[dep])
            else:
                leaves.add(dep)
        elif found.state == DONE:
            todo.extend(carriers_of(found))
        else:
            retry = newest_retry(found, queue.entries)
            if retry is not None:
                todo.append(retry.id)
    return Needs(tuple(sorted(leaves, key=place.__getitem__)),
                 tuple(dict.fromkeys(outside)))


def item_standings(items: Iterable, machine_of: Callable[[str], Any],
                   configured: Mapping[str, Sequence[str]] | None = None
                   ) -> dict[str, tuple[str, str]]:
    """Each item's ``(standing, status)`` for a wait (ADR-027 D66).

    :data:`DELIVERED` in a state its machine marks with the ``delivered`` role,
    or, for a type ``configured`` names (``oracle.chain.delivered_states``),
    one of those states; :data:`ITEM_CLOSED` in any other terminal state;
    else :data:`ITEM_OPEN`. A configured state the machine does not have is
    refused; a terminal one is allowed, since finishing is what it names.
    """
    kinds: dict[str, tuple[tuple[str, ...], frozenset]] = {}
    out: dict[str, tuple[str, str]] = {}
    for item in items:
        if item.type not in kinds:
            machine = machine_of(item.type)
            names = (configured or {}).get(item.type)
            if names is None:
                delivered = tuple(machine.states_with_role(DELIVERED_ROLE))
            else:
                unknown = [n for n in names if n not in machine.states]
                if unknown:
                    raise UsageError(
                        f"oracle.chain.delivered_states.{item.type} names "
                        f"{', '.join(unknown)}, which the {item.type} machine does not "
                        f"have; its states are {', '.join(machine.states)}"
                    )
                delivered = tuple(names)
            kinds[item.type] = (delivered, frozenset(machine.terminal))
        delivered, terminal = kinds[item.type]
        standing = (DELIVERED if item.status in delivered
                    else ITEM_CLOSED if item.status in terminal else ITEM_OPEN)
        out[item.id] = (standing, item.status)
    return out


def waits(queue: Queue, entry: Entry,
          items: Mapping[str, tuple[str, str]] | None) -> list[Wait]:
    """Each dependency ``entry`` declares, judged now (ADR-027 D63, D64, D66).

    ``items`` is each work item's ``(standing, status)``
    (:func:`item_standings`); ``None`` when it was not read, and then a work
    item dependency is ``pending``.
    """
    by_id = {e.id: e for e in queue.entries}
    return [_judge(dep, by_id, items, entry.id, frozenset({entry.id}))
            for dep in entry.waits_on or ()]


def waiting(queue: Queue,
            items: Mapping[str, tuple[str, str]] | None) -> dict[str, list[Wait]]:
    """Every ``queued`` entry with a dependency not yet met, and those dependencies,
    in queue order."""
    out: dict[str, list[Wait]] = {}
    for entry in queue.entries:
        if entry.state != QUEUED or not entry.waits_on:
            continue
        unmet = [w for w in waits(queue, entry, items) if w.state != MET]
        if unmet:
            out[entry.id] = unmet
    return out


def _judge(dep: str, by_id: Mapping[str, Entry], items, own: str,
           path: frozenset) -> Wait:
    if is_entry_id(dep):
        return _judge_entry(dep, by_id, items, own, path)
    if items is None:
        return Wait(dep, PENDING, f"{dep} (not read)")
    held = items.get(dep)
    if held is None:
        return Wait(dep, NEVER, f"{dep}: no such work item")
    standing, status = held
    if standing == DELIVERED:
        return Wait(dep, MET, f"{dep} ({status})")
    if standing == ITEM_OPEN:
        return Wait(dep, PENDING, f"{dep} ({status})")
    return Wait(dep, NEVER, f"{dep}, which is {status} and can never be delivered")


def _judge_entry(dep: str, by_id: Mapping[str, Entry], items, own: str,
                 path: frozenset) -> Wait:
    if dep == own:
        return Wait(dep, MET, f"{dep} carries the rest itself")
    if dep in path:
        return Wait(dep, MET, f"{dep} (followed already)")
    entry = by_id.get(dep)
    if entry is None:
        return Wait(dep, NEVER, f"{dep}, which was removed from the queue")
    if entry.state in OPEN_STATES:
        return Wait(dep, PENDING, f"{dep} ({entry.state})")
    inner = path | {dep}
    if entry.state == FAILED:
        retry = newest_retry(entry, by_id.values())
        if retry is None:
            return Wait(dep, NEVER, f"{dep}, which failed with no retry left")
        followed = _judge_entry(retry.id, by_id, items, own, inner)
        return Wait(dep, followed.state, f"{dep} failed, retried as {followed.why}")
    carriers = carriers_of(entry)
    if not carriers:
        return Wait(dep, MET, f"{dep} ({entry.state})")
    judged = [_judge(c, by_id, items, own, inner) for c in carriers]
    worst = next((s for s in (NEVER, PENDING) if any(w.state == s for w in judged)), MET)
    return Wait(dep, worst, f"{dep} done, the rest carried by "
                            + ", ".join(w.why for w in judged))


def newest_retry(failed: Entry, entries: Iterable[Entry], live: bool = False) -> Entry | None:
    """The newest entry minted after ``failed`` that retries the same work;
    with ``live``, the newest of them still ``queued`` or ``started``."""
    work = failed.retry_of or failed.id
    after = [e for e in entries
             if e.retry_of == work and _number(e.id) > _number(failed.id)
             and (not live or e.state in OPEN_STATES)]
    return max(after, key=lambda e: _number(e.id)) if after else None


def live_retry(queue: Queue, entry_id: str) -> Entry | None:
    """The queued or started retry of entry ``entry_id``'s work, if any (ADR-027 D77).

    The one answer a triage's ``queue remove --retry-of`` and ``queue add
    --retry-of`` ask: the newest open entry minted after ``entry_id`` whose
    ``retry_of`` is that work's first entry, as a wait follows a failed entry
    (D64). Read when it is needed, so it survives any edit of the queue.
    """
    return newest_retry(queue.find(entry_id), queue.entries, live=True)


def retry_place(queue: Queue, failed: Entry) -> int | None:
    """The position a retry of ``failed``'s work goes in (ADR-045 I7): before the
    first queued entry that waits on that work, on whichever try of it, else
    before the first queued one; ``None`` for the end, where none is queued."""
    work = failed.retry_of or failed.id
    tries = {e.id for e in queue.entries if work in (e.id, e.retry_of)}
    queued = [(n, e) for n, e in enumerate(queue.entries, start=1) if e.state == QUEUED]
    behind = [n for n, e in queued if tries & set(e.waits_on or ())]
    return next(iter(behind or [n for n, _ in queued]), None)


def _number(entry_id: str) -> int:
    found = _ID.match(entry_id)
    return int(found.group(1)) if found else -1


def natural(text: str) -> list[tuple[int, Any]]:
    """``text`` split into numbers and the rest, so ``IDEA_9`` sorts before ``IDEA_10``."""
    return [(0, int(part)) if part.isdigit() else (1, part)
            for part in re.split(r"(\d+)", text)]


def rank_key(item_id: str, tier: Any, priority: Any, bug: bool = False) -> tuple:
    """Where an item stands among others (ADR-045 ruling 46): the priority ``high``, ``medium``,
    ``low`` (any other last), then the lower tier, then none, then a ``bug``, which has no tier,
    then the id in natural order. What the oracle's fallback ranks by and where the mirror
    inserts a newly filed item (ADR-027 ruling 18)."""
    text = str(priority or "").strip().lower()
    text = _COUNTS_AS.get(text, text)
    priority_key = PRIORITIES.index(text) if text in PRIORITIES else len(PRIORITIES)
    tiered = _TIER.fullmatch(str(tier).strip())
    within = (0, float(tiered[1])) if tiered else (1, 0.0)
    if bug:
        within = (2, 0.0)
    return (priority_key, within, natural(item_id))


def label_key(tier: Any, priority: Any) -> tuple:
    """A free label's rank (ADR-031 D10): an idea's of that priority and tier,
    with no id, so :func:`ranks_after` compares it by those two only."""
    return (*rank_key("", tier, priority)[:2], None)


#: The rank after every other: an entry whose item is not found and that
#: carries no rank of its own. It ties with itself.
LAST: tuple = (len(PRIORITIES) + 1, (0, 0.0), None)


def ranks_after(other: tuple, key: tuple) -> bool:
    """Whether rank ``other`` comes strictly after rank ``key``.

    Two items compare whole, the id last. A label (or :data:`LAST`) has no
    id, so wherever either side is one only priority and tier are compared:
    a tie is never "after", and a newcomer goes behind the entries of its own
    rank (ADR-031 D10).
    """
    if other[2] is None or key[2] is None:
        return other[:2] > key[:2]
    return other > key


def parse(raw: Any, where: str = "the queue") -> Queue:
    """A document as a :class:`Queue`, or a refusal naming what is wrong."""
    if not isinstance(raw, dict):
        raise StateError(f"{where} is not a queue document: a JSON object is expected")
    version = raw.get("version", VERSION)
    if version != VERSION:
        raise StateError(
            f"{where} is version {version!r}; this build reads version {VERSION}"
        )
    entries = raw.get("entries", [])
    if not isinstance(entries, list):
        raise StateError(f"{where}: entries must be a list")
    counter = raw.get("next", 1)
    if isinstance(counter, bool) or not isinstance(counter, int) or counter < 1:
        raise StateError(f"{where}: next must be a positive whole number, got {counter!r}")
    mirrored, dismissed = (_items(raw, key, where) for key in ("mirrored", "dismissed"))
    parsed = [_entry(row, where) for row in entries]
    minted = [int(m.group(1)) for e in parsed if (m := _ID.match(e.id))]
    extra = {k: v for k, v in raw.items()
             if k not in ("version", "next", "entries", "mirrored", "dismissed")}
    return Queue(entries=parsed, next=max([counter, *(n + 1 for n in minted)]),
                 mirrored=mirrored, dismissed=dismissed, _extra=extra)


def _items(raw: Mapping[str, Any], key: str, where: str) -> list[str]:
    """One of the document's lists of work items."""
    held = raw.get(key, [])
    if not isinstance(held, list) or not all(isinstance(i, str) for i in held):
        raise StateError(f"{where}: {key} must be a list of work item ids, got {held!r}")
    return list(held)


def is_day(said: Any) -> bool:
    """Whether ``said`` is a day as the record writes one, ``2027-01-07``."""
    try:
        return isinstance(said, str) and date.fromisoformat(said).isoformat() == said
    except ValueError:
        return False


def _entry(row: Any, where: str) -> Entry:
    if not isinstance(row, dict):
        raise StateError(f"{where}: an entry must be an object, got {row!r}")
    for key in ("id", "ref"):
        value = row.get(key)
        if not isinstance(value, str) or not value.strip():
            raise StateError(f"{where}: an entry's {key} must be text, got {value!r}")
    mode = row.get("mode")
    if mode is not None and mode not in MODES:
        raise StateError(
            f"{where}: entry {row['id']} has mode {mode!r}; an entry's mode is "
            f"{', '.join(MODES)} or unset"
        )
    state = row.get("state", QUEUED)
    if state not in STATES:
        raise StateError(
            f"{where}: entry {row['id']} has state {state!r}; the states are "
            f"{', '.join(STATES)}"
        )
    waits_on = row.get("waits_on")
    if waits_on is not None and (
            not isinstance(waits_on, list)
            or not all(isinstance(w, str) and w.strip() for w in waits_on)):
        raise StateError(
            f"{where}: entry {row['id']} has waits_on {waits_on!r}; it is a list of entry "
            f"and work item ids"
        )
    for key in ("model", "effort", "methodology"):
        value = row.get(key)
        if value is not None and (not isinstance(value, str) or len(value.split()) != 1):
            raise StateError(
                f"{where}: entry {row['id']} has {key} {value!r}; an entry's {key} is one "
                f"word of text (ADR-037 D23)"
            )
    if row.get("words") is not None and not isinstance(row["words"], bool):
        raise StateError(
            f"{where}: entry {row['id']} has words {row['words']!r}; it is true where its brief "
            f"is the user's own words"
        )
    parts = row.get("parts")
    if parts is not None and (
            not isinstance(parts, list)
            or not all(isinstance(p, str) and p.strip() for p in parts)):
        raise StateError(
            f"{where}: entry {row['id']} has parts {parts!r}; it is a list of files, folders "
            f"and things"
        )
    looked = row.get("looked")
    if looked is not None and (not isinstance(looked, str) or not looked.strip()):
        raise StateError(
            f"{where}: entry {row['id']} has looked {looked!r}; it is the reason nobody can "
            f"say its parts"
        )
    put_off = row.get("put_off")
    if put_off is not None and put_off != NO_DAY and not is_day(put_off):
        raise StateError(
            f"{where}: entry {row['id']} has put_off {put_off!r}; it is a day, YYYY-MM-DD, or "
            f"{NO_DAY!r}"
        )
    joined = row.get("joined")
    if joined is not None and (not isinstance(joined, list) or not all(
            isinstance(j, dict) and isinstance(j.get("entry"), str)
            and isinstance(j.get("ref"), str) for j in joined)):
        raise StateError(
            f"{where}: entry {row['id']} has joined {joined!r}; it is a list of entries, each "
            f"with its id and its ref"
        )
    held = {k: v for k, v in row.items() if k != UNKNOWN_KEYS and (k != "parts" or v)}
    return Entry.from_dict(held)


def read_queue(path: Path) -> Queue:
    """The queue at ``path``; an empty one when no file is there yet."""
    if not Path(path).is_file():
        return Queue()
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StateError(f"the queue at {path} is not valid JSON ({exc})") from exc
    except OSError as exc:
        raise StateError(f"cannot read the queue at {path}: {exc}") from exc
    return parse(raw, f"the queue at {path}")


def write_queue(path: Path, queue: Queue) -> None:
    """Replace the file at ``path`` atomically, with sorted keys."""
    path = Path(path)
    JsonStore(path.parent).write(path.name, queue.to_dict())


class QueueUnavailable(UsageError):
    """The project keeps its queue in a data store this machine does not have
    (ADR-035 D12): every reader refuses, and nothing falls back."""


#: How every reader of an unavailable queue begins its refusal (ADR-035 D12).
NOT_HERE = "queue not on this machine"


def unavailable(manifest) -> str | None:
    """Why ``manifest``'s queue cannot be read on this machine, naming the
    link command, or ``None`` when it can (ADR-035 D12)."""
    return (getattr(manifest, "unavailable_records", None) or {}).get("queue")


def refuse_unavailable(manifest) -> None:
    """Raise :class:`QueueUnavailable` when ``manifest``'s queue is not on this
    machine (ADR-035 D12); every reader asks this before it reads."""
    reason = unavailable(manifest)
    if reason:
        raise QueueUnavailable(f"{NOT_HERE}: {reason}")


def in_data_store(manifest) -> bool:
    """Whether ``manifest``'s queue lives in an in-repo project's data store
    (ADR-035 D5): the configuration in the repository, the queue in a store."""
    records = manifest.get("records") or {}
    return (
        records.get("queue") == "store"
        and getattr(manifest, "data_store", None) is not None
        and getattr(manifest, "store", None) is None
    )


def queue_path(manifest, main: Callable[[Path], Path] | None = None) -> Path:
    """Where ``manifest``'s project keeps its queue (D10).

    A store record's path is already joined onto the store root, which is the
    store's main checkout. A repository record is read in the repository's
    main checkout, at the project's place in it, whatever worktree the caller
    stands in: a project has one queue, the one the oracle reads. A queue in
    a data store this machine does not have is refused
    (:class:`QueueUnavailable`), never read from the repository. ``main`` is
    :func:`main_root` for a caller that knows its answer: asking it is two
    processes, and one edit asks for the path several times.
    """
    refuse_unavailable(manifest)
    value = Path(manifest.get("paths.queue") or DEFAULT_PATH)
    if value.is_absolute():
        return value
    return (main or main_root)(Path(manifest.root)) / value


def main_root(root: Path) -> Path:
    """The project's place in its repository's main checkout (D10); ``root``
    itself outside git or when the main checkout cannot be told."""
    return _main_root(Path(root))


def _main_root(root: Path) -> Path:
    main = git.main_checkout(root)
    top = git.toplevel(root)
    if main is None or top is None:
        return root
    try:
        return main / root.resolve().relative_to(top.resolve())
    except ValueError:
        return root


@contextmanager
def editing(
    resolve: Callable[[], Path], lock_store: JsonStore,
    after: Callable[[Queue], None] | None = None,
) -> Iterator[Queue]:
    """Yield the queue for an edit under its lock; written back on a clean exit.

    The lock is ``lock_store``'s ``locks/queue.lock``, the project's state
    root, so it is never written beside the committed file. ``resolve`` says
    where the queue is, and is asked only once the lock is held, so a writer
    that waited while the queue changed home writes to the new one (ADR-035
    D7). An exception inside leaves the file as it was. ``after`` is called
    with the queue once it is written, still under the lock: the plan page is
    rendered and the write committed there (ADR-032 increment 6, ADR-035 D6),
    so no other edit falls between them.
    """
    with lock_store.lock(LOCK):
        path = resolve()
        queue = read_queue(path)
        yield queue
        write_queue(path, queue)
        if after is not None:
            after(queue)


# -- the plan page (ADR-032 D11, increment 6) --------------------------------

#: The plan page's file name, in the docs project's source directory.
PLAN_PAGE = "plan.rst"

#: How a plan page on disk stands against the queue record.
ABSENT = "absent"
UNMANAGED = "unmanaged"
EDITED = "edited"
STALE = "stale"
CURRENT = "current"

#: An entry's kind on the page.
TRIAGE = "triage"
RETRY = "retry"
ITEM = "item"
LABEL = "label"

_PAGE_DIGEST = re.compile(r"^\.\. invariant-queue: ([0-9a-f]{12})$", re.MULTILINE)
_PUNCTUATION = re.compile("([" + re.escape(string.punctuation) + "])")


class PageRefused(UsageError):
    """The plan page cannot be written: nothing was."""


@dataclass(frozen=True)
class SessionPlan:
    """One open session's deliverables, as the page renders them: a value."""

    id: str
    name: str
    plan: tuple[Mapping[str, Any], ...] = ()


def queue_digest(queue: Queue) -> str:
    """Twelve hex of the record as canonical JSON: keys sorted, no whitespace.

    A file written with other spacing is the same record; every field the
    record holds, ``next``, ``mirrored`` and keys this build does not know
    included, is part of it.
    """
    canonical = json.dumps(
        queue.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return managed.digest_of(canonical.encode("utf-8"))


def plan_page(manifest, main: Callable[[Path], Path] | None = None
              ) -> tuple[Path | None, str | None]:
    """Where ``manifest``'s project keeps its plan page, or ``None`` and why.

    ``plan.rst`` in the docs project's source directory, read against the
    checkout :func:`queue_path` reads (the repository's main checkout), or the
    store's docs project where the docs and the queue are both kept there.
    The page lives beside the queue so the two are committed together; with
    the docs and the queue in two homes, nothing would commit the page, so
    there is none. Read without a subprocess where the docs are a store's:
    the docs lock's classification asks this on every tool call.

    A queue in an in-repo project's data store has its page beside the queue
    file there, ``plan.rst`` in the same directory; it belongs to no docs
    project, so neither ``docs.format`` nor a source directory is asked
    (ADR-035 D8). A queue not on this machine has no page, and why. ``main``
    is as :func:`queue_path` takes it.
    """
    reason = unavailable(manifest)
    if reason:
        return None, f"{NOT_HERE}: {reason}"
    if in_data_store(manifest):
        return queue_path(manifest, main).parent / PLAN_PAGE, None
    fmt = manifest.get("docs.format")
    if fmt != "sphinx":
        return None, (
            f"docs.format is {fmt!r}, not sphinx: the plan page is a page of a Sphinx "
            f"docs project"
        )
    docs_home = manifest.get("records.docs") or "repo"
    queue_home = manifest.get("records.queue") or "repo"
    if docs_home != queue_home:
        return None, (
            f"records.docs is {docs_home} and records.queue is {queue_home}: the plan "
            f"page is written beside the queue, so both must name the same home"
        )
    if needs.docs_store_root(manifest) is not None:
        srcdir = needs.srcdir_of(manifest)
    else:
        srcdir = needs.srcdir_of(manifest, (main or main_root)(Path(manifest.root)))
    if srcdir is None or not srcdir.is_dir():
        return None, "no docs project source directory resolves, so there is no plan page"
    return srcdir / PLAN_PAGE, None


def render_page(
    queue: Queue,
    *,
    source: str,
    needs: Container[str],
    is_item: Callable[[str], bool],
    sessions: Sequence[SessionPlan] = (),
    on: str | None = None,
) -> str:
    """The plan page for ``queue``, rST, managed marker first (ADR-032 D11).

    The queue in order, each entry's linked item a ``:need:`` reference when
    it is one of ``needs`` and plain text otherwise, so the page builds
    strictly; ``is_item`` says whether a ref is a work item id (the domain's
    test, handed in). Then each of ``sessions`` with a deliverable, as of
    ``on`` (a date, never a clock time); with ``on`` ``None`` the part says it
    was not read. Every free text is escaped, so nothing queued can open
    inline markup.
    """
    digest = queue_digest(queue)
    lines = [
        f".. invariant-queue: {digest}",
        "",
        "Plan",
        "====",
        "",
        (
            f"Generated by ``invariant queue render`` from ``{source}`` (queue "
            f"{digest}). Do not edit this file: the queue changes through "
            f"``invariant queue``, which renders this page again. A hand-written "
            f"release plan or roadmap stays beside it."
        ),
        "",
        "Queue",
        "-----",
        "",
    ]
    lines += _queue_table(queue, needs, is_item)
    lines += ["Session plans", "-------------", ""]
    lines += _session_part(sessions, on)
    return managed.managed_text("\n".join(lines).rstrip("\n") + "\n", "sphinx")


def _queue_table(queue: Queue, needs: Container[str], is_item: Callable[[str], bool]) -> list[str]:
    if not queue.entries:
        return ["The queue is empty.", ""]
    lines = [
        "The queue in order: what runs next is the first queued entry.",
        "",
        ".. list-table::",
        "   :header-rows: 1",
        "",
    ]
    rows = [["#", "Entry", "Ref", "Kind", "Item", "Waits on", "Status"]]
    for position, entry in enumerate(queue.entries, start=1):
        linked = entry.ref if is_item(entry.ref) else entry.serves
        rows.append([
            str(position),
            _plain(entry.id),
            _plain(entry.ref),
            _kind(entry, is_item),
            "none" if not linked else (
                f":need:`{linked}`" if linked in needs else _plain(linked)
            ),
            ", ".join(f":need:`{dep}`" if dep in needs else _plain(dep)
                      for dep in entry.waits_on or ()) or "none",
            _status(entry),
        ])
    for row in rows:
        lines.append(f"   * - {row[0]}")
        lines += [f"     - {cell}" for cell in row[1:]]
    return [*lines, ""]


def _status(entry: Entry) -> str:
    """The status cell: the state, a proposal, until when it is put off, and the route, the model and the effort with
    whether they are signed (ADR-037 D23, ADR-045 I18B, I26C)."""
    status = entry.state + (", proposed" if entry.mode == PROPOSE else "") + (
        "" if entry.put_off is None else ", put off" if entry.put_off == NO_DAY
        else f", put off until {_plain(entry.put_off)}")
    own = [f", {key} {_plain(value)}"
           for key, value in (("route", entry.methodology), ("model", entry.model),
                              ("effort", entry.effort)) if value]
    yes = ", signed" if entry.signed else ", confirmed" if entry.confirmed else ""
    return status + "".join(own) + (yes if own else "")


def _kind(entry: Entry, is_item: Callable[[str], bool]) -> str:
    if entry.triage_of:
        return TRIAGE
    if entry.retry_of:
        return RETRY
    return ITEM if is_item(entry.ref) else LABEL


def _session_part(sessions: Sequence[SessionPlan], on: str | None) -> list[str]:
    if on is None:
        return [
            (
                "Rendered without the session plans: they are engine state, read when "
                "``invariant queue render`` runs."
            ),
        ]
    lines = [
        (
            f"The open sessions' deliverables as of {on}, read from the engine's state "
            f"where the page was rendered. This part is a dated snapshot; "
            f"``docs.plan_current`` checks the queue part only."
        ),
        "",
    ]
    shown = [s for s in sorted(sessions, key=lambda s: (s.name, s.id))
             if plan_reader.entries(list(s.plan))]
    if not shown:
        return [*lines, "No open session records a deliverable."]
    for session in shown:
        title = f"{_plain(session.name or 'unnamed')} ({_plain(session.id)})"
        lines += [title, "~" * len(title), "", "::", ""]
        for line in plan_reader.render_lines(list(session.plan)):
            lines += [f"   {part}" for part in line.splitlines() or [""]]
        lines.append("")
    return lines


def _plain(text: str) -> str:
    """``text`` as inert rST: whitespace collapsed, each punctuation mark escaped."""
    return _PUNCTUATION.sub(r"\\\1", " ".join(str(text).split()))


def page_digest(text: str) -> str | None:
    """The queue digest a plan page names, or ``None`` where it names none."""
    found = _PAGE_DIGEST.search(text)
    return None if found is None else found.group(1)


def page_standing(text: str | None, queue: Queue) -> str:
    """How a plan page's text (``None``: no file) stands against ``queue``.

    Only the queue part is judged: the session plans are a dated snapshot of
    engine state and never make a page stale (ADR-032 D11).
    """
    if text is None:
        return ABSENT
    marker, body = managed.split_managed(text, "sphinx")
    if marker is None:
        return UNMANAGED
    if marker != managed.digest_of(body.encode("utf-8")):
        return EDITED
    return CURRENT if page_digest(body) == queue_digest(queue) else STALE
