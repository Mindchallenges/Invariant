"""A page's HTML as a tree of known kinds, never markup (ADR-045 D10, I20).

The text of a page is written by agents and by other people's tools, and it is
shown on the origin that can sign. So nothing of the markup is passed on: the
parser says what it met, and a :class:`Node` is made of it only where this
module has a word for it. :data:`KINDS` are all the kinds there are and
:data:`HAS` all a kind may have; both are closed, and a test walks every node
of a page built to attack and holds it to them.

What an element becomes is decided once, when it opens:

- one with a kind of its own is a node (:data:`_KIND_OF`, and a class where
  Sphinx says it with one: a need, a note, a diagram, a footnote);
- one that only groups gives its children to whatever holds it, and so does one
  nobody knows, which is counted by its name in :attr:`Body.unknown`;
- one that may run, load or take input goes with all it holds
  (:data:`_GONE`), and is counted by what it is in :attr:`Body.dropped`.

**The tree is regular**, so that the app can draw it without asking twice: a
node says a ``text`` or holds ``nodes``, never both; a list holds items, a
table rows, a row cells; a section, a need, a note, a quote and a footnote hold
blocks only; what stands in a line holds nothing that is a block.

**No page can break it.** There is no recursion over the markup: open elements
are a list of at most :data:`MAX_OPEN`, and nodes nest at most
:data:`MAX_DEPTH` deep; what lies deeper keeps its text and loses its nesting.
So whoever walks the finished tree may recurse. Unclosed and misnested tags are
read much as a browser reads them, and the worst they do is to move a text.

The tree is a Composite (``patterns.rst#gof.composite``) made by a Builder
(``patterns.rst#gof.builder``), :class:`_Builder`, which the standard library's
parser drives. What a link or a picture leads to it asks of a :class:`Links`.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
from types import MappingProxyType
from typing import Any, Protocol

#: How deep nodes nest, and how many elements are open at once. The deepest
#: page of this repository has 8 levels; browsers stop at 512 open.
MAX_DEPTH = 40
MAX_OPEN = 400
#: The longest name of a place, and the most columns or rows a cell spans.
MAX_PLACE = 200
MAX_SPAN = 100

#: The kinds that stand in a line of text.
INLINE = frozenset({"text", "strong", "emphasis", "literal", "superscript", "subscript", "link",
                    "image", "break"})
#: Every kind there is.
KINDS = INLINE | {
    "section", "heading", "paragraph", "list", "item", "terms", "term", "meaning",
    "table", "row", "cell", "code", "quote", "note", "need", "diagram", "rule", "footnote",
}
#: What each kind may have beside its text and its nodes. Every kind may have
#: ``places``: the names it can be reached by, a space between two.
HAS: Mapping[str, frozenset[str]] = {
    **{kind: frozenset({"places"}) for kind in KINDS},
    "heading": frozenset({"places", "level"}),
    # ``title``: the paragraph is the title of what it opens (a note, a table,
    # a listing) or a heading that is no section's.
    "paragraph": frozenset({"places", "title"}),
    "list": frozenset({"places", "ordered", "start", "numbering"}),
    "cell": frozenset({"places", "head", "columns", "rows"}),
    "code": frozenset({"places", "language"}),
    "note": frozenset({"places", "tone"}),
    "link": frozenset({"places", "leads", "page", "place", "need", "address"}),
    # No ``image`` is a picture that is not shown; the text is what it shows.
    "image": frozenset({"places", "image"}),
    "need": frozenset({"places", "need"}),
    # ``image`` is the drawing made of it for a light page, ``dark`` for a dark
    # one, and ``undrawn`` why there is none, of :data:`UNDRAWN`.
    "diagram": frozenset({"places", "language", "image", "dark", "undrawn"}),
}
#: Why a drawing the build should have made is not there, as the driver says it.
UNDRAWN = ("no-program", "mistake", "too-long", "too-many")
#: What a link's ``leads`` says.
LEADS = ("page", "need", "outside", "nowhere")

#: Elements that go with all they hold, by what they are counted as.
_GONE = {
    **dict.fromkeys(("script", "object", "embed", "applet", "noscript", "template",
                     "portal", "slot"), "program"),
    **dict.fromkeys(("style", "link", "meta", "base", "head", "title"), "style"),
    **dict.fromkeys(("iframe", "frame", "frameset", "noframes"), "frame"),
    **dict.fromkeys(("form", "input", "button", "select", "option", "optgroup", "textarea",
                     "datalist", "output", "dialog", "fieldset", "meter", "progress"), "form"),
    **dict.fromkeys(("svg", "math", "canvas"), "drawing"),
    **dict.fromkeys(("audio", "video", "source", "track", "map", "area", "param"), "media"),
}
#: The words :attr:`Body.dropped` counts by: those, a picture that is not
#: shown, and a link to an address that is not taken.
DROPPED = (*sorted(set(_GONE.values())), "picture", "address")

#: Elements with nothing inside and no end.
_VOID = frozenset({"area", "base", "br", "col", "embed", "frame", "hr", "img", "input", "link",
                   "meta", "param", "source", "track", "wbr"})

_HEADINGS = {f"h{level}": str(level) for level in range(1, 7)}
_KIND_OF = {
    **dict.fromkeys(_HEADINGS, "heading"),
    **dict.fromkeys(("p", "caption", "figcaption", "summary"), "paragraph"),
    **dict.fromkeys(("ul", "ol", "menu", "dir"), "list"),
    **dict.fromkeys(("strong", "b"), "strong"),
    **dict.fromkeys(("em", "i", "cite", "dfn", "var"), "emphasis"),
    **dict.fromkeys(("code", "tt", "kbd", "samp"), "literal"),
    **dict.fromkeys(("pre", "listing", "xmp", "plaintext"), "code"),
    **dict.fromkeys(("td", "th"), "cell"),
    "section": "section", "sup": "superscript", "sub": "subscript", "li": "item", "dl": "terms", "dt": "term", "dd": "meaning",
    "table": "table", "tr": "row", "blockquote": "quote", "a": "link",
}
#: Kinds that mean nothing outside the one that holds them.
_INSIDE = {"item": "list", "row": "table", "cell": "row", "term": "terms", "meaning": "terms",
           "section": "section"}
#: Elements known to say nothing of their own, so they are not counted.
_GROUPS = frozenset({
    "abbr", "address", "article", "aside", "bdi", "bdo", "big", "body", "center", "col",
    "colgroup", "data", "del", "details", "div", "figure", "font", "footer", "header", "hgroup",
    "html", "ins", "label", "legend", "main", "mark", "nav", "picture", "q", "s", "search",
    "small", "span", "strike", "tbody", "tfoot", "thead", "time", "u", "wbr",
})

#: Classes by which Sphinx says what an element is.
_TITLES = frozenset({"admonition-title", "topic-title", "sidebar-title", "rubric",
                     "code-block-caption"})
_QUIET = frozenset({"headerlink", "linenos"})
_TONES = ("attention", "caution", "danger", "error", "hint", "important", "note", "seealso",
          "tip", "warning")
_NUMBERINGS = ("loweralpha", "upperalpha", "lowerroman", "upperroman")

#: An element that opens ends an open one of these, not looking past the second.
_ENDS = {
    "li": (("li",), ("ul", "ol", "menu", "dir")),
    **dict.fromkeys(("dt", "dd"), (("dt", "dd"), ("dl",))),
    "tr": (("tr",), ("table",)),
    **dict.fromkeys(("td", "th"), (("td", "th"), ("tr", "table"))),
    **dict.fromkeys(("tbody", "thead", "tfoot"), (("tbody", "thead", "tfoot"), ("table",))),
}
#: A block that opens ends the paragraph it stands in.
_BLOCKS = frozenset({
    "address", "article", "aside", "blockquote", "center", "details", "dir", "div", "dl",
    "figcaption", "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "li",
    "main", "menu", "nav", "ol", "p", "pre", "section", "summary", "table", "ul", "dt", "dd",
})
#: What a tag inside a cell does not reach past.
_CELLS = ("td", "th", "caption")
_TABLE = frozenset({"table", "tbody", "thead", "tfoot", "tr", "td", "th", "caption"})

_BLOCK_HOLDERS = frozenset({"section", "need", "note", "quote", "footnote"})
_EITHER = frozenset({"item", "cell", "meaning"})
_VERBATIM = frozenset({"code", "diagram"})
_HOLDS = {"list": ("item",), "table": ("row",), "row": ("cell",), "terms": ("term", "meaning")}

#: Characters that say nothing, or that turn the order of a line round so that
#: it reads as another: all controls but the white ones, and the overrides.
_UNSAID = dict.fromkeys(
    [c for c in range(32) if c not in (9, 10, 12, 13)] + [*range(0x7F, 0xA0)]
    + [*range(0x202A, 0x202F), *range(0x2066, 0x206A)] + [*range(0xD800, 0xE000)])
_WHITE = str.maketrans("\t\n\r\f", "    ")

_NONE: Mapping[str, str] = MappingProxyType({})


@dataclass(frozen=True)
class Node:
    """One thing on a page: what it is, and a text or what it holds."""

    kind: str
    text: str | None = None
    has: Mapping[str, str] = _NONE
    nodes: tuple[Node, ...] = ()

    @property
    def places(self) -> tuple[str, ...]:
        return tuple(self.has.get("places", "").split())

    def walk(self) -> Iterator[Node]:
        """This node and every one in it, in reading order."""
        waiting = [self]
        while waiting:
            node = waiting.pop()
            yield node
            waiting.extend(reversed(node.nodes))

    def words(self) -> str:
        """All it says, one space between two parts that stand apart."""
        said = []
        for node in self.walk():
            if node.kind not in INLINE or node.kind == "break":
                said.append(" ")
            said.append(node.text or "")
        return " ".join("".join(said).split())

    def to_plain(self) -> dict[str, Any]:
        """As JSON holds it. It recurses: the tree is :data:`MAX_DEPTH` deep."""
        return {"kind": self.kind, "text": self.text, "has": dict(self.has),
                "nodes": [node.to_plain() for node in self.nodes]}

    @classmethod
    def from_plain(cls, raw: Mapping[str, Any]) -> Node:
        return cls(raw["kind"], raw["text"], raw["has"],
                   tuple(cls.from_plain(node) for node in raw["nodes"]))


@dataclass(frozen=True)
class Body:
    """A page's tree, with what was left out of it."""

    #: A section with no name, which holds the page.
    tree: Node
    #: How often each word of :data:`DROPPED` was left out.
    dropped: Mapping[str, int]
    #: Elements nobody knows, by name; their text stayed.
    unknown: Mapping[str, int]


