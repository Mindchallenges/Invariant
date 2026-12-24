"""What an agent's file says of a question, and when that is whole (ADR-045
D19, I8).

An agent that needs a decision writes a question down, and its user decides
from that alone, on a phone, without having followed the work. So it holds
everything needed to decide, and :func:`lacking` names all it does not hold at
once: each part is an entry of :data:`PARTS` with its own test and what would
do (``patterns.rst#domain.specification``), and a new part is a new entry.

A :class:`Draft` is what was written, right or wrong, with what it attaches
already read. :func:`build` makes the record of it (``core/questions``), whole
or, where a project wants it shown with a mark, with what it lacks left empty
and named. A reply that adds to a question is held to the same tests, with the
question around it (:func:`lacking_reply`).

What becomes of a question once it is filed is not decided here, and this
module reads no file: whoever does hands the bytes to :func:`loaded`.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import PurePosixPath
from typing import Any

from . import pictures
from .errors import UsageError
from .plainwords import COMMAND, COMMIT, ID, LINK, OPTION, Technical, technical
from .questions import (
    Asker,
    Attached,
    Choice,
    OpenAnswer,
    Question,
    Recommendation,
    fingerprint,
)


class NotAQuestion(UsageError):
    """The file holds no questions at all, so there are no parts to name."""


# -- what the file says ------------------------------------------------------------------

PICTURE = "picture"
TEXT = "text"
PAGE = "page"

#: The most a question may carry, and as much again its answers (D22).
MOST_FILES = 10
MOST_BYTES = 40_000_000
MOST_TEXT = 200_000


@dataclass(frozen=True)
class Wanted:
    """An attachment as the file names it, before it is read. ``number``
    counts from one, among all that are listed."""

    number: int
    name: str
    caption: str
    file: str | None
    page: str | None
    section: str | None

    @property
    def source(self) -> str | None:
        """What is read: the file, or the page where no file is named."""
        return self.file or self.page


@dataclass(frozen=True)
class Loaded:
    """An attachment read and told by its content, or ``problem``: why not."""

    want: Wanted
    kind: str = ""
    type: str = ""
    data: bytes = field(default=b"", repr=False)
    size: int = 0
    width: int | None = None
    height: int | None = None
    problem: str = ""
    #: The SHA-256 of what is kept.
    file: str = ""


@dataclass(frozen=True)
class Draft:
    """A question as its writer left it, with what it attaches read."""

    raw: Mapping[str, Any]
    loaded: tuple[Loaded, ...] = ()

    def attachment(self, name: Any) -> Loaded | None:
        return next((one for one in self.loaded if name and one.want.name == name), None)


def entries(document: Any) -> tuple[Mapping[str, Any], ...]:
    """The questions a file holds, each as written; :class:`NotAQuestion`
    for a file of another shape."""
    listed = document.get("questions") if isinstance(document, Mapping) else None
    if (not isinstance(listed, list) or not listed or set(document) != {"questions"}
            or not all(isinstance(one, Mapping) and one for one in listed)):
        raise NotAQuestion(
            "The file holds no questions: it begins with `questions:` and lists each one "
            "under it, with question, about, why_now, choices and recommends.")
    return tuple(listed)


def wanted(raw: Mapping[str, Any]) -> tuple[Wanted, ...]:
    """What ``raw`` attaches, for whoever reads the files. An entry of another
    shape is passed over here and named by :func:`lacking`."""
    listed = raw.get("attached")
    if not isinstance(listed, (list, tuple)):
        return ()
    return tuple(
        Wanted(number, _words(one.get("name")), _words(one.get("caption")),
               _words(one.get("file")) or None, _words(one.get("page")) or None,
               _words(one.get("section")) or None)
        for number, one in enumerate(listed, start=1) if isinstance(one, Mapping))


def unread(want: Wanted, problem: str) -> Loaded:
    """``want``, which could not be read, and why."""
    return Loaded(want, problem=f"cannot be read: {problem}")


#: What a text begins with that would draw something: it is attached as a picture.
_DRAWS = re.compile(rb"(?:\s|<\?xml[^>]*\?>|<!--.*?-->)*<(?:!doctype\s+(?:html|svg)|html|svg)\b",
                    re.IGNORECASE | re.DOTALL)


def loaded(want: Wanted, data: bytes) -> Loaded:
    """``want`` with what ``data`` is by its content (D22): a picture, a text,
    or neither. The name it has says nothing."""
    if not data:
        return Loaded(want, problem="it is empty")
    if pictures.type_of(data) is not None and want.page is None:
        try:
            seen = pictures.look(data)
        except pictures.PictureRefused as exc:
            return Loaded(want, problem=str(exc))
        return Loaded(want, PICTURE, seen.kind, seen.data, len(seen.data), seen.width,
                      seen.height, file=fingerprint(seen.data))
    if data.startswith(b"%PDF"):
        return Loaded(want, problem="it is a PDF; attach the page that matters as a picture")
    if _DRAWS.match(data.removeprefix(b"\xef\xbb\xbf")[:4096]):
        return Loaded(want, problem="it is a drawing or a web page; attach it as a picture")
    if len(data) > MOST_TEXT:
        return Loaded(want, problem="it is too long; attach the part that matters")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = "\0"
    if "\0" in text:
        return Loaded(want, problem="it is neither a picture nor a text (PNG, JPEG, WebP, or "
                                    "plain text)")
    return Loaded(want, PAGE if want.page else TEXT, TEXT, data, len(data),
                  file=fingerprint(data))


# -- what a whole question holds ----------------------------------------------------------


@dataclass(frozen=True)
class Lack:
    """A part that is missing or wrong, and what would do. ``bars`` says that
    the question cannot even be shown with a mark."""

    part: str
    says: str
    would_do: str
    bars: bool = False

    def to_dict(self) -> dict[str, str]:
        return {"part": self.part, "says": self.says, "would_do": self.would_do}


@dataclass(frozen=True)
class _Fault:
    """What a test found: the part's own advice stands unless it gives better."""

    says: str
    would_do: str = ""
    bars: bool = False


