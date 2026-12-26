"""The library: every project's documents, read, searched and compared (ADR-045
I21 to I23), with the user's notes on them and the tasks behind them (I24B).

Every address takes the project's key as ``project`` in its query, since a key
is a folder's path, and ``draft``, a task's conversation, where that task's
documents are meant and not the landed ones:

- ``/documents/book?project=``
- ``/documents/page?project=`` with ``page``, or ``need``, and a ``place`` on it
- ``/documents/part?project=&page=&part=&edition=``: 409 when the documents are
  another edition by now, and the page is asked for again
- ``/documents/picture?project=&name=``: a file
- ``/documents/search?words=``, in all projects, in one, or on one ``page``
- ``/documents/view?project=&need=``, with ``group`` for one of its groups
- ``/documents/tasks?project=&page=`` and ``/notes?project=&page=``: of a page that has landed

Every time is in seconds since 1970. Nothing here is markup: a page is a tree
of nodes, and its text is somebody else's.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from .core import Feature, Route
from .sessions import Sent
from .shared import Detail, Opens

#: The most letters of a note's words, and of the sentence it is about.
WORDS_MOST = 2000
QUOTE_MOST = 300


@dataclass(frozen=True)
class Fresh:
    """A page that is not as it was at the last look: what changed on it, in a
    few words, and when, or null."""

    project: str
    name: str
    tint: int
    page: str
    title: str
    what: str
    when: float | None


@dataclass(frozen=True)
class Book:
    """One project's documents: how many pages, what they are and what changed
    lately, or null. ``why`` says why they cannot be read, else null."""

    project: str
    name: str
    tint: int
    title: str
    pages: int
    says: str
    lately: str | None
    why: str | None


@dataclass(frozen=True)
class Books:
    """The library's first screen.

    ``searching`` stands in the search field, or says why nothing can be
    searched where ``searchable`` is false. ``more`` says how many pages more
    are new, or null.
    """

    asked: str
    searching: str
    searchable: bool
    fresh: tuple[Fresh, ...]
    more: str | None
    books: tuple[Book, ...]


@dataclass(frozen=True)
class Leaf:
    """A page in its book: how deep it lies, 0 for the front, and the caption it
    stands under, or null. ``loose``: no table of contents names it."""

    page: str
    title: str
    depth: int
    part: str | None
    loose: bool


@dataclass(frozen=True)
class BookPages:
    """Every page of one project's documents, in reading order."""

    project: str
    name: str
    tint: int
    title: str
    leaves: tuple[Leaf, ...]


@dataclass(frozen=True)
class NodeRead:
    """One thing on a page: a text, or what it holds, never both.

    ``kind`` is one of the reader's kinds and ``has`` what that kind may have,
    all of it text. A kind that is not known is shown by its text.
    """

    kind: str
    text: str | None
    has: Mapping[str, str]
    nodes: tuple[NodeRead, ...]


@dataclass(frozen=True)
class BlockChange:
    """A change in a block of a draft.

    ``at`` leads to the node: the number of a node in the block, then of one in
    that; empty for the block itself. ``gone`` stands for what the draft took
    away: ``node`` is it, and it is shown before the node ``at`` leads to, or
    after the last where there is none.
    """

    at: tuple[int, ...]
    kind: Literal["new", "changed", "gone"]
    node: NodeRead | None


@dataclass(frozen=True)
class BlockRead:
    """One block of a page. ``place`` is what it can be reached by and
    ``section`` the place of the section it stands in, each or null."""

    mark: str
    place: str | None
    section: str | None
    node: NodeRead
    changes: tuple[BlockChange, ...]


@dataclass(frozen=True)
class NeedLink:
    """A need another leads to: its title, and the page it is on, or null where
    these documents do not hold it."""

    id: str
    title: str
    page: str | None


@dataclass(frozen=True)
class NeedLinks:
    """The needs one leads to by one kind of link, whose name is in words."""

    name: str
    to: tuple[NeedLink, ...]


@dataclass(frozen=True)
class NeedRead:
    """What is said above a need's text: the word the project calls it by, its
    title, how it stands, or null, its own fields and where it leads."""

    id: str
    word: str
    title: str
    status: str | None
    fields: tuple[Detail, ...]
    links: tuple[NeedLinks, ...]


@dataclass(frozen=True)
class PartRead:
    """A run of a page's blocks, ``number`` counted from 0.

    ``needs`` are the heads of the needs drawn in it, by id, those that are
    gone too. ``ending`` is what a draft took away after the page's last block.
    """

    number: int
    blocks: tuple[BlockRead, ...]
    needs: Mapping[str, NeedRead]
    ending: tuple[NodeRead, ...]