class Links(Protocol):
    """What the markup's addresses mean, which only the whole build knows. It names
    no pattern: it is the one question the tree asks outward, with one answerer
    (``addresses.PageLinks``), and neither translates nor varies anything."""

    def leads(self, address: str) -> Mapping[str, str]:
        """A link's ``leads`` and where to, of :data:`HAS`'s words."""

    def picture(self, address: str) -> str | None:
        """The name a picture is kept under, ``None`` for one not shown."""

    def is_need(self, place: str) -> bool:
        """Whether a table with this id draws a need."""


@dataclass
class _Frame:
    """A node while it is open."""

    kind: str
    has: dict[str, str] = field(default_factory=dict)
    held: list[Node | str] = field(default_factory=list)
    places: list[str] = field(default_factory=list)
    #: Places met between two blocks: they name the next one.
    ahead: list[str] = field(default_factory=list)


@dataclass
class _Open:
    """An open element, and the node it is, if it is one."""

    name: str
    frame: _Frame | None = None
    #: A line of a line block, which ends in a break.
    line: bool = False


@dataclass
class _Skipped:
    """An element that goes, while it is open. ``inside`` is what was opened in
    it, so that an end tag of its own is told from one that ends what is
    around it: a page cannot hide what follows by leaving it open."""

    name: str
    inside: Counter[str] = field(default_factory=Counter)