@dataclass(frozen=True)
class Part:
    """A named part of a whole question (``patterns.rst#domain.specification``)."""

    name: str
    would_do: str
    test: Callable[[Draft], Iterable[_Fault]]


def _words(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _is_choices(draft: Draft) -> bool:
    return draft.raw.get("choices") is not None


def _is_open(draft: Draft) -> bool:
    return draft.raw.get("open") is not None


def _text(draft: Draft, value: Any, label: str = "", *, bars: bool = False) -> Iterator[_Fault]:
    """What is wrong with a part that is words: there are none, it is not
    text, or they are not plain."""
    lead = f"{label} " if label else ""
    if value is None or (isinstance(value, str) and not value.strip()):
        yield _Fault(f"{lead}is empty", bars=bars)
    elif not isinstance(value, str):
        yield _Fault(f"{lead}is not text", "Write it as words, in quotes where it is a number "
                                           "or yes and no.", bars=bars)
    else:
        for found in technical(value):
            yield _Fault(f"{lead}holds the {found.kind} {found.text}", _in_words(draft, found))


def _in_words(draft: Draft, found: Technical) -> str:
    """What would do in place of ``found``."""
    held = _named_by(draft, found.text) if found.refers else None
    if held is not None:
        return f"It is attached, so say it by its caption: “{held.want.caption}”."
    if found.kind == LINK:
        return ("Attach the page behind it as pictures or a text, and say it by its caption; "
                "a link is no attachment.")
    if found.kind in (COMMAND, OPTION):
        return "Say what it does in words."
    if found.kind in (ID, COMMIT):
        return "Say what it is in words, or attach what holds it and say that by its caption."
    return "Say it in words, or attach it and say it by its caption."


def _named_by(draft: Draft, text: str) -> Loaded | None:
    """The attachment a reference in a text means, by the name of its file or
    page."""
    path = PurePosixPath(text)
    return next((one for one in draft.loaded if one.want.source and one.want.caption and (
        PurePosixPath(one.want.source).name == path.name
        or (one.want.page and PurePosixPath(one.want.page).name == path.stem))), None)


def _others(value: Mapping[str, Any], known: Sequence[str], label: str) -> Iterator[_Fault]:
    for key in value:
        if key not in known:
            yield _Fault(f"{label}{key!r} is no part of it", f"It holds {', '.join(known)}.")


def _question(draft: Draft) -> Iterator[_Fault]:
    value = draft.raw.get("question")
    yield from _text(draft, value, bars=True)
    if "\n" in _words(value):
        yield _Fault("has more than one line")


def _choices(draft: Draft) -> Iterator[_Fault]:
    listed = draft.raw.get("choices")
    if listed is None:
        if not _is_open(draft):
            yield _Fault("there are neither choices nor an open question")
        return
    if not isinstance(listed, (list, tuple)):
        yield _Fault("is not a list", bars=True)
        return
    if len(listed) < 2:
        yield _Fault("there is only one" if listed else "there is none")
    for number, one in enumerate(listed, start=1):
        yield from _choice(draft, number, one)
    yield from _alike(listed)


def _choice(draft: Draft, number: int, one: Any) -> Iterator[_Fault]:
    label = f"choice {number}: "
    if not isinstance(one, Mapping):
        yield _Fault(f"choice {number} is not a title with what it leads to", bars=True)
        return
    yield from _text(draft, one.get("title"), f"{label}title", bars=True)
    yield from _text(draft, one.get("leads_to"), f"{label}leads_to")
    shown = one.get("picture")
    if shown is not None:
        held = draft.attachment(shown)
        if held is None:
            yield _Fault(f"{label}its picture {shown!r} is not attached",
                         "List it under attached with the same name.")
        elif held.kind and held.kind != PICTURE:
            yield _Fault(f"{label}{shown!r} is not a picture",
                         "Name a picture, or leave it under attached alone.")
    if not isinstance(one.get("signature", False), bool):
        yield _Fault(f"{label}signature is not yes or no", "Write true or false.")
    yield from _others(one, ("title", "leads_to", "picture", "signature"), label)


def _alike(listed: Sequence[Any]) -> Iterator[_Fault]:
    """Two choices with one title, or that lead to the same, are one choice."""
    seen: dict[tuple[str, str], int] = {}
    told: set[tuple[int, int]] = set()
    for number, one in enumerate(listed, start=1):
        for key in ("title", "leads_to"):
            says = " ".join(re.findall(r"\w+", _words(
                one.get(key) if isinstance(one, Mapping) else None).casefold()))
            first = seen.setdefault((key, says), number) if says else number
            if first != number and (first, number) not in told:
                told.add((first, number))
                yield _Fault(f"choices {first} and {number} say the same",
                             "Leave one out, or say what is different.")


def _open(draft: Draft) -> Iterator[_Fault]:
    value = draft.raw.get("open")
    if value is None:
        return
    if _is_choices(draft):
        yield _Fault("there are both choices and an open question", "Keep one of the two.")
    if not isinstance(value, Mapping):
        yield _Fault("is not helps with an example")
        return
    yield from _text(draft, value.get("helps"), "helps")
    yield from _text(draft, value.get("example"), "example")
    yield from _others(value, ("helps", "example"), "")


def _recommends(draft: Draft) -> Iterator[_Fault]:
    value = draft.raw.get("recommends")
    if value is None:
        yield _Fault("is missing")
        return
    if not isinstance(value, Mapping):
        yield _Fault("is not a choice with why")
        return
    if _is_open(draft) and not _is_choices(draft):
        if value.get("choice") is not None:
            yield _Fault("'choice' belongs to a question with choices",
                         "Give answer: the answer you propose.")
        yield from _text(draft, value.get("answer"), "answer")
    else:
        if value.get("answer") is not None:
            yield _Fault("'answer' belongs to an open question", "Give choice: its number.")
        number, listed = value.get("choice"), draft.raw.get("choices")
        if not isinstance(number, int) or isinstance(number, bool):
            yield _Fault("names no choice")
        elif isinstance(listed, (list, tuple)) and not 1 <= number <= len(listed):
            yield _Fault(f"there is no choice {number}")
    yield from _text(draft, value.get("why"), "why")
    yield from _others(value, ("choice", "answer", "why"), "")


def _many(draft: Draft) -> Iterator[_Fault]:
    if not isinstance(draft.raw.get("many", False), bool):
        yield _Fault("is not yes or no")


_LANGUAGE = re.compile(r"[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*")


def _language(draft: Draft) -> Iterator[_Fault]:
    value = draft.raw.get("language", "en")
    if not isinstance(value, str) or not _LANGUAGE.fullmatch(value):
        yield _Fault("is not a language")


def _attached(draft: Draft) -> Iterator[_Fault]:
    listed = draft.raw.get("attached")
    if listed is None:
        return
    if not isinstance(listed, (list, tuple)):
        yield _Fault("is not a list")
        return
    if len(listed) > MOST_FILES:
        yield _Fault(f"there are {len(listed)}, and a question takes ten",
                     "Leave out what the answer does not need.", bars=True)
    if sum(one.size for one in draft.loaded) > MOST_BYTES:
        yield _Fault("it is too much together: a question takes 40 MB",
                     "Attach smaller pictures.", bars=True)
    names: set[str] = set()
    held = {one.want.number: one for one in draft.loaded}
    for number, one in enumerate(listed, start=1):
        if not isinstance(one, Mapping):
            yield _Fault(f"attachment {number} is not a name with a file and a caption")
            continue
        yield from _attachment(draft, f"attachment {number}: ", one, held.get(number))
        name = _words(one.get("name"))
        if name and name in names:
            yield _Fault(f"attachment {number}: {name!r} is the name of two",
                         "Give each a name of its own.")
        names.add(name)


def _attachment(draft: Draft, label: str, one: Mapping[str, Any],
                held: Loaded | None) -> Iterator[_Fault]:
    if not _words(one.get("name")):
        yield _Fault(f"{label}name is empty", "Give it a short name of its own.")
    yield from _text(draft, one.get("caption"), f"{label}caption")
    for key in ("file", "page", "section"):
        if one.get(key) is not None and not isinstance(one[key], str):
            yield _Fault(f"{label}{key} is not text")
    sources = [key for key in ("file", "page") if one.get(key) is not None]
    if len(sources) != 1:
        named = "both a file and a page" if sources else "neither a file nor a page"
        yield _Fault(f"{label}it names {named}", "Name one of the two.")
    if one.get("section") is not None and "page" not in sources:
        yield _Fault(f"{label}a section belongs to a page", "Leave the section out.")
    if held is not None and held.problem and len(sources) == 1:
        yield _Fault(f"{label}{held.problem}",
                     "Attach a picture (PNG, JPEG, WebP), a text, or a page of the documents.")
    yield from _others(one, ("name", "file", "page", "section", "caption"), label)


def _other_keys(draft: Draft) -> Iterator[_Fault]:
    known = [part.name for part in PARTS[:-1]]
    for key in draft.raw:
        if key not in known:
            yield _Fault(f"{key!r} is no part of a question", f"It holds {', '.join(known)}.")


#: Every part of a whole question, in the order they are read.
PARTS: tuple[Part, ...] = (
    Part("question", "Ask it in one sentence, on one line.", _question),
    Part("about", "Say what this is about, for somebody who has not followed the work.",
         lambda draft: _text(draft, draft.raw.get("about"))),
    Part("why_now", "Say why it is asked now, and what stands still without the answer.",
         lambda draft: _text(draft, draft.raw.get("why_now"))),
    Part("choices", "Give two or more, each with a title and leads_to: what follows from it. "
                    "Where only the user can word the answer, give open instead.", _choices),
    Part("open", "Give helps, what kind of answer helps, and an example of one.", _open),
    Part("recommends", "Give the choice you recommend by its number, or for an open question the "
                       "answer you propose, and why.", _recommends),
    Part("many", "Write true where several choices may be taken, else leave it out.", _many),
    Part("language", "Write the short form of the language the question is in, in quotes: "
                     "\"en\", \"de\".", _language),
    Part("attached", "List each picture, text and page the question speaks of, with a name, a "
                     "file or a page, and a caption.", _attached),
    Part("other keys", "", _other_keys),
)


def lacking(draft: Draft) -> tuple[Lack, ...]:
    """Everything that is missing or wrong in ``draft``, all at once, in the
    order of the parts; nothing for a whole question."""
    return tuple(
        Lack(part.name, fault.says, fault.would_do or part.would_do, fault.bars)
        for part in PARTS for fault in part.test(draft))


# -- from a draft to the record, and back -----------------------------------------------------


def build(draft: Draft, *, id: str, asker: Asker, filed: float, batch: str = "",
          place: str = "", lacks: Iterable[Lack] = ()) -> Question:
    """The record of ``draft``. What it lacks is left empty, so that a
    question shown with a mark claims nothing its writer did not say."""
    raw = draft.raw
    return Question(
        id=id, project=asker.project, project_name=asker.project_name, session=asker.session,
        session_name=asker.session_name, host=asker.host, batch=batch, place=place, filed=filed,
        question=" ".join(_words(raw.get("question")).split()), about=_words(raw.get("about")),
        why_now=_words(raw.get("why_now")), choices=_built_choices(draft),
        open=_built_open(raw.get("open")), recommends=_built_recommendation(draft),
        many=raw.get("many") is True,
        language=raw.get("language", "en") if not list(_language(draft)) else "en",
        attached=tuple(_built_attachment(one) for one in draft.loaded if one.file),
        lacks=tuple(lack.to_dict() for lack in lacks))


def _built_choices(draft: Draft) -> tuple[Choice, ...]:
    listed = draft.raw.get("choices")
    if not isinstance(listed, (list, tuple)):
        return ()
    made = []
    for one in listed:
        shown = draft.attachment(one.get("picture"))
        made.append(Choice(
            _words(one.get("title")), _words(one.get("leads_to")),
            shown.file if shown is not None and shown.kind == PICTURE else None,
            one.get("signature") is True))
    return tuple(made)


def _built_open(value: Any) -> OpenAnswer | None:
    if not isinstance(value, Mapping):
        return None
    return OpenAnswer(_words(value.get("helps")), _words(value.get("example")))


def _built_recommendation(draft: Draft) -> Recommendation | None:
    value, listed = draft.raw.get("recommends"), draft.raw.get("choices")
    if not isinstance(value, Mapping):
        return None
    number, answer = value.get("choice"), _words(value.get("answer")) or None
    if (not isinstance(number, int) or isinstance(number, bool)
            or not isinstance(listed, (list, tuple)) or not 1 <= number <= len(listed)):
        number = None
    if number is None and answer is None:
        return None
    return Recommendation(_words(value.get("why")), number, None if number else answer)


def _built_attachment(one: Loaded) -> Attached:
    return Attached(one.want.name, one.kind, one.want.caption, one.file, one.type, one.size,
                    one.width, one.height, one.want.page, one.want.section)


def files_of(draft: Draft) -> dict[str, tuple[str, bytes]]:
    """The bytes to keep, by their SHA-256, each with its type."""
    return {one.file: (one.type, one.data) for one in draft.loaded if one.file and one.data}


def draft_of(question: Question) -> Draft:
    """``question`` as a draft again, so that what a reply adds to it is
    judged by the same tests, with the rest of it around."""
    names = {one.file: one.name for one in question.attached}
    raw: dict[str, Any] = {
        "question": question.question, "about": question.about, "why_now": question.why_now,
        "many": question.many, "language": question.language,
        "attached": [{key: value for key, value in (
            ("name", one.name), ("caption", one.caption), ("section", one.section),
            ("page", one.page) if one.page else ("file", one.name)) if value is not None}
            for one in question.attached]}
    if question.choices or question.open is None:
        raw["choices"] = [
            {"title": one.title, "leads_to": one.leads_to, "signature": one.signature,
             **({"picture": names[one.picture]} if one.picture in names else {})}
            for one in question.choices]
    if question.open is not None:
        raw["open"] = {"helps": question.open.helps, "example": question.open.example}
    if question.recommends is not None:
        raw["recommends"] = {key: value for key, value in (
            ("choice", question.recommends.choice), ("answer", question.recommends.answer),
            ("why", question.recommends.why)) if value is not None}
    held = tuple(
        Loaded(want, one.kind, one.type, size=one.size, width=one.width, height=one.height,
               file=one.file)
        for want, one in zip(wanted(raw), question.attached, strict=True))
    return Draft(raw, held)


def added(question: Question, more: Mapping[str, Any], held: Sequence[Loaded]) -> Draft:
    """``question`` with the choices and the attachments of ``more`` after its
    own. Nothing of the question is replaced: a reply takes nothing away (D18).
    ``held`` is what ``more`` attaches, numbered among its own."""
    draft = draft_of(question)
    raw = dict(draft.raw)
    for key in ("choices", "attached"):
        extra = more.get(key)
        if extra is not None:
            raw[key] = [*raw.get(key, ()), *(extra if isinstance(extra, (list, tuple))
                                             else (extra,))]
    before = len(question.attached)
    return Draft(raw, (*draft.loaded, *(
        replace(one, want=replace(one.want, number=one.want.number + before)) for one in held)))


def lacking_words(part: str, words: Any, would_do: str) -> tuple[Lack, ...]:
    """What is wrong with words an agent writes beside a question, such as why
    it takes one back."""
    return tuple(Lack(part, fault.says, fault.would_do or would_do)
                 for fault in _text(Draft({}), words))


def lacking_reply(question: Question, more: Mapping[str, Any],
                  held: Sequence[Loaded]) -> tuple[Lack, ...]:
    """Everything wrong with a reply to what the user asked back: its words,
    and what it adds to the question. What the question lacked before is not
    the reply's."""
    merged = added(question, more, held)
    before = lacking(draft_of(question))
    words = [Lack("words", fault.says, fault.would_do or "Answer what the user asked.")
             for fault in (*_text(merged, more.get("words")),
                           *_others(more, ("words", "choices", "attached"), ""))]
    return (*words, *(lack for lack in lacking(merged) if lack not in before))
