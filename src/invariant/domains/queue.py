"""The queue's operations: what may go on it, and the edits (ADR-027 D2, D10).

Not an FSM. ``core/queue`` owns the record; this domain decides which ``ref``
an entry may name, vets the ``ref`` and the ``brief`` the way a handoff note
is vetted (``domains/session.vet_line``), and makes each edit under the
queue's lock. The CLI writes through it; the oracle only reads the record.

Increment 2 adds the chain's writes, which the CLI makes on the watcher's
behalf (D9): :meth:`QueueDomain.begin` (an entry ``started``, or a backlog
start minted as one), :meth:`QueueDomain.mark` and :meth:`QueueDomain.fail`,
which marked a failed start and queued ruling 9's triage and one retry.

ADR-038 increment 1 (ruling 5, D3, D5): :meth:`QueueDomain.fail` only marks
the entry failed with its reason; :meth:`QueueDomain.prune_triage` is the
user's one-time removal of the triage entries ruling 9 left; and
:meth:`QueueDomain.add_continuation` puts a session's continuation at the
head, ``resumes`` naming it, for the hand-over to launch.

Increment 3 adds the guard the phone's confirmed edits carry: ``move`` and
``remove`` with ``expect_at`` refuse, writing nothing, unless the entry is
still queued at the position the confirm saw, checked under the same lock.

Increment 5 (ADR-027 rulings 18 to 20) adds the backlog mirror,
:meth:`QueueDomain.mirror`: one idempotent reconcile that puts every open
item in a mirrored state on the queue once, by backlog rank, and takes a
queued mirrored entry off when its item closes or another live entry serves
it. It reads the backlog of the main checkout (or the store), so an item filed
in a worktree reaches the queue when it lands. An entry may name the item it
serves (``serves``, :meth:`QueueDomain.link`). :meth:`QueueDomain.after_reproduce`
routes a reproduce-first session's verdict, which the oracle read from the
item, in one locked edit.

ADR-031 increment 3 (D10, ruling 9) places a session's ``add`` by rank: with
no ``at``, an entry a session adds goes before the first queued ranked entry
(the mirror's, or one placed by rank) that ranks after it, each ranked by its
item in the main checkout's backlog, else by the ``rank`` it carries, else
last. A session's free label names its priority. The mirror ranks its inserts
against the same entries, so the two keep one order.

ADR-032 increment 6 (D11) adds the plan page's write, :meth:`QueueDomain.render`:
``core/queue`` renders the page beside the queue and this domain writes it,
under the queue's lock, with the need ids the docs project declares and the
live sessions' plans it reads. Every edit above renders it again in the same
lock, after the record is written; a page that cannot be written never fails
the edit, and why is kept in :attr:`QueueDomain.notes`.

ADR-027 ruling 22 (IDEA_082, D65 to D68) adds waits. :meth:`QueueDomain.add`
takes ``waits_on`` and :meth:`QueueDomain.wait_on` replaces it; each
dependency is checked under the lock, judged by ``core/queue.waits`` against
the backlog's standing: an unknown entry, a work item that names no item, a
label, the entry itself, a cycle and a dependency that can never finish are
refused, writing nothing; an entry whose ref is a work item is stored as the
item, and a finished one is accepted; both are said in
:attr:`QueueDomain.told`. :meth:`QueueDomain.remove` refuses an entry a queued
entry waits on, the mirror keeps one, ``fail``'s retry carries the failed
entry's waits, and :meth:`QueueDomain.strand` marks an entry whose wait can
never finish failed (ADR-027 ruling 24, D78): the chain's write.

ADR-027 ruling 23 (BUG_162, D73 to D77): :meth:`QueueDomain.requeue` takes a
position (none keeps the entry where it stands: a work-free session's yield);
:meth:`QueueDomain.done` closes a queued or started entry by the user's
ruling; :meth:`QueueDomain.add` takes ``retry_of``, a retry of a failed entry
added again by hand, and :meth:`QueueDomain.remove_retry` takes a failed
entry's live retry off, both found through ``core/queue.live_retry``; the
triage brief :meth:`QueueDomain.fail` writes names only the failed entry.

ADR-035 increment 2 (D3, D6, D7): after each write and its page render, still
under the queue's lock, the queue file and the page are handed to the
injected :class:`RecordCommitter` (``domains/recordcommit`` since ADR-036)
with ``Queue: <verb> <entry id>[, ...]``,
the entries the edit changed. The CLI injects one that commits in a data
store's main checkout; :class:`NoCommit`, the default, commits nothing. A
commit that fails never fails the edit: why is kept in
:attr:`QueueDomain.notes`. The queue's path is resolved once the lock is held.

ADR-035 increment 4 (D7): the path was resolved under the lock from the
manifest the domain was built with, which a writer that waited out a queue
move's landing would still read as the old home. Once the lock is held,
every edit, :meth:`QueueDomain.mirror` and :meth:`QueueDomain.render` now ask
the injected :data:`QueueHome` for the manifest and the committer as the
project stands then, and take both, so that writer writes and commits in the
new home. With none injected the domain keeps what it was built with.

ADR-037 increment 7 (IDEA_087, D22 to D28) adds the gate on an entry's model.
The queue owns the policy: an entry whose model the line
(``core/modelline.ModelLine``) says needs the user's signature is written only
with the signed record, and a window is launched on such a model only while
that record holds (:meth:`QueueDomain.launch_model`). How the line is read,
how a signature is asked and how a record is verified are the injected
:class:`EntryModels` port's, which the CLI implements. :meth:`QueueDomain.add`
takes ``model`` and ``by``, :meth:`QueueDomain.set_model` switches a queued
entry (ruling 20), and :meth:`QueueDomain.add_continuation` takes the
session's model and asks its own signature (ruling 23). With no port injected
an entry naming a model is refused and the launch answers none: the gate fails
closed.

ADR-043 increment 5 (ruling 6, D9, I5): :meth:`QueueDomain.accept` turns a
queued entry of the ``propose`` mode into an ordinary entry where it stands,
the oracle page's Add to queue…; with ``expect_at`` it is refused, writing
nothing, unless the entry is still queued there, as ``move`` and ``remove``
are.

ADR-046 increment 3 (D2): an entry says what its work changes, its ``parts``,
or why nobody can say it. :meth:`QueueDomain.add` takes either and
:meth:`QueueDomain.declare` replaces them on a queued entry; ``domains/parts``
vets them before the lock is taken.

ADR-045 increment 7 (I7) adds what the sheet of a task on its line does:
:meth:`QueueDomain.unwait` drops waits, :meth:`QueueDomain.retry` queues a
failed entry's work once more, and :meth:`QueueDomain.remove_all` takes
several entries off together. Each, and :meth:`QueueDomain.done`, takes
``unchanged``, the digest of the queue it was asked about, and refuses,
writing nothing, once the queue is another.

ADR-045 increment 18 (I18B) adds an entry's effort beside its model, one of the
levels the port names (``EntryModels.efforts``). One signature is for both.
:meth:`QueueDomain.add` and :meth:`QueueDomain.set_model` take ``sign``, which
asks for it where the model line would not; what is signed names the entry as it
would then be, with the entries joined into it. :meth:`QueueDomain.launch_model`
holds an entry that carries a signature to it whatever the line says, and
answers both or neither.

ADR-045 increment 24 (I24B) adds :meth:`QueueDomain.sort_notes`, the one open entry that sorts a
project's notes, first of what is queued. :meth:`QueueDomain.move` marks an entry that goes up as
placed by hand, and a new item's place is looked for behind the last such one; what it is placed
by is the priority first, then the tier, a bug after the ideas of its priority.

ADR-045 increment 26 (I26C): :meth:`QueueDomain.add` takes a task in the user's own words, a place
said in words, and a route of its own. One with fewer checkpoints than the project's own
(:class:`OwnRoute`) needs the user's yes, by a signature or at a terminal.
:meth:`QueueDomain.launch_model` answers the route beside the model and the effort, and
:meth:`QueueDomain.lane_for` what a session's pipeline is held to.

BUG_287 (DEC_ADR_045_B287) adds what is done with a suggestion: :meth:`QueueDomain.put_off` until a
day, or back, and :meth:`QueueDomain.dismiss`, which lets go of what waits for it in the same edit.
"""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Container, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol, TypeVar

from ..core import joining, settings, suggestions
from ..core import needs as needs_reader
from ..core import queue as record
from ..core.commonfiles import common_files
from ..core.docformat import rst_directives
from ..core.errors import GateFailure, InvariantError, ManifestError, UsageError
from ..core.guidelines import managed_state
from ..core.machines import pipeline_ids
from ..core.modelline import ModelLine, forbidden_entry
from ..core.parts import Common
from ..core.plainwords import TITLE_LETTERS, plain, sentence, short
from ..core.privacy import PrivacyScanner
from ..core.queue import (
    BACKLOG,
    DONE,
    FAILED,
    HAND,
    LAST,
    MET,
    NEVER,
    OPEN_STATES,
    PRIORITIES,
    PROPOSE,
    QUEUED,
    RANK,
    SORTING,
    STARTED,
    USER,
    Entry,
    Queue,
    label_key,
    rank_key,
    ranks_after,
)
from ..core.settings import Facts
from ..core.signing import (
    RECORD_PREFIX,
    Confirmation,
    SignedRecord,
    SigningDeclined,
    SigningRefused,
)
from ..core.store import InertStore, JsonStore
from .parts import declared, vet_reason
from .recordcommit import NoCommit, RecordCommitter
from .session import HANDOFF_NOTE_MAX, SessionDomain, vet_line, vet_text
from .workitem import ITEM_TYPES, WorkItemDomain

#: A ``ref`` is a name, not a prompt.
REF_MAX = 200
#: A ``brief`` is a first prompt, bounded as a handoff note is.
BRIEF_MAX = HANDOFF_NOTE_MAX
#: Who added an entry the chain wrote: a backlog start (a triage and a retry,
#: until ADR-038 ruling 5).
ORACLE = "oracle"
#: All that the entry that sorts the user's notes changes (ADR-045 I24B).
SORTING_PARTS = ("thing:notes",)
#: The type of an item that ranks after the ideas of its priority (ADR-045 ruling 46).
BUG = "bug"
#: How an entry the user closed done says why (ADR-027 D76).
USER_RULING = "done by the user's ruling: "
#: The state role an item machine marks the states the mirror puts on the
#: queue with (ADR-027 ruling 18), when ``oracle.chain.mirror_states`` is null.
MIRROR_ROLE = "mirror"
#: The state role of a bug that is proven before it is fixed (ruling 20).
REPRODUCE_ROLE = "reproduce"
#: A source directory's folders that are never pages of it.
_NOT_PAGES = frozenset({"_build", "__pycache__"})
#: The longest model text an entry takes (ADR-037 D23).
MODEL_MAX = 100
#: What :meth:`QueueDomain.set_model` is not told to change. ``None`` is a change:
#: to the project's own.
AS_IT_IS: Any = object()
#: What a window runs on where an entry's own does not hold: always both.
DEFAULTS = "the default model and effort"
#: Why an entry's own does not hold, in the words of the notice about it.
NO_LINE = "what needs your passkey is not known here"
NO_LEVEL = "the effort it asks for is not known here"
NOT_ALLOWED = "it needs your passkey for that, and you gave none"
NOT_HELD = "your signature for that does not hold any more"
UNREAD = "what you allowed for it could not be read"
NO_ROUTE = "the route it asks for is not known here"
YES_NOT_HELD = "your yes to that does not hold any more"
#: What a task goes by whose words give no name in plain words (ADR-045 I26C).
OWN_TASK = "A task of your own"
#: The project's own setting that an entry's route stands in for.
PIPELINE = "methodology.pipeline"
#: The last line of a plan that is signed though the model line would not ask.
SIGNED_ANYWAY = "the model line does not ask for this; it was asked for with --sign"