def _attributes(pairs: Iterable[tuple[str, str | None]]) -> dict[str, str]:
    """The first of each name, as a browser takes it."""
    found: dict[str, str] = {}
    for name, value in pairs:
        found.setdefault(name, value or "")
    return found


def _number(text: str, least: int, most: int) -> str | None:
    text = text.strip()
    if not (text.isascii() and text.isdigit() and len(text) < 10):
        return None
    return str(int(text)) if least <= int(text) <= most else None


def language_of(classes: Iterable[str]) -> str | None:
    """The language Sphinx names in a listing's ``highlight-…`` class."""
    for word in classes:
        name = word.removeprefix("highlight-")
        if (name not in (word, "", "default", "none", "text") and len(name) <= 30
                and name.isascii() and name.replace("+", "").replace("-", "").isalnum()):
            return name.lower()
    return None


class _Builder(HTMLParser):
    def __init__(self, links: Links) -> None:
        super().__init__(convert_charrefs=True)
        self._links = links
        self._root = _Frame("section")
        self._frames = [self._root]
        self._open: list[_Open] = []
        self._skipped: _Skipped | None = None
        self._places: set[str] = set()
        self._language: list[tuple[int, str]] = []
        self.dropped: Counter[str] = Counter()
        self.unknown: Counter[str] = Counter()

    # -- what the parser says --------------------------------------------------

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if self._skipped is not None:
            if tag not in _VOID:
                self._skipped.inside[tag] += 1
            return
        if tag == "input" and _attributes(attrs).get("type", "").strip().lower() == "checkbox":
            # A task's box, which nobody can tick here: it is a mark in the text.
            ticked = any(name == "checked" for name, _ in attrs)
            self._frames[-1].held.append("\u2611 " if ticked else "\u2610 ")
            return
        if tag in _GONE:
            self.dropped[_GONE[tag]] += 1
            self._skip(tag)
            return
        has = _attributes(attrs)
        classes = has.get("class", "").split()
        if self._is_quiet(tag, classes):
            self._skip(tag)
            return
        self._end_implied(tag)
        frame = self._frame_of(tag, has, classes)
        if frame is None and tag not in _GROUPS and tag not in _KIND_OF \
                and tag not in ("br", "hr", "img"):
            self.unknown[tag[:30]] += 1
        if frame is not None:
            self._frames.append(frame)
        # The box sphinx-needs puts around a need is called anew in every build.
        if "need_container" not in classes:
            self._name(has.get("id", ""))
        if tag in _VOID:
            self._void(tag, has)
        elif frame is not None or len(self._open) < MAX_OPEN:
            if (language := language_of(classes)) is not None:
                self._language.append((len(self._open), language))
            self._open.append(_Open(tag, frame, tag == "div" and "line" in classes))

    def handle_endtag(self, tag: str) -> None:
        gone = self._skipped
        if gone is not None:
            if gone.inside[tag] > 0:
                gone.inside[tag] -= 1
                return
            if tag == gone.name:
                self._skipped = None
                return
            if self._found(tag) is None:
                return
            self._skipped = None
        at = self._found(tag)
        if at is not None:
            self._close(at)

    def handle_data(self, data: str) -> None:
        if self._skipped is None:
            self._frames[-1].held.append(data.translate(_UNSAID))

    # -- elements --------------------------------------------------------------

    def _skip(self, tag: str) -> None:
        if tag not in _VOID:
            self._skipped = _Skipped(tag)

    def _is_quiet(self, tag: str, classes: Sequence[str]) -> bool:
        """What Sphinx adds for its own page: the sign that links a heading, the
        numbers beside a listing, and a need's head, which the app draws from
        the need itself."""
        if not _QUIET.isdisjoint(classes):
            return True
        return (self._frames[-1].kind == "need" and tag in ("tr", "td", "th")
                and "need" in classes and "content" not in classes)

    def _frame_of(self, tag: str, has: Mapping[str, str], classes: Sequence[str]) -> _Frame | None:
        holder = self._frames[-1].kind
        if len(self._frames) > MAX_DEPTH or holder in _VERBATIM or tag in _VOID:
            return None
        if tag == "table" and "need" in classes and self._links.is_need(has.get("id", "")):
            return _Frame("need", {"need": has["id"]})
        if "mermaid" in classes and tag in ("pre", "div"):
            return _Frame("diagram", {"language": "mermaid"})
        if "plantuml" in classes and tag in ("p", "div"):
            why = has.get("data-undrawn", "")
            return _Frame("diagram", {"language": "plantuml",
                                      **({"undrawn": why} if why in UNDRAWN else {})})
        if tag in ("div", "aside"):
            return self._frame_of_class(classes)
        kind = _KIND_OF.get(tag)
        if kind is None or _INSIDE.get(kind, holder) != holder:
            return None
        # An anchor without an address only names a place, and a listing with
        # numbers beside it is laid out as a table.
        if (tag == "a" and "href" not in has) or "highlighttable" in classes:
            return None
        return _Frame(kind, self._has(tag, kind, has, classes))

    def _frame_of_class(self, classes: Sequence[str]) -> _Frame | None:
        if "admonition" in classes or "topic" in classes or "sidebar" in classes:
            return _Frame("note", {"tone": next((w for w in classes if w in _TONES), "note")})
        if "footnote" in classes or "citation" in classes:
            return _Frame("footnote")
        if not _TITLES.isdisjoint(classes):
            return _Frame("paragraph", {"title": "yes"})
        if "line-block" in classes:
            return _Frame("paragraph")
        # Before docutils 0.17 a section was a div with that class.
        if "section" in classes and self._frames[-1].kind == "section":
            return _Frame("section")
        return None

    def _has(self, tag: str, kind: str, has: Mapping[str, str],
             classes: Sequence[str]) -> dict[str, str]:
        found: dict[str, str | None] = {}
        if kind == "heading":
            found["level"] = _HEADINGS[tag]
        elif kind == "paragraph":
            titled = tag != "p" or not _TITLES.isdisjoint(classes)
            found["title"] = "yes" if titled else None
        elif tag == "ol":
            found["ordered"] = "yes"
            found["start"] = _number(has.get("start", ""), 0, 1_000_000)
            found["numbering"] = next((w for w in classes if w in _NUMBERINGS), None)
        elif kind == "cell":
            found["head"] = "yes" if tag == "th" else None
            found["columns"] = _number(has.get("colspan", ""), 2, MAX_SPAN)
            found["rows"] = _number(has.get("rowspan", ""), 2, MAX_SPAN)
        elif kind == "code":
            found["language"] = self._language[-1][1] if self._language else None
        elif kind == "link":
            found.update(self._links.leads(has["href"]))
            if found["leads"] == "nowhere":
                self.dropped["address"] += 1
        return {name: value for name, value in found.items() if value is not None}

    def _void(self, tag: str, has: Mapping[str, str]) -> None:
        frame = self._frames[-1]
        if tag == "br":
            frame.held.append("\n" if frame.kind in _VERBATIM else Node("break"))
        elif tag == "hr" and frame.kind in _BLOCK_HOLDERS:
            frame.held.append(Node("rule"))
        elif tag == "img":
            self._picture(frame, has)

    def _picture(self, frame: _Frame, has: Mapping[str, str]) -> None:
        name = self._links.picture(has.get("src", ""))
        said = has.get("alt", "").translate(_UNSAID)
        if name is None:
            self.dropped["picture"] += 1
        shown = {} if name is None else {"image": name}
        if frame.kind == "diagram":
            # A drawing made during the build: its source is the picture's text,
            # and said once where there is one for a dark page too.
            if "dark" in has.get("class", "").split():
                frame.has.update({"dark": name} if name else {})
            else:
                frame.has.update(shown)
                frame.held.append(said)
        elif frame.kind == "code":
            frame.held.append(said)
        else:
            frame.held.append(Node("image", " ".join(said.split()) or None, shown))

    def _name(self, place: str) -> None:
        """Keep a place under the node it names: the open one, or in a holder of
        blocks the next to come."""
        if (not place or len(place) > MAX_PLACE or place in self._places
                or not place.isprintable() or " " in place):
            return
        self._places.add(place)
        frame = self._frames[-1]
        opened = not frame.held and not frame.ahead and not frame.places
        named = frame is not self._root and (frame.kind not in _BLOCK_HOLDERS or opened)
        (frame.places if named else frame.ahead).append(place)

    # -- ends ------------------------------------------------------------------

    def _found(self, tag: str) -> int | None:
        """Where the open ``tag`` is that an end tag means, if there is one."""
        past = ("table",) if tag in _TABLE else _CELLS
        for at in range(len(self._open) - 1, -1, -1):
            name = self._open[at].name
            if name == tag:
                return at
            if name in past:
                return None
        return None

    def _end_implied(self, tag: str) -> None:
        if tag in _BLOCKS or tag in _TABLE:
            self._end_open(("p",), (*_CELLS, "table"))
        if tag in _ENDS:
            self._end_open(*_ENDS[tag])
        if tag == "a":
            self._end_open(("a",), _CELLS)

    def _end_open(self, names: Sequence[str], past: Sequence[str]) -> None:
        for at in range(len(self._open) - 1, -1, -1):
            if self._open[at].name in names:
                self._close(at)
                return
            if self._open[at].name in past:
                return

    def _close(self, at: int) -> None:
        while len(self._open) > at:
            element = self._open.pop()
            if self._language and self._language[-1][0] == len(self._open):
                self._language.pop()
            if element.frame is not None:
                self._finish()
            if element.line and self._frames[-1].kind not in _BLOCK_HOLDERS:
                self._frames[-1].held.append(Node("break"))

    def _finish(self) -> None:
        frame = self._frames.pop()
        holder = self._frames[-1]
        places = frame.places + frame.ahead
        nodes = _made(frame)
        if not nodes:
            holder.ahead += places
            return
        if holder.ahead and holder.kind in _BLOCK_HOLDERS:
            places, holder.ahead = holder.ahead + places, []
        holder.held.append(_placed(nodes[0], places))
        holder.held += nodes[1:]

    def body(self) -> Body:
        """The finished tree; the parser is done with after it."""
        self.close()
        self._skipped = None
        self._close(0)
        root = self._root
        tree = Node("section", nodes=_blocks(root.held))
        if root.ahead and tree.nodes:
            last = _placed(tree.nodes[-1], root.ahead)
            tree = Node("section", nodes=(*tree.nodes[:-1], last))
        return Body(tree, dict(self.dropped), dict(self.unknown))