@dataclass(frozen=True)
class Entry:
    """A line of a page's own table of contents; ``part`` is where it leads."""

    title: str
    depth: int
    place: str | None
    part: int


@dataclass(frozen=True)
class Draft:
    """A task that changes this page. ``why`` says why its draft cannot be shown,
    or not the newest, else null; ``showing`` that this answer is the draft."""

    session: str
    task: str
    says: str
    why: str | None
    showing: bool


@dataclass(frozen=True)
class PageRead:
    """A page's head and one part of it: the one the place asked for is in, else
    the first.

    ``over`` is the project and the part of the book, ``line`` how the page
    stands and when it changed. ``edition`` is to be sent with every further
    part. ``older`` says why this is not the newest, ``missing`` that something
    cannot be shown; ``view`` is the need whose drawing belongs to the page.
    Each of these is null where there is nothing to say.
    """

    project: str
    name: str
    tint: int
    page: str
    over: str
    title: str
    line: str
    asked: str
    edition: str
    contents: tuple[Entry, ...]
    before: Leaf | None
    after: Leaf | None
    parts: int
    shown: PartRead
    older: str | None
    missing: str | None
    view: str | None
    draft: Draft | None


@dataclass(frozen=True)
class Looked:
    """A page was open and in front for a while, in this edition."""

    project: str
    page: str
    edition: str


@dataclass(frozen=True)
class Piece:
    """A run of a page's own words, found or around what was found."""

    text: str
    found: bool


@dataclass(frozen=True)
class Hit:
    """A page with what was typed, by its best place: the need or the section it
    is in, each or null. ``named``: it is what was typed, by its name."""

    page: str
    title: str
    heading: str
    need: str | None
    place: str | None
    places: int
    named: bool
    pieces: tuple[Piece, ...]


@dataclass(frozen=True)
class HitRow:
    """A row of what was found: one page, or a book with several, which opens in
    place. ``says`` counts its places."""

    project: str
    name: str
    tint: int
    title: str
    says: str
    hits: tuple[Hit, ...]


@dataclass(frozen=True)
class Hits:
    """What was found, in one sentence and in rows. ``why`` says why nothing
    could be searched, else null."""

    says: str
    rows: tuple[HitRow, ...]
    why: str | None


@dataclass(frozen=True)
class ViewSubject:
    """The need a view is about."""

    id: str
    title: str
    shape: Literal["component", "decision", "requirement", "screen", "box"]
    page: str
    place: str


@dataclass(frozen=True)
class ViewGroup:
    """Parts that are described in one place; ``tint`` is 1 to 3."""

    id: str
    title: str
    tint: int


@dataclass(frozen=True)
class ViewPart:
    """One part, its sentence, how heavy it is, the parts next to it, and whether it
    has a box in the drawing or stands in the list alone."""

    id: str
    title: str
    shape: Literal["component", "decision", "requirement", "screen", "box"]
    group: str
    says: str
    weight: int
    page: str
    place: str
    near: tuple[str, ...]
    drawn: bool


@dataclass(frozen=True)
class Folded:
    """A group shown as one box, since all the parts are too many to draw."""

    group: str
    count: int
    says: str


@dataclass(frozen=True)
class View:
    """What a need is linked with, to be drawn and to be listed.

    ``groups`` are all of them; ``parts`` those to be listed, each with whether it is
    ``drawn`` too, and ``folded`` the groups to be opened instead. ``more`` says
    how many are drawn where not all are, or null.
    """

    question: Literal["what-a-decision-changes", "what-shaped-a-part"]
    title: str
    says: str
    subject: ViewSubject
    groups: tuple[ViewGroup, ...]
    parts: tuple[ViewPart, ...]
    folded: tuple[Folded, ...]
    more: str | None


# -- the user's notes on a page ----------------------------------------------------------


@dataclass(frozen=True)
class NoteItem:
    """The item of the backlog a note became, or that covers it."""

    id: str
    title: str


@dataclass(frozen=True)
class Note:
    """A note of the user's on a section, and what became of it.

    ``place`` is where it stands now, null where its section is gone. ``says`` is how it
    stands, whole. ``may`` is what can be done with it, and ``opens`` the task its sentence
    speaks of, on the line, or null. ``open``: something may still happen to it by itself.
    """

    id: str
    place: str | None
    heading: str
    quote: str
    words: str
    at: float
    says: str
    tone: Literal["plain", "warn"]
    may: tuple[Literal["change", "take_back", "try"], ...]
    opens: Opens | None
    item: NoteItem | None
    open: bool