#: Where the queue lives as the project stands now, and what commits it there
#: (ADR-035 D7): a factory of one home's manifest and committer, asked once the
#: queue's lock is held (an Abstract Factory, the two always of one home). The
#: CLI, the composition root, injects it.
QueueHome = Callable[[], tuple[Any, RecordCommitter]]


#: What asks the user at a terminal (ADR-045 I26C): what is shown, what the yes is to, and the
#: question; it answers who said yes, or ``None``.
Yes = Callable[[list[str], dict[str, Any], str], str | None]


#: What a session that says its entry's files gets back (:meth:`QueueDomain.say_started`).
_Said = TypeVar("_Said")


class EntryModels(Protocol):
    """What the gate on an entry's model asks outside the queue (ADR-037 D28).

    A port this domain owns; the composition root injects its implementation
    (``cli/signed_entries.CliEntryModels``). ``line`` is the model line in
    force, ``forbidden`` the forbidden-model list, ``efforts`` the host's effort
    levels, lowest first, ``project`` the identity a
    signed plan names; ``sign`` files the planned confirmation as a signing
    request, waits, and answers the verified record, its nonce spent, or
    raises ``SigningRefused`` (no signer, not signed in the wait, a signature
    that does not hold), ``SigningDeclined`` among them when the user declined
    the request on the oracle page (ADR-037 D31). ``ready`` is asked once the
    signature is there and before it is spent: a reason why what was signed cannot
    be written any more ends in ``SigningRefused`` too, the signature kept.
    ``verify`` raises ``SigningRefused`` for a record
    this machine's signers do not verify.
    """

    def line(self) -> ModelLine: ...

    def forbidden(self) -> tuple[str, ...]: ...

    def efforts(self) -> tuple[str, ...]: ...

    def project(self) -> str: ...

    def sign(self, confirmation: Confirmation, by: str | None,
             ready: Callable[[], str | None] | None = None) -> SignedRecord: ...

    def verify(self, record: SignedRecord) -> None: ...


@dataclass(frozen=True)
class LaunchModel:
    """What a window launched for an entry runs on (ADR-037 D26, ADR-045 I18B): a
    value.

    ``model`` and ``effort`` ``None`` are the project's own. Where an entry's own
    were not used both are ``None``: ``note`` says why with every id, for the
    terminal and the log, and ``why`` in plain words, for the user's notice. ``route``
    is the entry's where the user's yes to it holds (ADR-045 I26C), and ``route_why``
    why it is not, as ``why`` is.
    """

    model: str | None
    note: str | None = None
    effort: str | None = None
    why: str | None = None
    route: str | None = None
    route_why: str | None = None


@dataclass(frozen=True)
class OwnRoute:
    """The project's own route, with what others are measured by (ADR-045 I26C;
    ``patterns.rst#domain.value-object``). Which has fewer checkpoints is what
    ``core/settings`` calls looser, so a task and the settings cannot disagree."""

    lane: str
    facts: Facts

    def fewer(self, lane: str, than: str | None = None) -> int:
        """How many checkpoints of ``than``, the project's own where none is named, ``lane`` has
        not. One nobody knows has fewer."""
        than = than or self.lane
        if not settings.compare(PIPELINE, than, lane, self.facts).looser:
            return 0
        had, has = (set(self.facts.lanes.get(name, ())) for name in (than, lane))
        return len(had - has) or 1

    def warning(self, lane: str) -> str | None:
        """What can go wrong on ``lane``, as the settings say it, or ``None``."""
        return settings.warning(PIPELINE, self.lane, lane, self.facts)


@dataclass(frozen=True)
class LaneChoice:
    """The route a session's pipeline runs on, ``None`` for the project's own, and what is said
    of it where it is not the task's own (``patterns.rst#domain.value-object``)."""

    lane: str | None
    said: str | None = None


@dataclass(frozen=True)
class Unheld:
    """Why an entry may not run on what it names (ADR-045 I18B): a value.

    ``problem`` is exact, with ids; ``why`` is the same in plain words, one clause.
    """

    problem: str
    why: str


@dataclass(frozen=True)
class PageRendered:
    """What one render of the plan page did: a value (ADR-032 increment 6).

    ``status`` is ``new``, ``current`` (not written), ``stale`` or ``edited``
    (written over the hand edit); ``none`` with no page home, ``reason``
    saying why. ``relpath`` is the page spelled from the checkout it is in.
    """

    path: Path | None
    status: str
    written: bool
    relpath: str | None = None
    reason: str | None = None