# -- a finished frame ----------------------------------------------------------


def _placed(node: Node, places: Sequence[str]) -> Node:
    if not places:
        return node
    return replace(node, has={**node.has, "places": " ".join((*places, *node.places))})


def _said(kind: str, has: Mapping[str, str], nodes: tuple[Node, ...]) -> Node:
    """The node, with its text as its own where a text is all it holds."""
    if len(nodes) == 1 and nodes[0].kind == "text":
        return Node(kind, nodes[0].text, has)
    return Node(kind, None, has, nodes)


def _made(frame: _Frame) -> list[Node]:
    """What a frame leaves: a node, nothing where it is empty, or what it held
    where it stood in a line and held a block."""
    kind = frame.kind
    if kind in _VERBATIM:
        text = "".join(part for part in frame.held if isinstance(part, str)).strip("\n")
        return [Node(kind, text, frame.has)] if text.strip() or "image" in frame.has else []
    if kind in _HOLDS:
        nodes = _only(kind, frame.held)
        return [Node(kind, None, frame.has, nodes)] if nodes else []
    if kind in _BLOCK_HOLDERS:
        nodes = _blocks(frame.held)
        # A need says its title even when it has no text of its own.
        return [Node(kind, None, frame.has, nodes)] if nodes or kind == "need" else []
    in_line = _in_line(frame.held)
    if kind in _EITHER:
        if all(node.kind in INLINE for node in in_line):
            return [_said(kind, frame.has, _trimmed(in_line))]
        return [_loose(kind, frame.has, _blocks(frame.held))]
    if not all(node.kind in INLINE for node in in_line):
        if "title" in frame.has:
            # A figure's caption holds a paragraph of its own.
            return [replace(node, has={**node.has, **frame.has}) if node.kind == "paragraph"
                    else node for node in in_line]
        return in_line
    if kind in ("paragraph", "heading", "term"):
        in_line = _trimmed(in_line)
    return [_said(kind, frame.has, tuple(in_line))] if in_line else []


