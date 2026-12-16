"""Dart's markers, for the ``markers`` guideline engine (ADR-041 D7).

``DartAdapter.markers``, which ``FlutterAdapter`` inherits, asks
:func:`source_markers` of a ``.dart`` file, through the masks the region
reader gives (``_dart_regions``), and :func:`options_markers` of an
``analysis_options.yaml`` (:need:`DEC_ADR_041_I6`). Each answer is a list of
:class:`~invariant.adapters.base.Marker`, sorted by line:

- ``suppression``: each name a ``// ignore:`` or ``// ignore_for_file:``
  comment lists, its first word, and, in an options file, each ``analyzer:
  errors: <name>: ignore``, each ``linter: rules: <name>: false`` and each
  ``analyzer: exclude`` glob, named by the glob;
- ``coverage_ignore``: each ``coverage:ignore-line``, ``-start``, ``-end`` and
  ``-file`` in a comment, named by its form;
- ``update_goldens``: ``autoUpdateGoldenFiles = true`` in code.

Marker text inside a string never counts: the comment markers are read from
the comments alone and the golden setting from the code alone. An options
file that is not YAML answers ``None``; an entry of another shape is not a
marker, since the analyzer would not read it as one.
"""

from __future__ import annotations

import re

import yaml
from yaml.constructor import ConstructorError, SafeConstructor
from yaml.nodes import MappingNode, Node, ScalarNode, SequenceNode

from .base import Marker

#: The analyzer reads an ignore comment from its slashes on, so a doc
#: comment's ``/// ignore:`` is read as one too: reading too much blocks,
#: reading too little passes a suppression unseen.
_IGNORE = re.compile(r"//+\s*ignore(?:_for_file)?:(?P<names>.*)")
_COVERAGE = re.compile(r"coverage:(?P<form>ignore-(?:line|start|end|file))\b")
_GOLDENS = re.compile(r"\b(?P<name>autoUpdateGoldenFiles)\s*=\s*true\b")

#: The options file's own name: a package's analysis options, wherever it sits.
OPTIONS_FILE = "analysis_options.yaml"

_STR = "tag:yaml.org,2002:str"


def source_markers(comments: str, code: str) -> list[Marker]:
    """The markers of a ``.dart`` file, from its comments-only and code-only
    masks, which keep the file's lines."""
    found: list[Marker] = []
    for number, (comment, executable) in enumerate(
        zip(comments.split("\n"), code.split("\n"), strict=True), 1
    ):
        ignored = _IGNORE.search(comment)
        if ignored is not None:
            found += [
                Marker("suppression", name, number)
                for name in _names(ignored.group("names"))
            ]
        found += [
            Marker("coverage_ignore", hit.group("form"), number)
            for hit in _COVERAGE.finditer(comment)
        ]
        found += [
            Marker("update_goldens", hit.group("name"), number)
            for hit in _GOLDENS.finditer(executable)
        ]
    return found


def _names(listed: str) -> list[str]:
    """Each comma-separated name an ignore comment lists: its first word, so
    a reason written after a name is not read as another name."""
    return [piece.split()[0] for piece in listed.split(",") if piece.split()]


def options_markers(text: str) -> list[Marker] | None:
    """The suppressions an ``analysis_options.yaml`` holds, each on its own
    line; ``None`` where the text is not YAML."""
    try:
        root = yaml.compose(text, Loader=yaml.SafeLoader)
    except yaml.YAMLError:
        return None
    found: list[Marker] = []
    analyzer = _child(root, "analyzer")
    for key, value in _pairs(_child(analyzer, "errors")):
        if isinstance(value, ScalarNode) and value.value == "ignore":
            found.append(Marker("suppression", key.value, _line(key)))
    excluded = _child(analyzer, "exclude")
    if isinstance(excluded, SequenceNode):
        found += [
            Marker("suppression", item.value, _line(item))
            for item in excluded.value
            if isinstance(item, ScalarNode) and item.tag == _STR
        ]
    for key, value in _pairs(_child(_child(root, "linter"), "rules")):
        if _constructed(value) is False:
            found.append(Marker("suppression", key.value, _line(key)))
    return sorted(found, key=lambda marker: marker.line)


def _child(node: Node | None, name: str) -> Node | None:
    """The value under the string key ``name`` of a mapping node, else ``None``."""
    return next((value for key, value in _pairs(node) if key.value == name), None)


def _pairs(node: Node | None) -> list[tuple[ScalarNode, Node]]:
    """A mapping node's entries whose key is a string; none for anything else."""
    if not isinstance(node, MappingNode):
        return []
    return [
        (key, value) for key, value in node.value
        if isinstance(key, ScalarNode) and key.tag == _STR
    ]


def _constructed(node: Node) -> object:
    """A scalar node's value as YAML reads it (``false``, ``no`` and ``off``
    are all false), or ``None`` for anything else."""
    if not isinstance(node, ScalarNode):
        return None
    try:
        return SafeConstructor().construct_object(node)
    except ConstructorError:
        return None


def _line(node: Node) -> int:
    return node.start_mark.line + 1
