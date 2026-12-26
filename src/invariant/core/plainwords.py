"""What in a text is not plain words (ADR-045 D19, I8).

A user decides from what a question says, so its words hold no command,
option, path, link, id, file name or commit: whoever reads them on a phone can
open none of these, and has not followed the work that made them ordinary.
:func:`technical` finds each, in the order it stands, and :func:`plain` says
that there is none. What a caller does with one is its own: ``core/questiondraft``
asks for it to be attached or said in words, and a line of tasks passes over a
label that is not plain (DEC_ADR_045_I5).

**Narrow, as the privacy patterns are.** A form that prose also uses is left
alone: "and/or", "yes/no/later", "24/7", "Next.js", "SHA-256", a name such as "example.org".
What is found wrongly costs its writer a rephrasing, what is found too often
costs the check its use.

Each form is an entry of :data:`FORMS`, tried in its order: where two would
take the same letters, the earlier one has them, so an address is one link and
not a link with a path in it. A pure function, so no pattern is named.

What a text goes by is here too (ADR-045 I26C): its first :func:`sentence`, :func:`short`
enough for a list. The oracle names a task with them, and the line's own command a task that
came as the user's words alone.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: The most letters what a task goes by has.
TITLE_LETTERS = 80

COMMAND = "command"
OPTION = "option"
PATH = "path"
LINK = "link"
ID = "id"
FILE = "file"
COMMIT = "commit"

#: The kinds that point at something its reader would have to open.
_REFERS = frozenset({PATH, LINK, ID, FILE})

#: Endings that make a word the name of a file. ``js`` is one after a small
#: letter alone: "Next.js" is a product, ``next.js`` a file.
_ENDINGS = (
    "py|pyi|ts|tsx|jsx|mjs|cjs|json|jsonl|yaml|yml|toml|ini|cfg|lock|md|rst|txt|log|csv|html?|"
    "css|svg|png|jpe?g|webp|gif|pdf|sh|zsh|swift|dart|kt|java|go|rs|rb|sql|xml|plist|zip|gz|diff|"
    "patch"
)
_FILE = rf"(?:\.?[A-Za-z0-9][\w-]*(?:\.[\w-]+)*\.(?:{_ENDINGS})|[a-z][\w-]*\.js)(?![\w-])"

#: What tells a path of plain names from words with a stroke between them: a
#: folder nobody says in a sentence, wherever it stands, or one of these at
#: its beginning. "yes/no/later" and "design/build/test" have neither.
_CODE_FOLDERS = "src|lib|bin|node_modules"
_FIRST_FOLDERS = f"{_CODE_FOLDERS}|docs|tests|scripts|etc|usr|var|tmp"
_NAME = r"[\w@-]+(?:\.[\w@-]+)*"
_NAMES = rf"(?:{_NAME}(?:/{_NAME})*/?)?"

#: What each program is told to do, so that its name alone stays a word.
_TOLD = {
    "git": (
        "add|commit|push|pull|merge|rebase|checkout|switch|branch|stash|reset|revert|fetch|clone|"
        "log|diff|status|tag|worktree|cherry-pick"),
    "gh": "pr|issue|api|run|repo|auth",
    "(?:npm|pnpm|yarn|npx)": "[a-z][a-z:-]+",
    "(?:uv|uvx|pip3?|brew|docker|cargo|flutter|dart)": (
        "run|install|add|sync|build|pub|test|tool|uninstall|upgrade|compose|exec|pull"),
    "invariant": (
        "ask|agents|assets|check|config|configure|docs|doctor|guidelines|hooks?|init|item|memory|"
        "oracle|override|pipeline|privacy|queue|rules|session|standdown|state|stats|step|store|"
        "sweep|uninstall"),
}
_COMMANDS = "|".join(rf"{program} (?:{told})" for program, told in _TOLD.items())

#: Endings of a name on the network. Such a name alone is said as a word is.
_NETS = "com|org|net|de|eu|io|ai|dev|app|co|uk|at|ch"

FORMS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (COMMAND, re.compile(r"(`+)[^`\n]+\1")),
    (LINK, re.compile(r"\b(?:[a-z][a-z0-9+.-]*://|www\.|mailto:)"
                      r"[^\s<>\"')\]]*[^\s<>\"')\].,;:!?]")),
    (COMMAND, re.compile(rf"(?<![\w./-])(?:{_COMMANDS})(?![\w-])")),
    # From a root, a drive, the home folder, here or a hidden folder; only where
    # a word begins, so that "5 €/month" and "he / she" are none.
    (PATH, re.compile(r"(?<![^\s\"'(\[„“:=])(?:~|\.{1,2}|\.[A-Za-z][\w-]*|[A-Za-z]:)?/"
                      r"[\w.@~-]+(?:/[\w.@~-]+)*/?(?<!\.)")),
    (PATH, re.compile(rf"(?<!\w)[A-Za-z]:(?:\\{_NAME})+")),
    # To a file, by its ending.
    (PATH, re.compile(rf"(?<![\w./-])(?:[\w@.-]+/)+{_FILE}")),
    (PATH, re.compile(rf"(?<![\w./-])(?:[\w@.-]+/)*(?:{_CODE_FOLDERS})/{_NAMES}")),
    (PATH, re.compile(rf"(?<![\w./-])(?:{_FIRST_FOLDERS})/{_NAMES}")),
    (OPTION, re.compile(r"(?<![\w-])--[A-Za-z][\w-]*")),
    (OPTION, re.compile(r"(?<!\S)-[A-Za-z](?=\s|$)")),
    (FILE, re.compile(rf"(?<![\w./-]){_FILE}")),
    (ID, re.compile(r"\b[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\b")),
    (ID, re.compile(r"\b[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)+\b")),
    (ID, re.compile(r"\b(?:ADR|BUG|DEC|IDEA|REQ|TASK)-\d+\b")),
    (ID, re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")),
    (ID, re.compile(rf"\b(?![\w.-]+\.(?:{_NETS})\b)[a-z]{{3,}}"
                    r"(?:\.[a-z]+[_-][a-z_-]+|(?:\.[a-z]{3,}){2,})\b")),
    (COMMIT, re.compile(r"\b(?=[0-9a-f]*\d)(?=[0-9a-f]*[a-f])[0-9a-f]{7,40}\b")),
)


@dataclass(frozen=True)
class Technical:
    """One place in a text that is not plain words (``patterns.rst#domain.value-object``)."""

    kind: str
    text: str
    start: int

    @property
    def refers(self) -> bool:
        """Whether it points at something that could be attached in its place."""
        return self.kind in _REFERS


def technical(text: str) -> tuple[Technical, ...]:
    """Every command, option, path, link, id, file name and commit in ``text``,
    in the order they stand; each letter belongs to one at most."""
    taken: list[tuple[int, int]] = []
    found: list[Technical] = []
    for kind, form in FORMS:
        for match in form.finditer(text):
            start, end = match.span()
            if any(start < other_end and other_start < end for other_start, other_end in taken):
                continue
            taken.append((start, end))
            found.append(Technical(kind, match.group(0), start))
    return tuple(sorted(found, key=lambda one: one.start))


def plain(text: str) -> bool:
    """Whether ``text`` is plain words throughout."""
    return not technical(text)


#: What an entry of a list begins with: "1. ", "2) ", "- ".
_LIST_MARK = re.compile(r"\A(?:\d{1,3}[.)]|[-*+•–])\s+")


def sentence(text: str | None) -> str:
    """A text's first sentence, without its full stop and without the mark of a list."""
    line = _LIST_MARK.sub("", (text or "").strip()).partition("\n")[0]
    found = re.match(r".*?[.!?](?=\s|$)", line)
    return (found.group(0) if found else line).removesuffix(".").strip()


def short(text: str, most: int = TITLE_LETTERS) -> str:
    """``text`` on one line, of at most ``most`` letters, cut between two words."""
    text = " ".join(text.split())
    if len(text) <= most:
        return text
    cut = text[:most - 1]
    if text[most - 1] != " " and " " in cut:
        cut = cut[:cut.rindex(" ")]
    return cut.rstrip() + "…"
