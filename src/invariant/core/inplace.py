"""One key of a YAML text put or taken out, every other line as it was.

ADR-045 I17. A configuration is a file people write by hand: its comments say
why a value stands, and its diff is what a reviewer reads. So a change is made
in the text: what goes is cut out, what comes is written in its place, and
every other comment, blank line and line end stays, CRLF among them (BUG_148).

**Where a value stands is asked of the YAML reader,** never guessed from the
look of a line: the reader knows that a line beginning with ``#`` inside a long
text is no comment, which a pattern over lines does not (BUG_148's second
symptom).

**It must read back as exactly what was meant.** The text is read again after
each change and compared with the settings the change should leave, by type too.
What cannot be edited so is refused (:class:`NotInPlace`), with the reason in
one plain sentence: a mapping written on one line, a value other places use,
a key written twice.

The caller reads and writes the file **without translating line ends**
(``newline=""``, or bytes): ``Path.read_text`` turns CRLF into LF before
anything here sees it. Pure functions, so no pattern is named.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import yaml

from .errors import ManifestError

_AT_THE_MAC = "Change it at the Mac."
_ONE_LINE = f"It is written on one line together with others. {_AT_THE_MAC}"
_SHARED = f"The same words are used in more than one place in the file. {_AT_THE_MAC}"
_TWICE = f"It is written twice in the file. {_AT_THE_MAC}"
_OWN_VALUE = f"What it belongs to holds a value of its own in the file. {_AT_THE_MAC}"
_ODD = f"It is written in a way that is not changed from here. {_AT_THE_MAC}"
_NOT_READ = f"The file cannot be read. {_AT_THE_MAC}"
_NO_SETTINGS = f"The file does not hold settings. {_AT_THE_MAC}"
_NOT_BACK = f"The change would not read back as what was meant. {_AT_THE_MAC}"
_NOT_WRITTEN = "This value cannot be written into a file."


class NotInPlace(ManifestError):
    """The text cannot be changed so; the reason is one plain sentence."""


@dataclass(frozen=True)
class Put:
    """Set the key at ``keys`` to ``value``, making the blocks around it.

    A key is one step of the way, so a check's name with a dot in it is one. A
    list and a mapping are changed by what differs in them; the rest of their
    lines stay.
    """

    keys: tuple[str, ...]
    value: Any


@dataclass(frozen=True)
class TakeOut:
    """Take the key at ``keys`` out, with the comment directly above it. The
    block around it stays, empty if this was its last."""

    keys: tuple[str, ...]


def edited(text: str, changes: Iterable[Put | TakeOut]) -> str:
    """``text`` with each change made, in order, or :class:`NotInPlace`."""
    for change in changes:
        text = _put(text, change.keys, _apart(change.value)) if isinstance(
            change, Put) else _take_out(text, change.keys)
    return text


# -- the values --------------------------------------------------------------------------

#: No value: the key is not there.
_ABSENT = object()


def _apart(value: Any) -> Any:
    """``value`` with nothing shared inside: two names of one block, which YAML
    reads as one object, are two, so a change of one is a change of one."""
    if isinstance(value, Mapping):
        return {key: _apart(part) for key, part in value.items()}
    if isinstance(value, (list, tuple)):
        return [_apart(part) for part in value]
    return value


def _same(one: Any, other: Any) -> bool:
    """Equal, and of one type all the way down: ``1`` is not ``true``."""
    if type(one) is not type(other):
        return False
    if isinstance(one, dict):
        return ({(type(k), k) for k in one} == {(type(k), k) for k in other}
                and all(_same(part, other[key]) for key, part in one.items()))
    if isinstance(one, list):
        return len(one) == len(other) and all(map(_same, one, other))
    return one == other


def _at(data: Any, keys: Sequence[str]) -> Any:
    for key in keys:
        if not isinstance(data, dict) or key not in data:
            return _ABSENT
        data = data[key]
    return data


# -- the text as the reader sees it ------------------------------------------------------


class _Loader(yaml.SafeLoader):
    """The safe reader, which also remembers what is used in two places. An
    alias stays a node where it is written; composed as usual it would be the
    node it stands for, with that one's place in the text."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.named: dict[int, str] = {}
        self.used: set[str] = set()

    def compose_node(self, parent, index):
        event = self.peek_event()
        if isinstance(event, yaml.AliasEvent):
            self.get_event()
            self.used.add(event.anchor)
            return yaml.ScalarNode("alias", event.anchor, event.start_mark, event.end_mark, "*")
        node = super().compose_node(parent, index)
        if event.anchor is not None:
            self.named[id(node)] = event.anchor
        return node