def _loose(kind: str, has: Mapping[str, str], blocks: tuple[Node, ...]) -> Node:
    """An item or a cell. The one plain paragraph Sphinx puts in most of them
    says nothing more than its text does."""
    if len(blocks) == 1 and blocks[0].kind == "paragraph" and "title" not in blocks[0].has:
        only = blocks[0]
        return _placed(Node(kind, only.text, has, only.nodes), only.places)
    return Node(kind, None, has, blocks)


def _in_line(held: Sequence[Node | str]) -> list[Node]:
    """What was held, each run of text as one node with single spaces."""
    nodes: list[Node] = []
    run: list[str] = []

    def end() -> None:
        text = "".join(run).translate(_WHITE)
        run.clear()
        if text:
            words = " ".join(part for part in text.split(" ") if part)
            before = " " if text[0] == " " else ""
            after = " " if text[-1] == " " and words else ""
            nodes.append(Node("text", f"{before}{words}{after}"))

    for part in held:
        if isinstance(part, str):
            run.append(part)
        else:
            end()
            nodes.append(part)
    end()
    return nodes


def _is_space(node: Node) -> bool:
    return node.kind == "break" or (node.kind == "text" and not (node.text or "").strip(" "))


def _trimmed(nodes: Sequence[Node]) -> tuple[Node, ...]:
    """A line without the space and the breaks at its ends."""
    first, last = 0, len(nodes)
    while first < last and _is_space(nodes[first]):
        first += 1
    while last > first and _is_space(nodes[last - 1]):
        last -= 1
    kept = list(nodes[first:last])
    if kept and kept[0].kind == "text":
        kept[0] = Node("text", (kept[0].text or "").lstrip(" "))
    if kept and kept[-1].kind == "text":
        kept[-1] = Node("text", (kept[-1].text or "").rstrip(" "))
    return tuple(kept)