class QueueDomain:
    """One project's queue, read and edited through its lock."""

    def __init__(self, manifest, store: JsonStore,
                 today: Callable[[], str] | None = None,
                 committer: RecordCommitter | None = None,
                 home: QueueHome | None = None,
                 models: EntryModels | None = None,
                 common: Callable[[Any], Common] = common_files,
                 route: Callable[[], OwnRoute] | None = None) -> None:
        self.manifest = manifest
        #: The state root's store: its ``locks/queue.lock`` guards each edit.
        self.store = store
        #: What commits each write's paths (ADR-035 D6); none by default.
        self.committer = committer or NoCommit()
        #: Asked under the lock for the queue's home now (ADR-035 D7); none
        #: keeps the manifest and committer above.
        self.home = home
        #: The gate's outside (ADR-037 D28); none refuses every model.
        self.models = models
        #: The project's own route (ADR-045 I26C), read when it is asked; none refuses every
        #: route of an entry's own.
        self.route = route
        self._own_route: OwnRoute | None = None
        #: A project's common files (ADR-046 D3); the CLI adds the host's.
        self.common = common
        #: The date the plan page's session part is dated with.
        self.today = today or (lambda: datetime.now(UTC).astimezone().date().isoformat())
        #: Why an edit's render of the plan page wrote nothing, one line each.
        self.notes: list[str] = []
        #: What an edit tells besides its result: a range expanded, an entry
        #: stored as its work item, a dependency finished already (ruling 22).
        self.told: list[str] = []
        #: Each root's place in the main checkout, asked once an edit
        #: (:meth:`_main_root`).
        self._mains: dict[Path, Path] = {}

    @property
    def path(self) -> Path:
        return record.queue_path(self.manifest, self._main_root)

    def _main_root(self, root: Path) -> Path:
        """``core/queue.main_root``, kept until the next lock is held: one edit asks
        for it at every path it names, and each answer is two processes."""
        if root not in self._mains:
            self._mains[root] = record.main_root(root)
        return self._mains[root]

    @property
    def items(self) -> WorkItemDomain:
        return WorkItemDomain(self.manifest)

    def _rehome(self) -> None:
        """Take the queue's home as the project stands now (ADR-035 D7): called
        once the lock is held, so a writer that waited out a queue move writes
        in the new home."""
        self._mains.clear()
        if self.home is not None:
            self.manifest, self.committer = self.home()

    def _resolved(self) -> Path:
        """The queue's path, its home asked first; under the lock."""
        self._rehome()
        return self.path

    @contextmanager
    def _locked(self) -> Iterator[None]:
        """The queue's lock, held with its home asked (ADR-035 D7)."""
        with self.store.lock(record.LOCK):
            self._rehome()
            yield

    @contextmanager
    def _editing(self, verb: str, *named: str, tail: str | None = None) -> Iterator[Queue]:
        """One edit under the queue's lock: written, rendered and committed.

        The path is resolved once the lock is held (ADR-035 D7). The commit
        message names the entries the edit changed, added or removed, else
        ``named`` (an edit that only reorders), and ``tail`` (a mark's state).
        """
        before: dict[str, str] = {}

        def after(queue: Queue) -> None:
            self._rerender(queue)
            self._commit(verb, _changed(before, queue) or list(named), tail)

        with record.editing(self._resolved, self.store, after=after) as queue:
            before.update(_by_id(queue))
            yield queue

    def _write(self, verb: str, queue: Queue, before: dict[str, str]) -> None:
        """Write, render and commit an edit that only then knows it changed something, under the
        lock its caller holds; ``before`` is :func:`_by_id` as it was read."""
        record.write_queue(self.path, queue)
        self._rerender(queue)
        self._commit(verb, _changed(before, queue))

    def _commit(self, verb: str, ids: Sequence[str], tail: str | None = None) -> None:
        """Hand the queue file and its page to the committer; never raises."""
        message = " ".join(part for part in (f"Queue: {verb}", ", ".join(ids), tail) if part)
        try:
            paths = [self.path]
            page, _why = record.plan_page(self.manifest, self._main_root)
            if page is not None:
                paths.append(page)
            note = self.committer.commit(paths, message)
        except (InvariantError, OSError, ValueError) as exc:
            note = str(exc)
        if note:
            self.notes.append(f"queue not committed: {note}")

    def list(self) -> Queue:
        return record.read_queue(self.path)

    def add(
        self,
        ref: str | None,
        brief: str | None = None,
        added_by: str = USER,
        at: int | None = None,
        mode: str | None = None,
        serves: str | None = None,
        priority: str | None = None,
        tier: int | None = None,
        increment: str | None = None,
        waits_on: list[str] | None = None,
        retry_of: str | None = None,
        model: str | None = None,
        by: str | None = None,
        parts: Sequence[str] | None = None,
        unknown: str | None = None,
        effort: str | None = None,
        sign: bool = False,
        *,
        words: str | None = None,
        next_up: bool = False,
        after: str | None = None,
        methodology: str | None = None,
        yes: Yes | None = None,
    ) -> Entry:
        """Put ``ref`` on the queue: by rank, at the end, or at position ``at``.

        Everything is checked before the file is touched: the ``ref`` and the
        ``brief`` vetted, a work-item ``ref`` found open, ``serves`` an open
        work item, the rank flags, and no open entry already holding the same
        ``ref``. A session's entry (``added_by`` a session's id) with no
        ``at`` is placed by rank (ADR-031 D10, :meth:`_ranked`); a user's
        is appended, and takes no ``priority`` or ``tier``. ``waits_on`` is
        checked under the lock (:meth:`_waits`, ADR-027 D67), and an entry
        whose waits, or whose being a failed entry's retry, would close a
        loop is refused (ADR-027 ruling 25, D80).

        ``retry_of`` adds a retry of a failed entry (ADR-027 D77), checked
        under the lock (:meth:`_retried`): stored with the work's first entry,
        and taking the failed entry's brief, waits, mode, model and effort where
        none is given.

        ``model`` names the model the entry's window runs on (ADR-037 D23).
        Where the model line says it needs the user's signature, every check
        that writes nothing runs first, then the injected port signs the
        add's planned confirmation (``by`` the signer, else the only one),
        outside the lock, and the entry is written with ``model`` and
        ``signed``. A retry's model is the failed entry's where none is given,
        and it is signed on its own, never copied (ruling 23).

        ``effort`` is one of the host's levels (ADR-045 I18B); no line asks for a
        signature on it. ``sign`` has both signed whatever the line says.

        ``parts`` says what the work changes, ``unknown`` why nobody can say it
        (ADR-046 D2); a retry has the failed entry's where neither is given.

        ``words`` are the user's own (ADR-045 I26C): the brief, line breaks kept, marked as
        theirs. With no ``ref`` they give the label too (:meth:`called`). The very same
        words are refused while an open entry has them. ``next_up`` is before the first queued entry
        and ``after`` right behind another, which it then waits on; both are found under the lock.

        ``methodology`` is the route its pipeline runs on. One with fewer checkpoints than the
        project's own is written only with the user's yes: the signature, which then covers all
        that is asked, else what ``yes`` answers, who said it at a terminal. A retry has the
        failed entry's route and, with the same words, goes by its yes (:meth:`_yes_of`).
        """
        if words is None and ref is None:
            raise UsageError("name what goes on the queue, a work item or a label, or give the "
                             "task in the user's words; nothing was queued")
        if words is not None and brief is not None:
            raise UsageError("a task has one first prompt, the user's words or a brief, not both; "
                             "it is not queued")
        if sum((at is not None, next_up, after is not None)) > 1:
            raise UsageError("name one place: a position, next, or behind another entry; it is "
                             "not queued")
        unnamed = ref is None
        if ref is not None:
            ref = vet_line(
                self.manifest, ref, noun="queue ref",
                one_line="a queue ref is one line: a work item id or a short label.",
                refused="it is not queued", again="queue it again", bound=REF_MAX,
            )
        own = words is not None
        if words is not None:
            brief = self._vet_words(words)
        elif brief is not None:
            brief = self._vet_brief(brief)
        if mode is not None and mode not in record.MODES:
            raise UsageError(
                f"an entry's mode is {', '.join(record.MODES)} or unset, not {mode!r}"
            )
        changes, looked = self._changes(parts, unknown)
        if ref is None:
            ref = self.called(brief or "")
        self._check_item(ref)
        if serves is not None:
            self._check_served(serves)
        if increment is not None:
            increment = record.check_increment(increment)
        rank, key, by_id = self._ranked(ref, added_by, priority, tier, serves)
        by_rank = _is_session(added_by) and at is None and not next_up and after is None
        if methodology is not None:
            methodology = self._vet_route(methodology)
        joined = work = confirmed = None
        if retry_of is not None:
            failed = self._retried(self.list(), retry_of, ref)
            work, joined = failed.retry_of or failed.id, failed.joined
            same = brief is None or brief == failed.brief
            if brief is None:
                brief, own = failed.brief, bool(failed.words)
            mode = failed.mode if mode is None else mode
            model = failed.model if model is None else model
            effort = failed.effort if effort is None else effort
            waits_on = waits_on or failed.waits_on
            if changes is None and looked is None:
                changes, looked = failed.parts, failed.looked
            if methodology is None:
                # The yes was for that work: with other words the route is asked about anew.
                methodology = failed.methodology
                confirmed = self._yes_of(failed) if same else None
        model = self._vet_model(model) if model is not None else None
        effort = self._vet_effort(effort) if effort is not None else None
        after = after.strip() if after is not None else None

        def deps(queue: Queue) -> list[str] | None:
            """What it would wait on, or a refusal: all that the line itself can say no to."""
            return self._addable(queue, ref, brief if own else None, after, waits_on, retry_of)

        def moved() -> str | None:
            """Why the line as it is now does not take it."""
            told, self.told = self.told, []
            try:
                deps(self.list())
            except UsageError as exc:
                return str(exc)
            finally:
                self.told = told
            return None

        why = moved() if own or model or effort or methodology or after else None
        if why is not None:
            raise UsageError(why)
        place = ("next" if next_up else f"after {after}" if after is not None
                 else "end" if own and at is None and not by_rank else None)
        on = _on(model, effort, methodology)
        shown = [f"queue add {ref} {on}", *_brief_line(brief), *self._place_line(place, after),
                 *self._route_lines(methodology), f"  added by {added_by}"]
        payload = {"ref": ref, "brief": brief, "mode": mode,
                   "serves": serves, "increment": increment,
                   "waits_on": list(waits_on) if waits_on else None,
                   "retry_of": retry_of, "at": at, "priority": priority, "tier": tier,
                   "added_by": added_by, **({"words": True} if own else {}),
                   **({"place": place} if place else {})}
        question = f"Add this entry {on}?"
        signed = self._signature(
            model, effort, methodology, sign=sign, joined=joined, command="queue add", by=by,
            question=question, shown=shown, payload=payload, ready=moved)
        if signed is not None:
            confirmed = None
        elif methodology is not None and confirmed is None:
            confirmed = self._yes(methodology, yes, shown, payload, question)
        with self._editing("add") as queue:
            if unnamed and signed is None:
                ref = self._label(queue, brief or "")
            waits = deps(queue)
            if by_rank:
                at = self._place(queue, key, by_id)
            elif next_up:
                head = queue.head()
                at = queue.entries.index(head) + 1 if head is not None else None
            elif after is not None:
                at = queue.entries.index(queue.find(after)) + 2
            entry = queue.add(ref, added_by=added_by, brief=brief, at=at, mode=mode,
                              serves=serves, increment=increment, waits_on=waits,
                              retry_of=work, model=model, effort=effort, signed=signed,
                              parts=changes, looked=looked, methodology=methodology,
                              words=True if own else None, confirmed=confirmed)
            entry.rank = rank
            entry.placed = RANK if by_rank else None
            entry.joined = joined
            loop = record.loop_through(queue, entry.id)
            if loop is not None:
                raise UsageError(f"{entry.id} {entry.ref} "
                                 f"{record.loop_words(queue, loop, entry.id)}; nothing was "
                                 f"queued")
            return entry

    def _addable(self, queue: Queue, ref: str, words: str | None, after: str | None,
                 waits_on: list[str] | None, retry_of: str | None) -> list[str] | None:
        """What a new entry waits on in ``queue``, or a refusal: its ref or its ``words`` are
        there already, what it is to stand behind is over or gone, what it retries is not to be,
        or what it waits on can never be done. Asked before the user is, once the user said yes
        and before a signature is spent, and under the lock."""
        if retry_of is not None:
            self._retried(queue, retry_of, ref)
        if words is not None:
            _refuse_same_words(queue, words)
        _refuse_held(queue, ref)
        if after is not None:
            before = queue.find(after)
            if before.state not in OPEN_STATES:
                raise UsageError(f"{after} is {before.state}, so nothing can stand behind it")
        waits = [*([after] if after is not None else []), *(waits_on or ())]
        return self._waits(queue, waits, f"Q{queue.next}") if waits else None

    def called(self, words: str) -> str:
        """What a task of these words of the user's is called on the line as it is now, where
        they give it no name (ADR-045 I26C). It writes nothing: :meth:`add` asks the same."""
        return self._label(self.list(), words)

    def _label(self, queue: Queue, words: str) -> str:
        """The first sentence of ``words``, with a number where an open entry of ``queue`` has
        it. One that names a file, a command or an id, or says nothing by itself, is
        :data:`OWN_TASK`: a line names its tasks in plain words. The name the oracle finds its
        own entry by is never free."""
        said = sentence(words)
        named = (plain(said) and any(ch.isalnum() for ch in said)
                 and not record.is_entry_id(said) and not self._item_shaped(said))
        label = first = short(said) if named else OWN_TASK
        taken = {SORTING, *(e.ref for e in queue.entries if e.state in OPEN_STATES)}
        count = 1
        while label in taken:
            count += 1
            tail = f" {count}"
            label = short(first, TITLE_LETTERS - len(tail)) + tail
        return label

    def _place_line(self, place: str | None, after: str | None) -> list[str]:
        """Where it is to stand, in what is shown before a yes."""
        if place is None:
            return []
        if after is not None:
            return [f"  behind {after} {self.list().find(after).ref}"]
        return ["  next on the queue" if place == "next" else "  at the end of the queue"]

    @staticmethod
    def _retried(queue: Queue, entry_id: str, ref: str) -> Entry:
        """The failed entry a retry added by hand names, refused unless it may.

        Entry ``entry_id`` must be ``failed``, of the same ``ref``, with no
        queued or started retry of its work on the queue (ADR-027 D77).
        """
        failed = queue.find(entry_id)
        if failed.state != FAILED:
            raise UsageError(f"{entry_id} is {failed.state}, not failed: only a failed "
                             f"entry is retried; nothing was queued")
        if failed.ref != ref:
            raise UsageError(f"{entry_id} is {failed.ref!r}, not {ref!r}: a retry is the same "
                             f"work; nothing was queued")
        live = record.live_retry(queue, entry_id)
        if live is not None:
            raise UsageError(f"{live.id} already retries {entry_id} ({live.state}); "
                             f"nothing was queued")
        return failed

    def retry(self, entry_id: str, *, added_by: str = USER, by: str | None = None,
              unchanged: str | None = None) -> Entry:
        """Queue failed entry ``entry_id``'s work once more (ADR-045 I7).

        The new entry has the failed one's ref, first prompt, model, effort, route, item,
        increment, continued session and the entries joined into it, and names the work's first try
        as what it retries, so what waited on the failed one waits on it
        (ADR-027 D64). It stands where the first of those stands
        (``core/queue.retry_place``). It is an ordinary entry even where the
        failed one was proposed: that one started, so it had its yes. It waits
        on nothing: what the failed one
        waited for was there when it started, or can never be. Refused as
        :meth:`add` with ``retry_of`` is.

        A model that asks for the user's signature is signed again, outside
        the lock; an effort asks for none, since the user's yes to it was for this
        work. The queue may change while the user decides, so ``unchanged``
        is held to before the signature is asked, and after it only what was
        signed: the failed entry itself.
        """
        queue = self.list()
        queue.expect_unchanged(unchanged)
        failed = self._retriable(queue, entry_id)
        self._check_item(failed.ref)
        if failed.serves is not None:
            self._check_served(failed.serves)
        model = self._vet_model(failed.model) if failed.model else None
        effort = self._vet_effort(failed.effort) if failed.effort else None
        work, on = failed.retry_of or failed.id, _on(model, effort, failed.methodology)
        signed = self._signature(
            model, effort, failed.methodology, joined=failed.joined,
            command="queue add", by=by, question=f"Try this again {on}?",
            shown=[f"queue retry {failed.id} {failed.ref} {on}",
                   *_brief_line(failed.brief), *self._route_lines(failed.methodology),
                   f"  added by {added_by}"],
            payload={"ref": failed.ref, "brief": failed.brief,
                     "mode": None, "serves": failed.serves,
                     "increment": failed.increment, "waits_on": None, "retry_of": work,
                     "at": None, "priority": None, "tier": None, "added_by": added_by,
                     **({"resumes": failed.resumes} if failed.resumes else {}),
                     **({"words": True} if failed.words else {})})
        confirmed = self._yes_of(failed) if signed is None else None
        with self._editing("retry") as queue:
            if signed is None:
                queue.expect_unchanged(unchanged)
            again = self._retriable(queue, entry_id)
            if again.to_dict() != failed.to_dict():
                raise UsageError(f"{entry_id} changed while its model was signed; nothing was "
                                 f"queued")
            entry = queue.add(failed.ref, added_by=added_by, brief=failed.brief,
                             at=record.retry_place(queue, failed),
                             serves=failed.serves, increment=failed.increment, retry_of=work,
                             resumes=failed.resumes, model=model, effort=effort,
                             signed=signed, parts=failed.parts, looked=failed.looked,
                             methodology=failed.methodology, words=failed.words,
                             confirmed=confirmed)
            entry.joined = failed.joined
            return entry

    def _retriable(self, queue: Queue, entry_id: str) -> Entry:
        """The failed entry ``entry_id`` whose work no other entry has in hand."""
        failed = self._retried(queue, entry_id, queue.find(entry_id).ref)
        _refuse_held(queue, failed.ref)
        return failed

    def _ranked(self, ref: str, added_by: str, priority: str | None, tier: int | None,
                serves: str | None) -> tuple[dict | None, tuple, dict]:
        """What a session's entry ranks by (ADR-031 D10, DEC_ADR_031_I3).

        Returns the ``rank`` the entry keeps, its key and the main checkout's
        items by id, which every ranked entry is ranked by. A user's add takes
        no flags and ranks nothing. A work item the main checkout holds ranks
        by its own fields; one it does not hold yet by the flags, else last. A
        free label must name its priority; its tier is ``tier``, else its
        served item's, else none.
        """
        if priority is not None and priority not in PRIORITIES:
            raise UsageError(
                f"a priority is {', '.join(PRIORITIES)}, not {priority!r}; it is not queued"
            )
        if tier is not None and (isinstance(tier, bool) or not isinstance(tier, int)):
            raise UsageError(f"a tier is a whole number, not {tier!r}; it is not queued")
        if not _is_session(added_by):
            if priority is not None or tier is not None:
                raise UsageError(
                    "a user's queue add appends: --priority and --tier rank a session's "
                    "follow-up (ADR-031 ruling 9). Place it with --at N; it is not queued"
                )
            return None, LAST, {}
        by_id = self._backlog_by_id()
        if self._item_shaped(ref):
            item = by_id.get(ref)
            if item is not None:
                fields = item.fields or {}
                rank = {"tier": fields.get("tier"), "priority": fields.get("priority")}
                return rank, _rank(item), by_id
            if priority is None and tier is None:
                return None, LAST, by_id
            return ({"tier": tier, "priority": priority},
                    rank_key(ref, tier, priority, bug=self._bug_shaped(ref)), by_id)
        if priority is None:
            raise UsageError(
                f"a follow-up with no work item names its priority: add --priority "
                f"{'|'.join(PRIORITIES)} (ADR-031 ruling 9); {ref!r} is not queued"
            )
        if tier is None and serves is not None:
            tier = self._served_tier(serves, by_id)
        return {"tier": tier, "priority": priority}, label_key(tier, priority), by_id

    def _served_tier(self, serves: str, by_id: dict):
        """The tier of the item a label serves: the main checkout's copy, else
        the one in this checkout, which the served check already found."""
        item = by_id.get(serves) or self.items.get(serves)
        return (item.fields or {}).get("tier")

    def _backlog_by_id(self) -> dict:
        """The main checkout's (or the store's) items by id, as the mirror reads them."""
        return {item.id: item for item in WorkItemDomain(self._backlog_manifest()).list()}

    def _place(self, queue: Queue, key: tuple, by_id: dict) -> int | None:
        """The position an entry of rank ``key`` goes in: before the first
        queued ranked entry (the mirror's, or one placed by rank) that ranks
        after it; ``None`` for the end. Hand-queued, the oracle's and started,
        done or failed entries are never ranked against, and one the user moved
        up is never passed."""
        behind = max((position for position, entry in enumerate(queue.entries, start=1)
                      if entry.state == QUEUED and entry.placed == HAND), default=0)
        for position, entry in enumerate(queue.entries, start=1):
            if (position <= behind or entry.state != QUEUED
                    or (entry.added_by != BACKLOG and entry.placed != RANK)):
                continue
            if ranks_after(self._entry_key(entry, by_id), key):
                return position
        return None

    def _entry_key(self, entry: Entry, by_id: dict) -> tuple:
        """A ranked entry's rank: its item's, else the one it carries, else last."""
        item = by_id.get(entry.ref)
        if item is not None:
            return _rank(item)
        held = entry.rank
        if not isinstance(held, dict):
            return LAST
        if self._item_shaped(entry.ref):
            return rank_key(entry.ref, held.get("tier"), held.get("priority"),
                            bug=self._bug_shaped(entry.ref))
        return label_key(held.get("tier"), held.get("priority"))

    def link(self, entry_id: str, item: str | None) -> Entry:
        """Say entry ``entry_id`` serves work item ``item``, or nothing with ``None``.

        The link the mirror reads (ADR-027 ruling 18): an item a live entry
        serves is not mirrored, so a label such as ``ADR-029 inc 1`` serving
        ``IDEA_060`` keeps that idea off the queue while the label is queued
        or started. ``item`` must be an open work item.
        """
        if item is not None:
            self._check_served(item)
        with self._editing("link", entry_id) as queue:
            entry = queue.find(entry_id)
            entry.serves = item
            return entry

    def name_increment(self, entry_id: str, increment: str | None) -> Entry:
        """Say entry ``entry_id`` carries ``increment``, or nothing with ``None``.

        The reference ``docs.increments_carried`` reads (ADR-031 D20); only
        its shape is checked here.
        """
        if increment is not None:
            increment = record.check_increment(increment)
        with self._editing("increment", entry_id) as queue:
            entry = queue.find(entry_id)
            entry.increment = increment
            return entry

    def declare(self, entry_id: str, parts: Sequence[str] | None = None,
                unknown: str | None = None) -> Entry:
        """Replace what queued entry ``entry_id`` says it changes (ADR-046 D2): its
        ``parts``, or in ``unknown`` why nobody can say them, or nothing at all. An
        entry that has started says its own; a refusal writes nothing."""
        changes, looked = self._changes(parts, unknown)
        with self._editing("parts", entry_id) as queue:
            entry = queue.find(entry_id)
            if entry.state != QUEUED:
                raise UsageError(f"{entry_id} is {entry.state}; only a queued entry says what "
                                 f"it changes this way. Nothing was written")
            return queue.declare(entry_id, changes, looked)

    # -- joining entries (ADR-046 D23) ----------------------------------------------

    def offers(self) -> list[joining.Offer]:
        """The queued entries that share most of what they change, and so could be one
        session. Nothing is joined by it."""
        return joining.offers(self.list(), self.common(self.manifest), self._unproven())

    def join(self, entry_ids: Sequence[str], *, check: bool = False) -> Entry:
        """Make ``entry_ids`` one entry, whose session does the work of all: the user said
        yes to it, which the caller asked for. With ``check`` it only says what it would come
        to, or refuses, and writes nothing."""
        unproven = self._unproven()
        if check:
            return joining.join(self.list(), entry_ids, unproven)
        with self._editing("join", *entry_ids) as queue:
            return joining.join(queue, entry_ids, unproven)

    def _unproven(self) -> set[str]:
        """The bugs that are proven before they are fixed, each in a session of its own."""
        if self.manifest.get("oracle.chain.reproduce_first") is False:
            return set()
        items = self.items
        states = {t: items.machine(t).states_with_role(REPRODUCE_ROLE) for t in ITEM_TYPES}
        return {i.id for i in items.list(open_only=True) if i.status in states.get(i.type, ())}

    def say_started(self, entry_id: str, parts: Sequence[str] | None, unknown: str | None,
                    decide: Callable[[list[str] | None, Callable[[], None]], _Said]) -> _Said:
        """What started entry ``entry_id`` changes, said by its own session (ADR-046 D22).

        ``decide`` is asked under the queue's lock, with the parts vetted and a function that
        writes them on the entry, so that what holds them can be written after the entry and
        under its own lock. What it raises leaves the queue as it was; its answer is returned.
        """
        changes, looked = self._changes(parts, unknown)
        with self._editing("parts", entry_id) as queue:
            entry = queue.find(entry_id)
            if entry.state != STARTED:
                raise UsageError(f"{entry_id} is {entry.state}; only a started entry's session "
                                 f"says its files this way. Nothing was written")

            def write() -> None:
                queue.declare(entry_id, changes, looked)
                record.write_queue(self.path, queue)

            return decide(changes, write)

    def _changes(self, parts: Sequence[str] | None,
                 unknown: str | None) -> tuple[list[str] | None, str | None]:
        """What an entry keeps of ``parts`` and ``unknown``, vetted; what was found of a
        part is said in :attr:`told`."""
        if parts and unknown is not None:
            raise UsageError("an entry has parts or the reason nobody can say them, not both; "
                             "nothing was written")
        if unknown is not None:
            return None, vet_reason(self.manifest, unknown)
        if not parts:
            return None, None
        found = declared(self.manifest, parts, self.common(self.manifest))
        self.told += found.told
        return found.parts, None

    # -- an entry's model and effort (ADR-037 increment 7, ADR-045 I18B) ---------

    def set_model(self, entry_id: str, model: str | None = AS_IT_IS,
                  effort: str | None = AS_IT_IS, by: str | None = None, *,
                  sign: bool = False, unchanged: str | None = None) -> Entry:
        """Change what queued entry ``entry_id`` runs on (ruling 20, D24, I18B).

        ``None`` is the project's own; what is not given stays as it is. Where the
        model it would have is at or above the line, or with ``sign``, it is
        signed as an add is, its plan naming the entry as it would then be;
        otherwise it is written at once and any signature the entry carried is
        dropped with what it was for, but where it is the user's yes to the entry's route:
        that is asked for again, with what it would then run on. Only a queued entry switches,
        only to something else, and with ``unchanged`` only in that queue; a refusal
        writes nothing.

        The queue may go on while the user decides. What was signed must still
        hold of the entry itself, asked before the signature is spent and once
        more under the lock.
        """
        queue = self.list()
        queue.expect_unchanged(unchanged)
        current = queue.find(entry_id)
        if current.state != QUEUED:
            raise UsageError(f"{current.id} is {current.state}; only a queued entry switches "
                             f"its model or its effort. Nothing was written")
        model = (current.model if model is AS_IT_IS
                 else self._vet_model(model) if model is not None else None)
        effort = (current.effort if effort is AS_IT_IS
                  else self._vet_effort(effort) if effort is not None else None)
        if ((model, effort) == (current.model, current.effort)
                and (current.signed is not None or not sign)
                and self._unheld(queue, current) is None):
            raise UsageError(f"{current.id} runs {_on(model, effort) or 'as the project has it'} "
                             f"already, so there is nothing to change; nothing was written")
        lane = current.methodology
        sign = sign or self.signed_for_its_route(current)
        signed = self._signature(
            model, effort, lane, sign=sign, joined=current.joined,
            command="queue model", by=by, question=f"Run {current.id} {_on(model, effort, lane)}?",
            shown=[f"queue model {current.id} {current.ref}: "
                   + _from_to((current.model, current.effort), (model, effort)),
                   *_brief_line(current.brief), *self._route_lines(lane)],
            payload={"entry": current.id, "ref": current.ref, "brief": current.brief,
                     **({"words": True} if current.words else {})},
            ready=lambda: _moved_on(self.list(), current))
        with self._editing("model", entry_id) as queue:
            if signed is None:
                queue.expect_unchanged(unchanged)
            why = _moved_on(queue, current)
            if why is not None:
                raise UsageError(f"{why}; nothing was written")
            entry = queue.find(entry_id)
            entry.model, entry.effort, entry.signed = model, effort, signed
            return entry

    def launch_model(self, entry_id: str | None) -> LaunchModel:
        """What a window launched for entry ``entry_id`` runs on (ADR-037 D26, I18B).

        No entry, or one naming neither a model nor an effort: the project's own.
        Otherwise the entry's, both of them, unless something is wrong with either
        (:meth:`_unheld`); then neither, with a note saying why. Its route goes by
        itself (:meth:`_astray`), and a bug that is proven first has none of it then.
        Nothing is filed: the launch takes no further signature.
        """
        if entry_id is None:
            return LaunchModel(None)
        queue = self.list()
        entry = next((e for e in queue.entries if e.id == entry_id), None)
        if entry is None:
            return LaunchModel(None)
        chosen, lane = self._runs_on(queue, entry), entry.methodology
        if not lane or self._proven_first(entry):
            return chosen
        astray = self._astray(queue, entry)
        if astray is None:
            return replace(chosen, route=lane)
        note = (f"{entry.id} names the route {lane}, and {astray.problem}, so it takes the "
                f"project's own")
        return replace(chosen, route_why=astray.why,
                       note="; ".join(said for said in (chosen.note, note) if said))

    def _runs_on(self, queue: Queue, entry: Entry) -> LaunchModel:
        """The model and the effort of ``entry``, or the project's own of both and why."""
        if not (entry.model or entry.effort):
            return LaunchModel(None)
        named = f"{entry.id} names {_pair(entry.model, entry.effort)}"
        instead = f"so it runs on {DEFAULTS}"
        if self.models is None:
            return LaunchModel(None, f"{named}, but no model line is in force here, {instead}",
                               why=NO_LINE)
        try:
            unheld = self._unheld(queue, entry)
        except InvariantError as exc:
            unheld = Unheld(f"its model line or signature could not be read ({exc})", UNREAD)
        if unheld is None:
            return LaunchModel(entry.model, effort=entry.effort)
        return LaunchModel(None, f"{named}, and {unheld.problem}, {instead}", why=unheld.why)

    def _unheld(self, queue: Queue, entry: Entry) -> Unheld | None:
        """Why ``entry`` may not run on the model and the effort it names, or ``None``.

        The effort is one of the host's. An entry that carries a signature is held
        to it, below the line too (``core/queue.signature_problem``); one that
        carries none may run where the line asks for none.
        """
        if not (entry.model or entry.effort or entry.signed):
            return None
        models = self._models()
        if entry.effort and entry.effort not in models.efforts():
            return Unheld(f"the host knows no effort {entry.effort}", NO_LEVEL)
        asked = models.line().needs_signature(entry.model)
        if entry.signed is None and not asked:
            return None
        problem = record.signature_problem(entry, queue, models.project(), models.verify)
        if problem is None:
            return None
        above = "its model is at or above the minimum model and " if asked else ""
        return Unheld(f"{above}{problem}", NOT_HELD if entry.signed else NOT_ALLOWED)

    # -- an entry's route (ADR-045 I26C) ---------------------------------------------

    def lane_for(self, session_id: str, name: str, asked: str | None) -> LaneChoice:
        """The route a pipeline of session ``session_id``, called ``name``, runs on.

        ``asked`` is what the start names. A session the queue started for an entry whose route
        holds is held to that one: named none it is the entry's, and another is taken where it
        has no fewer checkpoints. One that has is refused. Everything else changes nothing.
        """
        queue = self.list()
        entry = (record.taken_up(queue, session_id, name)
                 or record.session_entry(queue, session_id))
        if (entry is None or not entry.methodology or self._proven_first(entry)
                or self._astray(queue, entry) is not None):
            return LaneChoice(asked)
        lane, own = entry.methodology, self._own()
        if asked is None or asked == lane:
            return LaneChoice(lane)
        if asked not in own.facts.lanes and asked not in pipeline_ids(self.manifest):
            return LaneChoice(asked)                   # whoever starts it says that there is none
        fewer = own.fewer(asked, than=lane)
        if fewer:
            raise GateFailure(f"Your user chose another route for this task, and this one leaves "
                              f"out {fewer} of its checkpoints.")
        return LaneChoice(asked, f"this task's own route was {lane}")

    def _proven_first(self, entry: Entry) -> bool:
        """Whether its session proves a bug: that has a route of its own, and the entry's is for
        the fix. A backlog that cannot be read says nothing of it."""
        try:
            return entry.ref in self._unproven()
        except InvariantError:
            return False

    def _astray(self, queue: Queue, entry: Entry) -> Unheld | None:
        """Why ``entry`` may not take the route it names, or ``None``.

        It is one the project has. One with fewer checkpoints than the project's own, and one
        of an entry that carries a signature, is there only while the user's yes to it holds
        (``core/queue.route_problem``).
        """
        if self.route is None:
            return Unheld("no route of the project is known here", NO_LINE)
        lane = entry.methodology or ""
        try:
            own = self._own()
            if lane not in own.facts.lanes:
                return Unheld("the project has no such route", NO_ROUTE)
            if entry.signed is None and not own.fewer(lane):
                return None
            project, verify = ("", _nobody_signs) if self.models is None else (
                self.models.project(), self.models.verify)
            problem = record.route_problem(entry, queue, project, verify)
        except InvariantError as exc:
            return Unheld(f"its route or the yes to it could not be read ({exc})", UNREAD)
        if problem is None:
            return None
        return Unheld(problem, NOT_HELD if entry.signed else
                      YES_NOT_HELD if entry.confirmed else NOT_ALLOWED)

    def _own(self) -> OwnRoute:
        if self.route is None:
            raise UsageError("the project's own route is not known here, so an entry naming one "
                             "is refused; nothing was written")
        if self._own_route is None:
            self._own_route = self.route()
        return self._own_route

    def _vet_route(self, lane: str) -> str:
        """``lane`` as one of the routes the project can load."""
        text, known = lane.strip(), self._own().facts.lanes
        if text not in known:
            raise UsageError(f"{lane!r} is no route this project has; it has "
                             f"{', '.join(sorted(known))}. Nothing was written")
        return text

    def _route_lines(self, lane: str | None) -> list[str]:
        """A route in what is shown before a yes, with what can go wrong."""
        if not lane:
            return []
        own, warning = self._own(), self._route_warning(lane)
        fewer = own.fewer(lane)
        return [f"  the route {lane}" + (f" has {_checkpoints(fewer)} fewer than the project's "
                                         f"own, {own.lane}" if fewer else ""),
                *([f"  {warning}"] if warning else [])]

    def _route_warning(self, lane: str | None) -> str | None:
        """What can go wrong on ``lane`` where it has fewer checkpoints than the project's own."""
        own = self._own() if lane else None
        return own.warning(lane) if own and lane and own.fewer(lane) else None

    def _yes(self, lane: str, yes: Yes | None, shown: list[str], payload: dict,
             question: str) -> dict[str, str] | None:
        """The yes a route with fewer checkpoints is written with, asked for where there is
        somebody to ask; ``None`` for one that needs none."""
        fewer = self._own().fewer(lane)
        if not fewer:
            return None
        if yes is None:
            raise SigningRefused(f"this route has {_checkpoints(fewer)} fewer than the project's "
                                 f"own, so it needs the user's yes: --sign")
        who = yes(shown, {**payload, "methodology": lane}, question)
        if who is None:
            raise SigningRefused("you did not say yes to a route with fewer checkpoints")
        return {"by": who}

    def signed_for_its_route(self, entry: Entry) -> bool:
        """Whether the user's signature on ``entry`` is their yes to its route too. One signature
        covers all that an entry runs on, so another model or effort is then signed again,
        whatever it is (:meth:`set_model`); who shows that before asks it here."""
        return entry.signed is not None and self._yes_of(entry) is not None

    def _yes_of(self, source: Entry) -> dict[str, str] | None:
        """Whose yes the same work goes by once more: ``source``'s, or the one that goes by
        itself. ``None`` where its route needs none or nobody gave one."""
        if not source.methodology or not self._own().fewer(source.methodology):
            return None
        given = source.confirmed if source.signed is None else source.signed
        if not isinstance(given, Mapping) or not given.get("by"):
            return None
        of = source.id if source.signed is not None else given.get("of") or source.id
        return {"by": given["by"], "of": of}

    def _vet_model(self, model: str) -> str:
        """``model`` as one word the launch takes and the forbidden list allows (D23)."""
        text = model.strip() if isinstance(model, str) else ""
        if (not text or len(text.split()) != 1 or text.startswith("-")
                or len(text) > MODEL_MAX):
            raise UsageError(
                f"an entry's model is one word of the host's own text, not starting with "
                f"'-', at most {MODEL_MAX} characters; got {model!r}. Nothing was written"
            )
        held = forbidden_entry(text, self._models().forbidden())
        if held is not None:
            raise UsageError(
                f"{text} is on the forbidden-model list (it holds {held!r}), so no entry runs "
                f"on it; nothing was written"
            )
        return text

    def _vet_effort(self, effort: str) -> str:
        """``effort`` as one of the host's own levels (ADR-045 I18B)."""
        text = effort.strip() if isinstance(effort, str) else ""
        levels = self._models().efforts()
        if text not in levels:
            said = f"its levels are {', '.join(levels)}" if levels else "it knows none"
            raise UsageError(f"{effort!r} is no effort the host knows; {said}. Nothing was "
                             f"written")
        return text

    def _models(self) -> EntryModels:
        if self.models is None:
            raise UsageError("no model line is in force here, so an entry naming a model or "
                             "an effort is refused; nothing was written")
        return self.models

    def _signature(self, model: str | None, effort: str | None, route: str | None, *,
                   command: str,
                   payload: dict, shown: list[str], question: str, by: str | None,
                   sign: bool = False, joined: list[dict[str, Any]] | None = None,
                   ready: Callable[[], str | None] | None = None) -> dict | None:
        """The user's signature on what an entry runs on, where the line asks one for
        ``model`` or ``sign`` asks for it (ADR-037 D23, ADR-045 I18B): ``{by,
        request, record}``, else ``None``.

        The plan names ``payload`` and the model, and the effort, the route and the entries
        ``joined`` only where there are any, so a plan without them is the one it
        always was: an open request is found again and a kept record holds. What can go
        wrong on the route is its ``warning``, which whoever is asked reads above the passkey.
        """
        if sign and not (model or effort or route):
            raise UsageError("there is neither a model nor an effort nor a route to sign; "
                             "nothing was written")
        if model is None and not sign:
            return None
        models = self._models()
        line = models.line()
        asked = line.needs_signature(model)
        if not (asked or sign):
            return None
        warning = self._route_warning(route)
        confirmation = Confirmation(
            command=command, project=models.project(), files=(), question=question,
            shown=(*shown, *(f"  with {j['entry']} {j['ref']}" for j in joined or ()),
                   line.why(model) if asked else SIGNED_ANYWAY),
            payload={**payload, "model": model, **({"effort": effort} if effort else {}),
                     **({"methodology": route} if route else {}),
                     **({"warning": warning} if warning else {}),
                     **({"joined": joined} if joined else {})})
        signed = models.sign(confirmation, by, ready)
        return {"by": signed.who, "request": signed.id.removeprefix(RECORD_PREFIX),
                "record": signed.to_dict()}

    # -- waits (ADR-027 ruling 22) ---------------------------------------------

    def wait_on(self, entry_id: str, waits_on: list[str] | None) -> Entry:
        """Replace what queued entry ``entry_id`` waits on, or clear it with ``None``.

        Each dependency is checked as :meth:`add` checks it, and a loop
        through the entries' waits, a done entry's carriers or a failed
        entry's retry is refused too, naming it and the wait to drop (D67,
        ADR-027 ruling 25, D80). A refusal writes nothing.
        """
        with self._editing("wait-on", entry_id) as queue:
            entry = queue.find(entry_id)
            if entry.state != QUEUED:
                raise UsageError(
                    f"{entry_id} is {entry.state}; only a queued entry waits. Nothing was "
                    f"written"
                )
            if not waits_on:
                entry.waits_on = None
                return entry
            deps = self._waits(queue, waits_on, entry_id)
            loop = record.loop_through(queue, entry_id, [
                record.Link(entry_id, record.WAITS_ON, d) for d in deps
                if record.is_entry_id(d)])
            if loop is not None:
                raise UsageError(f"{entry_id} waiting on {', '.join(deps)} "
                                 f"{record.loop_words(queue, loop, entry_id)}; nothing was "
                                 f"written")
            entry.waits_on = deps
            return entry

    def unwait(self, entry_ids: Sequence[str], on: str | None = None,
               unchanged: str | None = None) -> list[Entry]:
        """Let each of ``entry_ids`` go without its wait on ``on``, or without any
        (ADR-045 I7). All of them in one edit, or none: a queued entry that has
        no such wait refuses it."""
        ids = list(dict.fromkeys(entry_ids))
        with self._editing("unwait", *ids) as queue:
            queue.expect_unchanged(unchanged)
            return [queue.unwait(entry_id, on) for entry_id in ids]

    def standings(self) -> dict[str, tuple[str, str]]:
        """Each work item's standing for a wait (D66), from this checkout's backlog."""
        items = self.items
        return record.item_standings(items.list(), items.machine,
                                     self.manifest.get("oracle.chain.delivered_states"))

    def _waits(self, queue: Queue, specs: list[str], own: str) -> list[str]:
        """``specs`` as the ids an entry ``own`` may wait on, or a refusal.

        A range is expanded; an entry id must be on the queue, and one whose
        ref is a work item is stored as that item; a work item id must name an
        item; anything else is refused, as is ``own`` itself and a dependency
        that can never finish. One already finished is accepted. What was
        changed or accepted is said in :attr:`told`.
        """
        ids = record.expand_waits(queue, specs)
        for token in (t.strip() for spec in specs for t in str(spec).split(",")):
            if record.RANGE_RE.match(token):
                expanded = record.expand_waits(queue, [token])
                self.told.append(f"{token} is {', '.join(expanded)}")
        by_id = {e.id: e for e in queue.entries}
        deps: list[str] = []
        for dep in ids:
            if record.is_entry_id(dep):
                found = by_id.get(dep)
                if found is None:
                    raise UsageError(f"the queue has no entry {dep}; nothing was written")
                if dep == own:
                    raise UsageError(f"an entry cannot wait on itself ({own}); nothing was "
                                     f"written")
                if self._item_shaped(found.ref):
                    self.told.append(f"{dep} is {found.ref}: the wait is on the item")
                    dep = found.ref
            elif not self._item_shaped(dep):
                raise UsageError(
                    f"{dep!r} is neither a queue entry id (Q<n>) nor a work item id: an "
                    f"entry waits only on those; nothing was written"
                )
            if dep not in deps:
                deps.append(dep)
        items = self.standings() if any(not record.is_entry_id(d) for d in deps) else {}
        for dep in deps:
            if not record.is_entry_id(dep) and dep not in items:
                raise UsageError(f"{dep} names no work item; nothing was written")
        probe = Entry(id=own, ref="", waits_on=deps)
        for wait in record.waits(queue, probe, items):
            if wait.state == NEVER:
                raise UsageError(
                    f"{wait.why}: it can never finish, so the entry would never start; "
                    f"nothing was written"
                )
            if wait.state == MET:
                self.told.append(f"{wait.why}: finished already")
        return deps

    def strand(self, entry_id: str, reason: str) -> Entry:
        """Mark queued entry ``entry_id`` failed, saying why.

        The chain's write for an entry whose wait can never finish (ADR-027
        ruling 24, D78, superseding D65): invariant writes no proposal, so the
        entry fails and a work item it names stays on the backlog. An entry no
        longer queued is left as it is.
        """
        with self._editing("strand", entry_id) as queue:
            entry = queue.find(entry_id)
            if entry.state == QUEUED:
                return queue.mark(entry_id, FAILED, reason=reason)
            return entry

    # -- a session's account of its brief (ADR-031 D17) ----------------------

    def serving_session(self, session_id: str) -> Entry | None:
        """The started entry naming session ``session_id``, if any."""
        return record.serving_session(self.list(), session_id)

    def carrier_problems(self, carriers, own: str | None) -> list[str]:
        """Why each of ``carriers`` does not carry a remainder: an open
        entry other than ``own``, or an open backlog item, does."""
        queue = self.list()
        wanted = [c for c in carriers if c not in {e.id for e in queue.entries}]
        open_items = {i.id for i in self.items.list(open_only=True)} if wanted else set()
        return record.carrier_problems(queue, open_items, carriers, own)

    # -- the chain's writes (increment 2) -----------------------------------

    def begin(self, entry_id: str | None, ref: str) -> str:
        """A chained start is about to launch: its entry ``started``; its id.

        ``entry_id`` ``None`` is a backlog start, recorded as an entry of its
        own (``added_by`` ``oracle``), so every chained start is on the queue
        (D4) and the backlog fallback skips its item from then on.
        """
        with self._editing("begin") as queue:
            if entry_id is None:
                return queue.add(ref, added_by=ORACLE, state=STARTED).id
            queue.mark(entry_id, STARTED)
            return entry_id

    def mark(self, entry_id: str, state: str, session: str | None = None,
             reason: str | None = None) -> Entry:
        """Move an entry to ``state``: the chain's ``started`` (with its session),
        ``done`` or ``failed``."""
        with self._editing("mark", entry_id, tail=state) as queue:
            return queue.mark(entry_id, state, session=session, reason=reason)

    def fail(self, entry_id: str, reason: str) -> Entry:
        """Mark ``entry_id`` failed with ``reason``; nothing else is queued.

        ADR-038 ruling 5 (D3): a failure is marked and the user is told; no
        triage and no retry goes on the queue. A refusal writes nothing.
        """
        with self._editing("fail", entry_id) as queue:
            return queue.mark(entry_id, FAILED, reason=reason)

    def prune_triage(self) -> dict[str, list]:
        """Remove every entry with ``triage_of`` set: the user's one-time cleanup.

        ADR-038 ruling 5 (D3's design reading): the triage entries ruling 9
        queued, in any state, are taken off, their ids never issued again. One
        a queued entry waits on is kept, with its waiters, as :meth:`remove`
        would refuse it. Nothing is written when nothing is removed. Returns
        ``{"removed": [Entry], "kept": [(Entry, [waiter ids])]}``.
        """
        if not any(e.triage_of for e in self.list().entries):
            return {"removed": [], "kept": []}
        removed: list[Entry] = []
        kept: list[tuple[Entry, list[str]]] = []
        with self._editing("prune") as queue:
            for entry in [e for e in queue.entries if e.triage_of]:
                waiting = record.waiters(queue, entry.id)
                if waiting:
                    kept.append((entry, [w.id for w in waiting]))
                    continue
                removed.append(queue.remove(entry.id))
        return {"removed": removed, "kept": kept}

    def add_continuation(self, session_id: str, name: str, brief: str) -> Entry:
        """A session's continuation at the head of the queue (ADR-038 D5).

        ``ref`` is the session's name, ``resumes`` its id, ``added_by`` the
        session, ``brief`` the first prompt of the window that resumes it,
        vetted as any brief is. A continuation of the same session already
        queued is moved to the head and returned; one already started is
        refused. A refusal writes nothing.

        A new continuation takes the route, the model and the effort of the entry that started
        or last continued the session (``core/queue.session_entry``); where the line
        asks a signature it is asked here, its own (ADR-037 ruling 23, D25),
        and a refusal (not signed in the wait) queues nothing. Declined on the
        oracle page, the continuation is queued on the project's own of both, its
        reason and :attr:`told` saying so (ruling 31, D32).
        """
        brief = self._vet_brief(brief)
        model = effort = signed = declined = lane = confirmed = None
        queue = self.list()
        if _continuation(queue, session_id) is None:
            source = record.session_entry(queue, session_id)
            model = self._vet_model(source.model) if source and source.model else None
            effort = self._vet_effort(source.effort) if source and source.effort else None
            lane = source.methodology if source else None
            on = _on(model, effort, lane)
            try:
                signed = self._signature(
                    model, effort, lane, command="session next", by=None,
                    question=f"Continue this session {on}?",
                    shown=[f"session next: continue {name} ({session_id}) {on}",
                           *self._route_lines(lane)],
                    payload={"resumes": session_id, "ref": name, "brief": brief})
            except SigningDeclined as exc:
                said = f": {exc.note}" if exc.note else ""
                declined = (f"{_pair(model, effort)} was declined on the oracle page{said}; "
                            f"it runs on {DEFAULTS}")
                model = effort = None
            if source is not None and signed is None:
                confirmed = self._yes_of(source)
        with self._editing("continue") as queue:
            open_ = _continuation(queue, session_id)
            if open_ is not None and open_.state != QUEUED:
                raise UsageError(f"{open_.id} already resumes session {session_id} "
                                 f"({open_.state}); nothing was queued")
            if open_ is not None:
                queue.move(open_.id, 1)
                return open_
            entry = queue.add(name, added_by=session_id, brief=brief, at=1,
                              resumes=session_id, model=model, effort=effort,
                              signed=signed, methodology=lane, confirmed=confirmed)
            if declined is not None:
                entry.reason = declined
                self.told.append(declined)
            return entry

    def requeue(self, entry_id: str, to: int | None = None) -> Entry:
        """Put an entry back ``queued`` with no session, at ``to``, in one edit.

        ``to`` ``None`` keeps it where it stands. A user's Retry of a stalled
        chained start (ADR-027 ruling 12) names the head, 1; a work-free
        session's yield (ruling 23, D73, D75) names the user's position or
        none. It is not ruling 9's one retry, so the entry keeps its own
        ``retry_of``, ``triage_of`` and ``waits_on`` as they were.
        """
        with self._editing("requeue", entry_id) as queue:
            return queue.requeue(entry_id, to)

    def done(self, entry_id: str, reason: str, unchanged: str | None = None) -> Entry:
        """Close a queued or started entry as done by the user's ruling (ADR-027 D76).

        Its reason is "done by the user's ruling: <reason>", one line vetted
        as a brief is. No failed mark, no triage, no retry. An entry already
        ``done`` or ``failed`` is refused, writing nothing, and so is a queue
        that is not ``unchanged`` since (ADR-045 I7).
        """
        reason = vet_line(
            self.manifest, reason, noun="done reason",
            one_line="a done reason is one line: the user's ruling.",
            refused="the entry is not closed", again="close it again", bound=BRIEF_MAX,
        )
        with self._editing("done", entry_id) as queue:
            queue.expect_unchanged(unchanged)
            entry = queue.find(entry_id)
            if entry.state not in OPEN_STATES:
                raise UsageError(f"{entry_id} is {entry.state} already; nothing was changed")
            return queue.mark(entry_id, DONE, reason=f"{USER_RULING}{reason}")

    def remove_retry(self, entry_id: str) -> Entry:
        """Take failed entry ``entry_id``'s live retry off the queue (ADR-027 D77).

        The retry is found under the lock (``core/queue.live_retry``), so a
        triage brief naming the failed entry removes the right one after any
        edit. Refused when there is none, and, as :meth:`remove` refuses, when
        a queued entry waits on it.
        """
        with self._editing("remove") as queue:
            retry = record.live_retry(queue, entry_id)
            if retry is None:
                raise UsageError(f"no queued or started entry retries {entry_id}; "
                                 f"nothing was removed")
            self._refuse_waited_on(queue, retry.id)
            return queue.remove(retry.id)

    def remove(self, entry_id: str, expect_at: int | None = None) -> Entry:
        """Take an entry off; with ``expect_at``, only while it is queued there.

        The check is made under the queue's lock, in the same edit, so a
        confirm from the phone never removes an entry that moved or started
        since (ADR-027 increment 3). An entry a queued entry waits on is
        refused, naming the waiters (ruling 22, D67). A refusal writes nothing.
        """
        with self._editing("remove", entry_id) as queue:
            if expect_at is not None:
                self._expect(queue, entry_id, expect_at, "removed")
            self._refuse_waited_on(queue, entry_id)
            return queue.remove(entry_id)

    def remove_all(self, entry_ids: Sequence[str],
                   unchanged: str | None = None) -> list[Entry]:
        """Take ``entry_ids`` off in one edit (ADR-045 I7). One of them may wait on
        another; a queued entry that would stay and waits on one refuses all."""
        ids = list(dict.fromkeys(entry_ids))
        with self._editing("remove", *ids) as queue:
            queue.expect_unchanged(unchanged)
            for entry_id in ids:
                self._refuse_waited_on(queue, entry_id, going=ids)
            return [queue.remove(entry_id) for entry_id in ids]

    def accept(self, entry_id: str, expect_at: int | None = None) -> Entry:
        """Make queued proposal ``entry_id`` an ordinary entry where it stands.

        Its ``propose`` mode is cleared and nothing else of it changes, so the
        chain runs it in its turn (ADR-043 ruling 6, D9, I5). With
        ``expect_at`` it is refused unless still queued at that position,
        checked under the lock as the phone's move and remove are. An entry
        that is not queued, or not a proposal, is refused; a refusal writes
        nothing.
        """
        with self._editing("accept", entry_id) as queue:
            entry = queue.find(entry_id)
            if expect_at is not None:
                self._expect(queue, entry_id, expect_at, "changed")
            if entry.state != QUEUED:
                raise UsageError(f"{entry_id} is {entry.state}; only a queued proposal is "
                                 f"added to the queue, so nothing was changed")
            if entry.mode != PROPOSE:
                raise UsageError(f"{entry_id} is not a proposal: it is an ordinary queued "
                                 f"entry already, so nothing was changed")
            entry.mode = entry.put_off = None
            return entry

    # -- a suggestion (BUG_287) ------------------------------------------------

    def put_off(self, entry_id: str, until: str | None, unchanged: str | None = None) -> Entry:
        """Put suggestion ``entry_id`` off until the day ``until``, or with
        ``core/queue.NO_DAY`` until the user looks for it; ``None`` brings it back.

        It changes how it is shown and nothing that starts. Refused, writing nothing: an
        entry that is no suggestion, a day that is not to come, and bringing back one that
        is not put off.
        """
        if until is not None and until != record.NO_DAY:
            if not record.is_day(until):
                raise UsageError(f"{until!r} is no day: name it as YYYY-MM-DD. Nothing was changed")
            if until <= self.today():
                raise UsageError(f"a suggestion is put off until a day to come, and {until} is "
                                 f"none; nothing was changed")
        with self._editing("put-off" if until else "bring-back", entry_id) as queue:
            queue.expect_unchanged(unchanged)
            entry = self._suggestion(queue, entry_id)
            if until is None and entry.put_off is None:
                raise UsageError(f"{entry_id} is not put off; nothing was changed")
            entry.put_off = until
            return entry

    def dismiss(self, entry_ids: Sequence[str],
                unchanged: str | None = None) -> tuple[list[Entry], list[Entry]]:
        """Take the suggestions ``entry_ids`` off, and let what waits for them go on without,
        in one edit; those that are gone, and those that wait for less now.

        The work items they name are kept as ``dismissed``, or :meth:`mirror` and the chain's
        backlog fallback would take them up, and what was dismissed would start by itself.
        """
        ids = list(dict.fromkeys(entry_ids))
        with self._editing("dismiss", *ids) as queue:
            queue.expect_unchanged(unchanged)
            refs = [self._suggestion(queue, entry_id).ref for entry_id in ids]
            queue.dismissed += [ref for ref in refs if self._item_shaped(ref)]
            return suggestions.dismiss(queue, ids)

    def _suggestion(self, queue: Queue, entry_id: str) -> Entry:
        """Queued entry ``entry_id``, refused unless nobody decided it yet: it is of the
        ``propose`` mode, or the project's own chain setting offers what stands there."""
        entry = queue.find(entry_id)
        if entry.state != QUEUED:
            raise UsageError(f"{entry_id} is {entry.state}, so it is not a suggestion any more; "
                             f"nothing was changed")
        setting = "backlog" if entry.added_by == BACKLOG else "queue"
        if PROPOSE not in (entry.mode, self.manifest.get(f"oracle.chain.{setting}")):
            raise UsageError(f"{entry_id} is not a suggestion: it is an ordinary queued entry; "
                             f"nothing was changed")
        return entry

    @staticmethod
    def _refuse_waited_on(queue: Queue, entry_id: str, going: Container[str] = ()) -> None:
        """Refuse to take ``entry_id`` off while a queued entry waits on it that
        is not ``going`` with it."""
        waiting = [e for e in record.waiters(queue, entry_id) if e.id not in going]
        if waiting:
            names = ", ".join(e.id for e in waiting)
            verb = "waits" if len(waiting) == 1 else "wait"
            raise UsageError(
                f"{names} {verb} on it: {entry_id} is not removed. Clear the wait with "
                f"'invariant queue wait-on {waiting[0].id} --clear' first"
            )

    def move(self, entry_id: str, to: int, expect_at: int | None = None) -> Queue:
        """Put an entry at position ``to``, by the user's hand; with ``expect_at``, only
        from there. One that goes up is marked so, and nothing new is put before it (ADR-045
        I24B). One that goes down stands as if it had never been: whoever puts a task last wants
        nothing to wait for it."""
        with self._editing("move", entry_id) as queue:
            if expect_at is not None:
                self._expect(queue, entry_id, expect_at, "moved")
            was = queue.entries.index(queue.find(entry_id)) + 1
            entry = queue.move(entry_id, to)
            if to < was:
                entry.placed = HAND
            elif to > was and entry.placed == HAND:
                entry.placed = RANK if entry.rank else None
            return queue

    @staticmethod
    def _expect(queue: Queue, entry_id: str, position: int, verb: str) -> None:
        try:
            queue.expect(entry_id, position)
        except UsageError as exc:
            raise UsageError(f"{exc}; nothing was {verb}") from exc

    def sort_notes(self, prompt: str) -> Entry:
        """The open entry that sorts the user's notes, added where there is none (ADR-045 I24B).

        One for all of them, however often it is asked for: nothing is written where one is queued
        or under way. A new one stands before the first queued entry, since an item only gets its
        place once it is sorted, and moves no other. ``prompt`` is its first prompt with
        ``{entry}`` for its own id: the product's own text, so it is not vetted as a user's is.
        """
        with self._locked():
            queue = record.read_queue(self.path)
            held = queue.holding(SORTING)
            if held is not None:
                return held
            before, head = _by_id(queue), queue.head()
            entry = queue.add(SORTING, added_by=ORACLE, parts=list(SORTING_PARTS),
                              brief=prompt.format(entry=f"Q{queue.next}"),
                              at=queue.entries.index(head) + 1 if head else None)
            self._write("add", queue, before)
            return entry

    # -- the backlog mirror (increment 5) ----------------------------------

    def mirror(self) -> dict:
        """Reconcile the queue with the backlog (ADR-027 ruling 18); what changed.

        Every open item in a mirrored state gets one entry, ``added_by``
        ``backlog``, placed by backlog rank among the queued ranked entries,
        the mirrored ones and those a session placed by rank (ADR-031 D10;
        before the first that ranks after it, else at the end), so
        hand-queued entries keep their places and a first run goes behind
        whatever is queued, in rank order. An item is skipped while any
        entry names it in any state (D18: work that reached the queue is not
        put there again; a retry is ruling 9's and a successor D8's), while a
        live entry serves it, while a live session names it, and once the
        mirror has put it on the queue in its current open spell (so an entry
        the user removed stays off), or its suggestion was dismissed and it is still
        open (BUG_287). A queued mirrored entry leaves when its
        item has left the mirrored states, or another live entry serves it;
        one whose item cannot be found is left alone. Nothing is written when
        nothing changed. Returns ``{"added": [(entry, ref)], "removed":
        [(entry, ref)]}``, with ``"off": True`` when ``oracle.chain.mirror`` is
        off.
        """
        manifest = self._backlog_manifest()
        if manifest.get("oracle.chain.mirror") is False:
            return {"added": [], "removed": [], "off": True}
        items = WorkItemDomain(manifest)
        every = items.list()
        states = self._mirror_states(items, manifest)
        by_id = {item.id: item for item in every}
        wanted = {item.id for item in every if item.status in states.get(item.type, ())}
        working = self._worked_on(manifest, wanted)
        over = {item for item, (standing, _) in record.item_standings(
            every, items.machine, manifest.get("oracle.chain.delivered_states")).items()
            if standing != record.ITEM_OPEN}
        added: list[tuple[str, str]] = []
        removed: list[tuple[str, str]] = []
        with self._locked():
            queue = record.read_queue(self.path)
            before = json.dumps(queue.to_dict(), sort_keys=True)
            entries = _by_id(queue)
            self._unmirror(queue, by_id, wanted, removed)
            named = {e.ref for e in queue.entries}
            served = {e.serves for e in queue.entries if e.state in OPEN_STATES and e.serves}
            queue.dismissed = [item for item in queue.dismissed if item not in over]
            remembered = {*queue.mirrored, *queue.dismissed}
            fresh = [item for item in every if item.id in wanted
                     and item.id not in named | served | remembered | working]
            for item in sorted(fresh, key=lambda i: _rank(i)):
                at = self._place(queue, _rank(item), by_id)
                entry = queue.add(item.id, added_by=BACKLOG, at=at)
                queue.mirrored.append(item.id)
                added.append((entry.id, item.id))
            if json.dumps(queue.to_dict(), sort_keys=True) != before:
                self._write("mirror", queue, entries)
        return {"added": added, "removed": removed}

    @staticmethod
    def _unmirror(queue: Queue, by_id: dict, wanted: set[str],
                  removed: list[tuple[str, str]]) -> None:
        for item_id in list(queue.mirrored):
            if item_id in by_id and item_id not in wanted:
                queue.mirrored.remove(item_id)
        for entry in list(queue.entries):
            if (entry.state != QUEUED or entry.added_by != BACKLOG
                    or record.waiters(queue, entry.id)):
                continue
            closed = entry.ref in by_id and entry.ref not in wanted
            served = any(other is not entry and other.state in OPEN_STATES
                         and entry.ref in (other.ref, other.serves)
                         for other in queue.entries)
            if closed or served:
                queue.entries.remove(entry)
                if entry.ref in queue.mirrored:
                    queue.mirrored.remove(entry.ref)
                removed.append((entry.id, entry.ref))

    def _backlog_manifest(self):
        """The manifest of the main checkout (or the store), whose backlog the
        oracle reads: an item filed in a worktree reaches the queue when it
        lands there (D10)."""
        from ..core.manifest import Manifest

        here = Path(self.manifest.root)
        main = self._main_root(here)
        try:
            if main.resolve() == here.resolve():
                return self.manifest
            return Manifest.locate(main)
        except (ManifestError, OSError):
            return self.manifest

    @staticmethod
    def _mirror_states(items: WorkItemDomain, manifest) -> dict[str, tuple[str, ...]]:
        """Item type -> the states it is mirrored in: ``oracle.chain.mirror_states``,
        each checked against its machine, else each machine's ``mirror`` role."""
        configured = manifest.get("oracle.chain.mirror_states")
        if configured is None:
            return {t: items.machine(t).states_with_role(MIRROR_ROLE) for t in ITEM_TYPES}
        out: dict[str, tuple[str, ...]] = {}
        for item_type, names in configured.items():
            machine = items.machine(item_type)
            unknown = [n for n in names if n not in machine.states or n in machine.terminal]
            if unknown:
                open_states = [s for s in machine.states if s not in machine.terminal]
                raise UsageError(
                    f"oracle.chain.mirror_states.{item_type} names {', '.join(unknown)}, "
                    f"which is no open state of the {item_type} machine; its open states "
                    f"are {', '.join(open_states)}. Nothing was mirrored"
                )
            out[item_type] = tuple(names)
        return out

    def _worked_on(self, manifest, wanted: set[str]) -> set[str]:
        """The mirrored items a live session names, by its name or an open
        deliverable: the engine's only link from a session to an item."""
        if not wanted:
            return set()
        try:
            sessions = SessionDomain(manifest, store=InertStore(Path(manifest.state_root)))
            live = sessions.live()
        except (OSError, ValueError, ManifestError):
            return set()
        texts = []
        for session in live:
            texts.append(session.name or "")
            texts.extend(str(d.get("title") or "") for d in session.plan_open)
        haystack = "\n".join(_normal(t) for t in texts)
        return {item for item in wanted
                if re.search(rf"(?<![a-z0-9]){re.escape(_normal(item))}(?![a-z0-9])",
                             haystack)}

    def after_reproduce(self, entry_id: str, outcome: str) -> Entry:
        """Route a reproduce-first session's verdict (ADR-027 ruling 20), in one
        locked edit: ``core/queue.Queue.after_reproduce`` says what each outcome
        does to the entry (ADR-038 D16). None of them pauses the chain."""
        with self._editing("reproduced", entry_id) as queue:
            return queue.after_reproduce(entry_id, outcome)

    # -- the plan page (ADR-032 increment 6) -------------------------------

    def render(self) -> PageRendered:
        """Render the plan page beside the queue now, under the queue's lock.

        Raises :class:`core.queue.PageRefused`, writing nothing, on a privacy
        finding in the text or a file there that carries no managed marker.
        """
        with self._locked():
            out = self._render(record.read_queue(self.path))
            if out.written:
                self._commit("render", ())
            return out

    def _rerender(self, queue: record.Queue) -> None:
        """An edit's render: never raises, so the edit it follows stands."""
        try:
            self._render(queue)
        except (InvariantError, OSError) as exc:
            self.notes.append(f"plan page not rendered: {exc}")

    def _render(self, queue: record.Queue) -> PageRendered:
        page, why = record.plan_page(self.manifest, self._main_root)
        if page is None:
            return PageRendered(None, "none", False, reason=why)
        relpath = self._spelled(page)
        text = record.render_page(
            queue,
            source=self._spelled(self.path),
            needs=self._page_needs(page),
            is_item=self._item_shaped,
            sessions=self._open_plans(),
            on=self.today(),
        )
        found = PrivacyScanner.from_manifest(self.manifest).scan_text(text, path=Path(relpath))
        if found:
            named = ", ".join(f"line {f.line} {f.pattern} {f.redacted}" for f in found)
            raise record.PageRefused(
                f"the plan page {relpath} fails the privacy scan ({named}); nothing was "
                f"written. Change what the queue or the session plan says, then "
                f"'invariant queue render'"
            )
        existing = page.read_text(encoding="utf-8") if page.is_file() else None
        state = managed_state(existing, text, "sphinx")
        if state == "unmanaged":
            raise record.PageRefused(
                f"{relpath} exists and carries no invariant-managed marker, so it is a "
                f"hand-written page and is never overwritten; move it, and the plan page "
                f"is rendered there"
            )
        if state == "current":
            return PageRendered(page, state, False, relpath)
        page.parent.mkdir(parents=True, exist_ok=True)
        temporary = page.with_name(f".{page.name}.{os.getpid()}.tmp")
        temporary.write_text(text, encoding="utf-8")
        os.replace(temporary, page)
        return PageRendered(page, state, True, relpath)

    def _page_needs(self, page: Path) -> frozenset[str]:
        """The need ids the page may link: its docs project's, or none for a
        page in a data store, which no Sphinx project builds (ADR-035 D8)."""
        if record.in_data_store(self.manifest):
            return frozenset()
        return self.declared_needs(page.parent, needs_reader.types_of(self.manifest))

    def _spelled(self, path: Path) -> str:
        """``path`` from the checkout it is in: the main checkout, or the store."""
        bases = [self._main_root(Path(self.manifest.root)),
                 getattr(self.manifest, "store_root", None)]
        for base in bases:
            if base is None:
                continue
            try:
                return Path(path).resolve().relative_to(Path(base).resolve()).as_posix()
            except (ValueError, OSError):
                continue
        return Path(path).name

    @staticmethod
    def declared_needs(srcdir: Path, types: Iterable[needs_reader.NeedType]) -> frozenset[str]:
        """Every need id the docs project at ``srcdir`` declares: the ``:id:`` of
        each directive of a declared type, in each ``.rst`` file outside a
        hidden folder and ``_build``."""
        directives = {t.directive for t in types}
        found: set[str] = set()
        for folder, dirnames, filenames in os.walk(srcdir):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in _NOT_PAGES]
            for name in filenames:
                if not name.endswith(".rst"):
                    continue
                try:
                    text = (Path(folder) / name).read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                found.update(
                    d.options["id"] for d in rst_directives(text)
                    if d.name in directives and d.options.get("id")
                )
        return frozenset(found)

    def _open_plans(self) -> list[record.SessionPlan]:
        """Each live session's deliverables, read through an inert store."""
        try:
            live = SessionDomain(
                self.manifest, store=InertStore(Path(self.manifest.state_root))
            ).live()
        except (OSError, ValueError, ManifestError):
            return []
        return [record.SessionPlan(id=s.id, name=s.name or "", plan=tuple(s.plan or ()))
                for s in live]

    def _check_served(self, item: str) -> None:
        if not self._item_shaped(item):
            raise UsageError(
                f"an entry serves a work item, by its id; {item!r} is not one"
            )
        self._check_item(item)

    def _vet_words(self, words: str) -> str:
        """The user's own words, of as many lines as they typed (ADR-045 I26C)."""
        if "\0" in words:
            raise UsageError("a task's words are text; these hold a character that is none, so it "
                             "is not queued")
        return vet_text(self.manifest, words, noun="task's words", refused="it is not queued",
                        again="queue it again", bound=BRIEF_MAX)

    def _vet_brief(self, brief: str) -> str:
        return vet_line(
            self.manifest, brief, noun="queue brief",
            one_line="a queue brief is one line, the next session's first prompt. "
                     "Join it with ' · '.",
            refused="it is not queued", again="queue it again", bound=BRIEF_MAX,
        )

    def _check_item(self, ref: str) -> None:
        """A ``ref`` shaped like a work-item id must name an open item (D10)."""
        if not self._item_shaped(ref):
            return
        items = self.items
        item = items.get(ref)
        if item.status in items.machine(item.type).terminal:
            raise UsageError(
                f"{ref} is {item.status}, a closed state; only open work goes on "
                f"the queue"
            )

    def _item_shaped(self, ref: str, types: Iterable[str] = ITEM_TYPES) -> bool:
        prefix = re.escape(self.manifest.get("items.id_prefix") or "")
        named = "|".join(t.upper() for t in types)
        return re.fullmatch(rf"{prefix}(?:{named})_[A-Za-z0-9_.-]+", ref) is not None

    def _bug_shaped(self, ref: str) -> bool:
        """Whether ``ref`` names a bug, for one whose item the main checkout does not hold yet."""
        return self._item_shaped(ref, (BUG,))