@dataclass(frozen=True)
class _Doc:
    """A text, its settings, and where each stands."""

    text: str
    data: dict
    root: yaml.MappingNode | None
    loader: _Loader

    def shared(self, node: yaml.Node) -> bool:
        """Is this node, or one inside it, used in another place?"""
        if self.loader.named.get(id(node)) in self.loader.used:
            return True
        return any(self.shared(part) for part in _parts(node))


def _read(text: str) -> _Doc:
    try:
        data = yaml.safe_load(text)
        loader = _Loader(text)
        try:
            root = loader.get_single_node()
        finally:
            loader.dispose()
    except yaml.YAMLError as exc:
        raise NotInPlace(_NOT_READ) from exc
    if data is None:
        return _Doc(text, {}, None, loader)
    if not isinstance(data, dict):
        raise NotInPlace(_NO_SETTINGS)
    return _Doc(text, _apart(data), root, loader)


def _parts(node: yaml.Node) -> list[yaml.Node]:
    if isinstance(node, yaml.MappingNode):
        return [part for pair in node.value for part in pair]
    return list(node.value) if isinstance(node, yaml.SequenceNode) else []


def _is_block(node: yaml.Node) -> bool:
    return isinstance(node, yaml.CollectionNode) and not node.flow_style


def _pair(doc: _Doc, node: yaml.MappingNode, key: str,
          data: Any) -> tuple[yaml.Node, yaml.Node] | None:
    """The key and value written for ``key`` in ``node``, ``None`` for none."""
    found = [pair for pair in node.value
             if isinstance(pair[0], yaml.ScalarNode) and pair[0].value == key]
    if len(found) > 1:
        raise NotInPlace(_TWICE)
    if not found and isinstance(data, dict) and key in data:
        return None  # merged in from a block written elsewhere
    return found[0] if found else None


# -- places in a text ----------------------------------------------------------------------


def _start(text: str, at: int) -> int:
    """Where the line of ``at`` begins."""
    return text.rfind("\n", 0, at) + 1


def _end(text: str, at: int) -> int:
    """Where the line of ``at`` ends, before its line end."""
    end = text.find("\n", at)
    if end < 0:
        return len(text)
    return end - 1 if end > at and text[end - 1] == "\r" else end


def _next(text: str, at: int) -> int:
    """Where the line after the one of ``at`` begins."""
    end = text.find("\n", at)
    return len(text) if end < 0 else end + 1


def _line_end(text: str, at: int) -> str:
    """The line end in use at ``at``: its own line's, else the one before."""
    end = text.find("\n", at)
    if end < 0:
        end = text.rfind("\n", 0, at)
    return "\r\n" if end > 0 and text[end - 1] == "\r" else "\n"


def _last(text: str, node: yaml.Node) -> int:
    """Where what ``node`` says ends. The reader's own end of a block, and of a
    long text, is where the next thing begins, past comments and blank lines."""
    if _is_block(node) and node.value:
        return _last(text, _parts(node)[-1])
    start, end = node.start_mark.index, node.end_mark.index
    return start + len(text[start:end].rstrip())


def _colon(text: str, key: yaml.Node) -> int:
    """The place after the colon of ``key``."""
    match = re.compile(r"[ \t]*:").match(text, key.end_mark.index)
    if match is None or text[_start(text, key.start_mark.index):key.start_mark.index].strip(
            " \ufeff"):
        raise NotInPlace(_ODD)
    return match.end()


def _comment(line: str) -> str:
    """The comment a line ends in, with the space before it."""
    match = re.search(r"\s+#.*$", line)
    return match.group() if match else ""


def _above(text: str, start: int, floor: int) -> int:
    """Where the comment lines directly above the line at ``start`` begin, not
    before ``floor``."""
    while start > floor:
        before = _start(text, start - 1)
        if before < floor or not text[before:start].strip().startswith("#"):
            break
        start = before
    return start


def _without(text: str, start: int, end: int) -> str:
    """``text`` without whole lines. Where the last one had no line end, the
    line that is now the last gets none either."""
    if end == len(text) and not text.endswith("\n"):
        start = _end(text, _start(text, start - 1)) if start else 0
    return text[:start] + text[end:]


# -- writing values ------------------------------------------------------------------------