@dataclass(frozen=True)
class NoteAgent:
    """An agent that can be written to from this page now, by its task's title."""

    session: str
    title: str


@dataclass(frozen=True)
class Told:
    """What was sent to an agent from this page, and what became of it. What it said is
    kept by nobody once it was typed."""

    place: str | None
    heading: str
    sent: Sent


@dataclass(frozen=True)
class Notes:
    """The notes on one page, in the order they are shown, and what a new one becomes.

    ``asked`` is the page's first line as they have it: what they ask of the user, or that
    nothing is asked.
    ``becomes`` stands under the field; where it is null no note can be kept, and
    ``why_not`` says why. ``most`` and ``most_quoted`` are letters. ``agents`` are those a
    note can go to instead, the one that changes this page first; where there is none,
    ``why_no_agent`` says why, or is null where nobody is at work.
    """

    asked: str
    becomes: str | None
    why_not: str | None
    most: int
    most_quoted: int
    notes: tuple[Note, ...]
    agents: tuple[NoteAgent, ...]
    why_no_agent: str | None
    told: tuple[Told, ...]


@dataclass(frozen=True)
class NoteSent:
    """A note to keep. ``once`` is made when the sheet opens, so sending it again is the
    same note. ``need`` is the need it stands on, or null."""

    once: str
    project: str
    page: str
    need: str | None
    place: str | None
    heading: str
    quote: str
    words: str


@dataclass(frozen=True)
class NoteChanged:
    """What is done with a note: other words, taken back, or tried again. ``words`` is there
    for ``change`` alone."""

    id: str
    do: Literal["change", "take_back", "try"]
    words: str | None

    def __post_init__(self) -> None:
        if (self.do == "change") == (self.words is None):
            raise ValueError("words are there for a change, and for nothing else")


@dataclass(frozen=True)
class NoteKept:
    """What came of it. ``refused`` says why nothing was kept, and ``marks`` are the words that
    caused it, as they were typed; else ``note`` is it, or null once it was taken back."""

    note: Note | None
    refused: str | None
    marks: tuple[str, ...]


@dataclass(frozen=True)
class NoteTold:
    """A note for the agent of one task. It is one message and none of the backlog's.
    ``once`` is as in ``NoteSent``."""

    once: str
    session: str
    project: str
    page: str
    place: str | None
    heading: str
    quote: str
    words: str


@dataclass(frozen=True)
class NoteUntold:
    """Taking a message back, while it has not gone out; ``id`` is the sending's."""

    id: str


# -- the tasks a page is the design of -----------------------------------------------------


@dataclass(frozen=True)
class TaskBehind:
    """A task whose design is on this page. ``says`` is how it stands, and ``opens`` shows it
    on its line."""

    key: str
    title: str
    says: str
    opens: Opens


@dataclass(frozen=True)
class TasksBehind:
    """The tasks behind a page, what is open first. ``more`` says how many there are
    beyond the first ``shown``, or is null."""

    tasks: tuple[TaskBehind, ...]
    shown: int
    more: str | None


GET_BOOKS = Route("GET", "/documents", answer=Books)
GET_BOOK = Route("GET", "/documents/book", answer=BookPages)
GET_PAGE = Route("GET", "/documents/page", answer=PageRead)
GET_PART = Route("GET", "/documents/part", answer=PartRead)
GET_PICTURE = Route("GET", "/documents/picture", answer=bytes)
GET_SEARCH = Route("GET", "/documents/search", answer=Hits)
GET_VIEW = Route("GET", "/documents/view", answer=View)
POST_LOOKED = Route("POST", "/documents/looked", request=Looked)
GET_TASKS = Route("GET", "/documents/tasks", answer=TasksBehind)
GET_NOTES = Route("GET", "/notes", answer=Notes)
POST_NOTE = Route("POST", "/notes", answer=NoteKept, request=NoteSent)
POST_NOTE_CHANGE = Route("POST", "/notes/change", answer=NoteKept, request=NoteChanged)
POST_NOTE_TELL = Route("POST", "/notes/tell", answer=Sent, request=NoteTold)
POST_NOTE_UNTELL = Route("POST", "/notes/untell", answer=Sent, request=NoteUntold)

FEATURE = Feature("documents", "oracle-documents", (
    GET_BOOKS, GET_BOOK, GET_PAGE, GET_PART, GET_PICTURE, GET_SEARCH, GET_VIEW, POST_LOOKED,
    GET_TASKS, GET_NOTES, POST_NOTE, POST_NOTE_CHANGE, POST_NOTE_TELL, POST_NOTE_UNTELL))