def _refuse_held(queue: Queue, ref: str) -> None:
    """Refuse a ``ref`` an open entry already holds: one open entry per ref."""
    held = queue.holding(ref)
    if held is not None:
        raise UsageError(
            f"{ref} is already on the queue as {held.id} ({held.state}); "
            f"move it with 'invariant queue move {held.id} --to N'"
        )


def _refuse_same_words(queue: Queue, words: str) -> None:
    """Refuse the user's words where an open entry has the very same: nobody remembers for good
    whether an add from the app arrived, and a second tap would be a second task."""
    same = next((e for e in queue.entries
                 if e.brief == words and e.state in OPEN_STATES), None)
    if same is not None:
        raise UsageError(f"{same.id} is this task already, word for word ({same.state})")


def _nobody_signs(_record: SignedRecord) -> None:
    raise SigningRefused("no signer is known here")


def _checkpoints(count: int) -> str:
    return f"{count} checkpoint" + ("" if count == 1 else "s")


def _continuation(queue: Queue, session_id: str) -> Entry | None:
    """The queued or started continuation of session ``session_id``, if any."""
    return next((e for e in queue.entries if e.resumes == session_id
                 and e.state in OPEN_STATES), None)


def _moved_on(queue: Queue, asked: Entry) -> str | None:
    """Why ``asked`` is not the entry any more that a change of it was asked about, or
    ``None``: what a plan names of it, and that it still waits (ADR-045 I18B)."""
    now = next((e for e in queue.entries if e.id == asked.id), None)
    if now is None:
        return f"{asked.id} is not on the queue any more"
    if now.state != QUEUED:
        return f"{asked.id} is {now.state} by now, and only a queued entry switches its model"
    named = [(e.ref, e.brief, e.model, e.effort, e.joined, e.methodology, e.words)
             for e in (now, asked)]
    return None if named[0] == named[1] else f"{asked.id} changed while this was asked"