def _blocks(held: Sequence[Node | str]) -> tuple[Node, ...]:
    """What was held, as blocks only: a line that stands loose is a paragraph."""
    blocks: list[Node] = []
    line: list[Node] = []

    def end() -> None:
        if words := _trimmed(line):
            blocks.append(_said("paragraph", _NONE, words))
        line.clear()

    for node in _in_line(held):
        if node.kind in INLINE:
            line.append(node)
        else:
            end()
            blocks.append(node)
    end()
    return tuple(blocks)


def _only(kind: str, held: Sequence[Node | str]) -> tuple[Node, ...]:
    """What a list, a table, a row or terms hold: only what belongs in one.
    Anything else that says something is put into one of them; a table's title
    stays before its rows."""
    fits = _HOLDS[kind]
    nodes: list[Node] = []
    for block in _blocks(held):
        if block.kind in fits or (kind == "table" and block.has.get("title") == "yes"):
            nodes.append(block)
        elif kind == "table":
            nodes.append(Node("row", nodes=(_loose("cell", _NONE, (block,)),)))
        else:
            nodes.append(_loose(fits[-1], _NONE, (block,)))
    return tuple(nodes)


def read(markup: str, links: Links) -> Body:
    """``markup`` as a tree of :data:`KINDS`, and what was left out of it."""
    builder = _Builder(links)
    builder.feed(markup)
    return builder.body()