class _Dumper(yaml.SafeDumper):
    """Blocks with their lists set in, and no value named for use elsewhere."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)

    def ignore_aliases(self, data):
        return True


def _text(dumper: yaml.Dumper, value: str) -> yaml.Node:
    broken = len(value.splitlines()) > 1 or value.endswith(("\n", "\r"))
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style='"' if broken else None)


_Dumper.add_representer(str, _text)


def _dump(value: Any, flow: bool = False) -> str:
    try:
        return yaml.dump(value, Dumper=_Dumper, sort_keys=False, default_flow_style=flow,
                         allow_unicode=True, width=10**9).rstrip("\n")
    except yaml.YAMLError as exc:
        raise NotInPlace(_NOT_WRITTEN) from exc


def _set_in(block: str, indent: int, line_end: str) -> str:
    return line_end.join(" " * indent + line for line in block.split("\n"))


def _opens_block(value: Any) -> bool:
    return isinstance(value, (dict, list)) and bool(value)


# -- putting -------------------------------------------------------------------------------


def _nested(keys: Sequence[str], value: Any) -> Any:
    for key in reversed(keys):
        value = {key: value}
    return value


def _put(text: str, keys: Sequence[str], value: Any) -> str:
    doc = _read(text)
    if _same(_at(doc.data, keys), value):
        return text
    after = _putting(doc, keys, value)
    meant = doc.data
    for key in keys[:-1]:
        if not isinstance(meant.get(key), dict):
            meant[key] = {}
        meant = meant[key]
    meant[keys[-1]] = value
    return _read_back(after, doc.data)


def _read_back(text: str, meant: dict) -> str:
    if not _same(_read(text).data, meant):
        raise NotInPlace(_NOT_BACK)
    return text


def _putting(doc: _Doc, keys: Sequence[str], value: Any) -> str:
    text, node, data = doc.text, doc.root, doc.data
    if node is None:
        gap = _line_end(text, len(text)) if text and not text.endswith("\n") else ""
        return text + gap + _dump(_nested(keys, value)).replace("\n", _line_end(text, 0)) + (
            _line_end(text, 0))
    for step, key in enumerate(keys):
        if not _is_block(node):
            raise NotInPlace(_ONE_LINE)
        pair = _pair(doc, node, key, data)
        if pair is None:
            at = _end(text, _last(text, node))
            line_end = _line_end(text, at)
            added = _set_in(_dump(_nested(keys[step:], value)),
                            node.value[0][0].start_mark.column, line_end)
            return text[:at] + line_end + added + text[at:]
        data = data.get(key)
        held = pair[1]
        if step == len(keys) - 1:
            return _change(doc, keys, pair, data, value)
        if held.tag == "alias" or doc.loader.named.get(id(held)) in doc.loader.used:
            raise NotInPlace(_SHARED)
        if data is None or data == {}:
            return _swap(text, pair, _nested(keys[step + 1:], value))
        if not isinstance(data, dict):
            raise NotInPlace(_OWN_VALUE)
        node = held
    raise NotInPlace(_ODD)  # pragma: no cover - a way has a last step


def _change(doc: _Doc, keys: Sequence[str], pair: tuple[yaml.Node, yaml.Node], old: Any,
            new: Any) -> str:
    """The value of a key that is there, changed by what differs in it."""
    held = pair[1]
    if doc.shared(held):
        raise NotInPlace(_SHARED)
    if isinstance(held, yaml.SequenceNode) and isinstance(new, list):
        return _change_list(doc.text, keys, pair, old, new)
    if (isinstance(held, yaml.MappingNode) and _is_block(held) and isinstance(new, dict)
            and all(isinstance(key, str) for key in (*old, *new))):
        puts = [Put((*keys, key), part) for key, part in new.items()]
        return edited(doc.text, [*puts, *(TakeOut((*keys, key)) for key in old if key not in new)])
    return _swap(doc.text, pair, new)


def _swap(text: str, pair: tuple[yaml.Node, yaml.Node], value: Any) -> str:
    """Another value in the place of the whole old one. The comment on the
    key's own line stays; what stood between the old one's lines goes with it."""
    key, held = pair
    colon, start, end = _colon(text, key), held.start_mark.index, _last(text, held)
    empty = start == end
    long = isinstance(held, yaml.ScalarNode) and held.style in ("|", ">")
    if not _opens_block(value):
        written = _dump([value])[2:]
        if empty:
            return f"{text[:colon]} {written}{text[colon:]}"
        if not long and not _is_block(held):
            return text[:start] + written + text[end:]
    if empty or long or _is_block(held):
        comment = _comment(text[colon:_end(text, colon)])
    else:
        comment = _comment(text[end:_end(text, end)])
    cut = end if long else _end(text, max(colon, end))
    if not _opens_block(value):
        return f"{text[:colon]} {written}{comment}{text[cut:]}"
    line_end = _line_end(text, colon)
    block = _set_in(_dump(value), key.start_mark.column + 2, line_end)
    return text[:colon] + comment + line_end + block + text[cut:]


# -- lists -----------------------------------------------------------------------------------


def _change_list(text: str, keys: Sequence[str], pair: tuple[yaml.Node, yaml.Node], old: list,
                 new: list) -> str:
    """A list changed by its entries: a new one goes to the end, one that goes
    takes the comment directly above it along. In another order, each that
    stays is moved with its lines."""
    left = list(range(len(old)))
    plan: list[int | None] = []
    for item in new:
        kept = next((at for at in left if _same(old[at], item)), None)
        if kept is not None:
            left.remove(kept)
        plan.append(kept)
    kept = [at for at in plan if at is not None]
    style = _BLOCK if _is_block(pair[1]) else _FLOW
    if kept != sorted(kept) or plan[:len(kept)] != kept:
        return style.arrange(text, pair, plan, new)
    if len(kept) < len(new):
        added = new[len(kept):]
        grown = style.add(text, pair, added)
        return edited(grown, [Put(tuple(keys), new)]) if left else grown
    if len(left) == len(old) and _is_block(pair[1]):
        colon = _colon(text, pair[0])
        for at in reversed(left):
            text = style.drop(text, pair, at)
        return text[:colon] + " []" + text[colon:]
    shorter = style.drop(text, pair, left[-1])
    return edited(shorter, [Put(tuple(keys), new)])


@dataclass(frozen=True)
class _Style:
    """How a list is written, on lines of its own or in brackets, and what
    adding, dropping and rearranging its entries is there (Strategy,
    ``patterns.rst#gof.strategy``)."""

    add: Callable[[str, tuple, list], str]
    drop: Callable[[str, tuple, int], str]
    arrange: Callable[[str, tuple, list, list], str]


def _lines_of(text: str, pair: tuple, at: int) -> tuple[int, int, int]:
    """Of one entry of a block list: where the lines before it end, where its
    own begin, the comment directly above among them, and where they end."""
    items = pair[1].value
    floor = _next(text, _last(text, items[at - 1]) if at else _colon(text, pair[0]))
    dash = floor
    while not text[dash:_end(text, dash)].lstrip(" ").startswith("-"):
        dash = _next(text, dash)
    return floor, _above(text, dash, floor), _next(text, _last(text, items[at]))


def _dash_column(text: str, pair: tuple) -> int:
    floor, _, end = _lines_of(text, pair, 0)
    line = next(line for line in text[floor:end].split("\n") if line.lstrip(" ").startswith("-"))
    return len(line) - len(line.lstrip(" "))


def _add_lines(text: str, pair: tuple, added: list) -> str:
    at = _end(text, _last(text, pair[1]))
    line_end = _line_end(text, at)
    return text[:at] + line_end + _set_in(_dump(added), _dash_column(text, pair), line_end) + (
        text[at:])


def _drop_lines(text: str, pair: tuple, at: int) -> str:
    _, start, end = _lines_of(text, pair, at)
    return _without(text, start, end)


def _arrange_lines(text: str, pair: tuple, plan: list, new: list) -> str:
    places = [_lines_of(text, pair, at) for at in range(len(pair[1].value))]
    line_end, column = _line_end(text, places[0][1]), _dash_column(text, pair)
    lines = ""
    for at, item in zip(plan, new, strict=True):
        own = (_set_in(_dump([item]), column, line_end) if at is None
               else text[places[at][0]:places[at][2]])
        lines += own if own.endswith("\n") else own + line_end
    end = places[-1][2]
    if not text[:end].endswith("\n"):
        lines = lines.removesuffix(line_end)
    return text[:places[0][0]] + lines + text[end:]


def _alone(text: str, pair: tuple, at: int) -> bool:
    """Does an entry in brackets have its line, or lines, to itself?"""
    item, held = pair[1].value[at], pair[1]
    start, end = item.start_mark.index, item.end_mark.index
    line = _start(text, start)
    return (line > held.start_mark.index and not text[line:start].strip()
            and re.fullmatch(r"[ \t]*,?[ \t]*(#.*)?", text[end:_end(text, end)]) is not None)


def _in_brackets(added: list) -> list[str]:
    return [_dump([item], flow=True)[1:-1] for item in added]


def _add_in_brackets(text: str, pair: tuple, added: list) -> str:
    items, written = pair[1].value, _in_brackets(added)
    if not items:
        at = text.index("[", pair[1].start_mark.index) + 1
        return text[:at] + ", ".join(written) + text[at:]
    end = items[-1].end_mark.index
    if not _alone(text, pair, len(items) - 1):
        return text[:end] + "".join(f", {item}" for item in written) + text[end:]
    comma = re.compile(r"[ \t]*,").match(text, end)
    line, start = _start(text, items[-1].start_mark.index), items[-1].start_mark.index
    stop, line_end = _end(text, end), _line_end(text, end)
    lines = [line_end + text[line:start] + item for item in written]
    return (text[:end] + ("" if comma else ",") + text[end:stop] + ",".join(lines)
            + ("," if comma else "") + text[stop:])


def _drop_in_brackets(text: str, pair: tuple, at: int) -> str:
    items = pair[1].value
    start, end = items[at].start_mark.index, items[at].end_mark.index
    if _alone(text, pair, at):
        floor = _next(text, items[at - 1].end_mark.index if at else pair[1].start_mark.index)
        return _without(text, _above(text, _start(text, start), floor), _next(text, end))
    if at + 1 < len(items):
        rest = re.compile(r"[ \t]*,[ \t]*").match(text, end)
        return text[:start] + text[rest.end() if rest else end:]
    before = items[at - 1].end_mark.index if at else start
    return text[:start if "\n" in text[before:start] else before] + text[end:]


def _arrange_in_brackets(text: str, pair: tuple, plan: list, new: list) -> str:
    items, held = pair[1].value, pair[1]
    opening, closing = text.index("[", held.start_mark.index) + 1, held.end_mark.index - 1
    words = [_in_brackets([item])[0] if at is None
             else text[items[at].start_mark.index:items[at].end_mark.index]
             for at, item in zip(plan, new, strict=True)]
    if not all(_alone(text, pair, at) for at in range(len(items))):
        ends = [opening, *(item.end_mark.index for item in items)]
        starts = [*(item.start_mark.index for item in items), closing]
        if any("#" in text[end:start] for end, start in zip(ends, starts, strict=True)):
            raise NotInPlace(_ODD)  # a comment, and no telling whose
        return text[:opening] + ", ".join(words) + text[closing:]
    lines, line_end = "", _line_end(text, opening)
    indent = text[_start(text, items[0].start_mark.index):items[0].start_mark.index]
    for at, word in zip(plan, words, strict=True):
        above = comment = ""
        if at is not None:
            start, end = items[at].start_mark.index, items[at].end_mark.index
            floor = _next(text, items[at - 1].end_mark.index if at else opening)
            line = _start(text, start)
            above, comment = text[_above(text, line, floor):line], _comment(
                text[end:_end(text, end)])
        lines += f"{above}{indent}{word},{comment}{line_end}"
    return text[:_next(text, opening)] + lines + text[_start(text, closing):]


_BLOCK = _Style(_add_lines, _drop_lines, _arrange_lines)
_FLOW = _Style(_add_in_brackets, _drop_in_brackets, _arrange_in_brackets)


# -- taking out ------------------------------------------------------------------------------


def _take_out(text: str, keys: Sequence[str]) -> str:
    doc = _read(text)
    if _at(doc.data, keys) is _ABSENT:
        return text
    node, data, around = doc.root, doc.data, None
    for key in keys:
        if around is not None and (around[1].tag == "alias" or doc.loader.named.get(
                id(around[1])) in doc.loader.used):
            raise NotInPlace(_SHARED)
        if not isinstance(node, yaml.MappingNode) or not _is_block(node):
            raise NotInPlace(_ONE_LINE)
        pair = _pair(doc, node, key, data)
        if pair is None:
            raise NotInPlace(_SHARED)
        holder, above, (around, node, data) = data, around, (pair, pair[1], data[key])
    if doc.shared(around[1]):
        raise NotInPlace(_SHARED)
    after = _taken_out(text, around, above, doc)
    del holder[keys[-1]]
    return _read_back(after, doc.data)


def _taken_out(text: str, pair: tuple, above: tuple | None, doc: _Doc) -> str:
    """``text`` without the lines of ``pair``, whose block is ``above``'s
    value, the whole file's for ``None``."""
    block = above[1] if above is not None else doc.root
    colon = _colon(text, pair[0])
    at = next(i for i, held in enumerate(block.value) if held is pair)
    if at:
        floor = _next(text, _last(text, block.value[at - 1][1]))
    else:
        floor = _next(text, _colon(text, above[0])) if above is not None else 0
    line = _start(text, pair[0].start_mark.index)
    start = _above(text, line, floor)
    if start == 0:
        start = line  # what a file begins with is about the file
    after = _without(text, start, _next(text, max(colon, _last(text, pair[1]))))
    if len(block.value) == 1 and above is not None:
        colon = _colon(text, above[0])
        after = after[:colon] + " {}" + after[colon:]
    return after