# The words for what an entry runs on. With no effort they are what they were before
# there was one: a signed plan holds them.


def _on(model: str | None, effort: str | None, route: str | None = None) -> str:
    """``on M``, ``on M with effort E``, ``with effort E and the route R``; nothing for none."""
    more = " and ".join(part for part in (f"effort {effort}" if effort else "",
                                          f"the route {route}" if route else "") if part)
    return " ".join(part for part in (f"on {model}" if model else "",
                                      f"with {more}" if more else "") if part)


def _pair(model: str | None, effort: str | None) -> str:
    return ", ".join(part for part in (model, f"effort {effort}" if effort else None) if part)


def _from_to(was: tuple[str | None, str | None], becomes: tuple[str | None, str | None]) -> str:
    """What an entry runs on now and then, the effort only where either has one."""
    both = was[1] or becomes[1]
    return " to ".join(
        (model or "the default model")
        + (f", {f'effort {effort}' if effort else 'the default effort'}" if both else "")
        for model, effort in (was, becomes))


def _brief_line(brief: str | None) -> list[str]:
    """A first prompt in what is shown before a yes: each of its lines is one there."""
    first, *more = (brief or "").splitlines() or [""]
    return [f"  brief: {first}", *(f"    {line}".rstrip() for line in more)] if brief else []


def _by_id(queue: Queue) -> dict[str, str]:
    """Each entry's id and its record, canonical, to tell what an edit changed."""
    return {e.id: json.dumps(e.to_dict(), sort_keys=True) for e in queue.entries}


def _changed(before: dict[str, str], queue: Queue) -> list[str]:
    """The ids an edit added, changed or removed, in id order."""
    now = _by_id(queue)
    ids = {i for i in before.keys() | now.keys() if before.get(i) != now.get(i)}
    return sorted(ids, key=lambda i: (len(i), i))


def _normal(text: str) -> str:
    return text.lower().replace("_", "-")


def _rank(item) -> tuple:
    fields = item.fields or {}
    return rank_key(item.id, fields.get("tier"), fields.get("priority"), bug=item.type == BUG)


def _is_session(added_by: str) -> bool:
    """Whether an adder is a session's id: not the user, the oracle or the mirror."""
    return added_by not in (USER, ORACLE, BACKLOG)
