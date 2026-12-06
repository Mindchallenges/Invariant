"""Whether a Python environment holds what the installed invariant declares.

ADR-007 D20. The machine's install is usually an editable ``uv tool`` install
against the main checkout: a merge makes new source live at once, but a
dependency the merge declares arrives only with a reinstall. The oracle's
agents then run an interpreter whose environment lacks it, while every
existence and build check reads clean.

The probe (:data:`PROBE_SOURCE`) is stdlib only, so an environment missing
anything can still answer: its distributions, its PEP 508 marker
environment, and the ``invariant`` distribution's requirements and
``direct_url.json``. :func:`probe_here` runs it in this process;
:func:`probe_argv` is the command another interpreter runs it with, which the
caller runs, since this module runs nothing. :func:`check` judges the answer
against the declared requirements: the source ``pyproject.toml`` when the
install is editable (an editable install's metadata is written once, at
install time, and goes stale with the source), else the installed metadata.

The requirement, marker and version readers are a stdlib subset of PEP 508
and PEP 440, enough for what a ``pyproject.toml`` declares. What they cannot
read is answered ``None`` and named unjudged, never failed.
"""

from __future__ import annotations

import json
import re
import shlex
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    tomllib = None  # type: ignore[assignment]

#: The distribution whose requirements are judged.
DIST = "invariant"

#: The probe an interpreter runs: stdlib only, one JSON object on stdout.
PROBE_SOURCE = r'''
import json
import os
import platform
import re
import sys
from importlib import metadata


def probe():
    impl = sys.implementation
    iv = impl.version
    impl_version = f"{iv.major}.{iv.minor}.{iv.micro}"
    if iv.releaselevel != "final":
        impl_version += iv.releaselevel[0] + str(iv.serial)
    environment = {
        "implementation_name": impl.name,
        "implementation_version": impl_version,
        "os_name": os.name,
        "platform_machine": platform.machine(),
        "platform_release": platform.release(),
        "platform_system": platform.system(),
        "platform_version": platform.version(),
        "python_full_version": platform.python_version(),
        "platform_python_implementation": platform.python_implementation(),
        "python_version": ".".join(platform.python_version_tuple()[:2]),
        "sys_platform": sys.platform,
    }
    distributions = {}
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        if name:
            distributions.setdefault(re.sub(r"[-_.]+", "-", name).lower(), dist.version)
    own = None
    try:
        dist = metadata.distribution("invariant")
    except metadata.PackageNotFoundError:
        pass
    else:
        own = {"version": dist.version, "requires": list(dist.requires or []),
               "direct_url": dist.read_text("direct_url.json")}
    return {"python": sys.executable, "prefix": sys.prefix, "environment": environment,
            "distributions": distributions, "invariant": own}


if __name__ == "__main__":
    print(json.dumps(probe()))
'''

_PROBE_KEYS = ("python", "prefix", "environment", "distributions", "invariant")


class ProbeError(Exception):
    """An interpreter's probe did not run, or did not answer in shape."""


def probe_here() -> dict[str, Any]:
    """The probe's answer for the interpreter running this process."""
    namespace: dict[str, Any] = {"__name__": "invariant_probe"}
    exec(compile(PROBE_SOURCE, "<invariant probe>", "exec"), namespace)  # noqa: S102
    return namespace["probe"]()


def probe_argv(python: str) -> list[str]:
    """The command that has ``python`` answer the probe: isolated, so no
    ``PYTHONPATH`` or user site of the caller's reaches it."""
    return [python, "-I", "-c", PROBE_SOURCE]


def read_probe(text: str) -> dict[str, Any]:
    """The probe's answer, refused unless it is in shape."""
    try:
        body = json.loads(text)
    except ValueError as exc:
        raise ProbeError(f"the probe answered no JSON: {exc}") from exc
    if not isinstance(body, dict) or any(key not in body for key in _PROBE_KEYS):
        raise ProbeError("the probe's answer is not in shape")
    return body


def normalize(name: str) -> str:
    """A distribution name as PEP 503 compares it."""
    return re.sub(r"[-_.]+", "-", name).lower()


# -- requirements ---------------------------------------------------------

_REQUIREMENT = re.compile(
    r"^\s*(?P<name>[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?)\s*"
    r"(?:\[[^\]]*\])?\s*(?P<rest>[^;]*?)\s*(?:;\s*(?P<marker>.+?))?\s*$"
)
_SPECIFIER = re.compile(r"^\s*(===|~=|==|!=|<=|>=|<|>)\s*([A-Za-z0-9.*+!_-]+)\s*$")
_EXTRA = re.compile(r"""\bextra\s*==\s*['"]([^'"]+)['"]""")


@dataclass(frozen=True)
class Requirement:
    """One declared requirement: its normalised name, its text without the
    marker, its specifiers, its marker and the optional group it belongs to."""

    name: str
    text: str
    specifiers: tuple[tuple[str, str], ...]
    marker: str | None
    extra: str | None


def parse_requirement(text: str, extra: str | None = None) -> Requirement | None:
    """``text`` read as a PEP 508 requirement, or ``None`` when it cannot be.

    ``extra`` is the optional group a ``pyproject.toml`` lists it under; a
    metadata requirement names its group in its marker instead.
    """
    match = _REQUIREMENT.match(text)
    if match is None:
        return None
    rest = match["rest"]
    specifiers: list[tuple[str, str]] = []
    if rest and not rest.startswith("@"):
        body = rest[1:-1] if rest.startswith("(") and rest.endswith(")") else rest
        for part in body.split(","):
            spec = _SPECIFIER.match(part)
            if spec is None:
                return None
            specifiers.append((spec[1], spec[2]))
    marker = match["marker"]
    if extra is None and marker:
        found = _EXTRA.search(marker)
        extra = found[1] if found else None
    shown = match["name"] + ",".join(op + version for op, version in specifiers)
    if rest.startswith("@"):
        shown = f"{match['name']} {rest}"
    return Requirement(normalize(match["name"]), shown, tuple(specifiers), marker, extra)


# -- versions -------------------------------------------------------------

_VERSION = re.compile(
    r"^\s*v?(?P<release>\d+(?:\.\d+)*)"
    r"(?:[-_.]?(?P<pre>a|alpha|b|beta|c|rc|pre|preview)[-_.]?(?P<pren>\d*))?"
    r"(?:[-_.]?(?P<post>post|rev|r)[-_.]?(?P<postn>\d*))?"
    r"(?:[-_.]?(?P<dev>dev)[-_.]?(?P<devn>\d*))?"
    r"(?:\+[A-Za-z0-9.]*)?\s*$",
    re.IGNORECASE,
)
_PHASE = {"a": 1, "alpha": 1, "b": 2, "beta": 2, "c": 3, "rc": 3, "pre": 3, "preview": 3}
_FINAL = 4


def _release(text: str) -> tuple[int, ...] | None:
    match = _VERSION.match(text)
    return tuple(int(part) for part in match["release"].split(".")) if match else None


def _key(text: str, width: int) -> tuple | None:
    """A sortable key for a version, its release padded to ``width``."""
    match = _VERSION.match(text)
    if match is None:
        return None
    release = tuple(int(part) for part in match["release"].split("."))
    release += (0,) * (width - len(release))
    if match["pre"]:
        phase = (_PHASE[match["pre"].lower()], int(match["pren"] or 0))
    elif match["dev"] and not match["post"]:
        phase = (0, 0)
    else:
        phase = (_FINAL, 0)
    post = int(match["postn"] or 0) + 1 if match["post"] else 0
    dev = int(match["devn"] or 0) if match["dev"] else float("inf")
    return release, phase, post, dev


def _compare(left: str, right: str) -> int | None:
    """-1, 0 or 1 as ``left`` sorts against ``right``; ``None`` if either is unread."""
    width = max(len(_release(left) or ()), len(_release(right) or ()))
    a, b = _key(left, width), _key(right, width)
    if a is None or b is None:
        return None
    return (a > b) - (a < b)


_ORDER = {
    "<": lambda c: c < 0, "<=": lambda c: c <= 0, ">": lambda c: c > 0,
    ">=": lambda c: c >= 0, "==": lambda c: c == 0, "!=": lambda c: c != 0,
}


def _one(version: str, op: str, wanted: str) -> bool | None:
    if op == "===":
        return version.strip() == wanted.strip()
    if op in ("==", "!=") and wanted.endswith(".*"):
        have, prefix = _release(version), _release(wanted[:-2])
        if have is None or prefix is None:
            return None
        same = (have + (0,) * len(prefix))[: len(prefix)] == prefix
        return same if op == "==" else not same
    if op == "~=":
        floor = _release(wanted)
        if floor is None or len(floor) < 2:
            return None
        at_least = _one(version, ">=", wanted)
        same = _one(version, "==", ".".join(map(str, floor[:-1])) + ".*")
        return None if at_least is None or same is None else at_least and same
    order = _compare(version, wanted)
    return None if order is None else _ORDER[op](order)


def satisfies(version: str, specifiers: tuple[tuple[str, str], ...]) -> bool | None:
    """Whether ``version`` meets every specifier; ``None`` if one cannot be read."""
    unread = False
    for op, wanted in specifiers:
        verdict = _one(version, op, wanted)
        if verdict is False:
            return False
        unread = unread or verdict is None
    return None if unread else True


# -- markers --------------------------------------------------------------

_TOKEN = re.compile(
    r"""\s*(?:(?P<str>'[^']*'|"[^"]*")|(?P<op>===|==|!=|<=|>=|~=|<|>|\(|\))"""
    r"""|(?P<word>[A-Za-z_][A-Za-z0-9_.]*))"""
)
_VARIABLES = frozenset({
    "implementation_name", "implementation_version", "os_name", "platform_machine",
    "platform_release", "platform_system", "platform_version", "python_full_version",
    "platform_python_implementation", "python_version", "sys_platform", "extra",
})
_VERSIONED = frozenset({"python_version", "python_full_version", "implementation_version"})


class _Unreadable(Exception):
    pass


def _tokens(marker: str) -> list[str]:
    tokens, position = [], 0
    while position < len(marker.rstrip()):
        match = _TOKEN.match(marker, position)
        if match is None or match.end() == position:
            raise _Unreadable(marker)
        tokens.append(match.group(match.lastgroup))
        position = match.end()
    return tokens


class _Marker:
    """A recursive-descent reader over a marker's tokens, in three values."""

    def __init__(self, tokens: list[str], env: Mapping[str, str]):
        self.tokens, self.env, self.at = tokens, env, 0

    def peek(self) -> str | None:
        return self.tokens[self.at] if self.at < len(self.tokens) else None

    def take(self) -> str:
        token = self.peek()
        if token is None:
            raise _Unreadable("ends early")
        self.at += 1
        return token

    def expression(self) -> bool | None:
        values = [self.conjunction()]
        while self.peek() == "or":
            self.take()
            values.append(self.conjunction())
        return True if True in values else (None if None in values else False)

    def conjunction(self) -> bool | None:
        values = [self.atom()]
        while self.peek() == "and":
            self.take()
            values.append(self.atom())
        return False if False in values else (None if None in values else True)

    def atom(self) -> bool | None:
        if self.peek() == "(":
            self.take()
            value = self.expression()
            if self.take() != ")":
                raise _Unreadable("unclosed")
            return value
        left = self.value()
        op = self.take()
        if op == "not":
            op = "not " + self.take()
        right = self.value()
        return self.compare(left, op, right)

    def value(self) -> tuple[str, str | None]:
        token = self.take()
        if token[0] in "'\"":
            return token[1:-1], None
        if token not in _VARIABLES:
            return "", "unknown"
        return self.env.get(token, ""), token

    def compare(self, left, op: str, right) -> bool | None:
        if "unknown" in (left[1], right[1]):
            return None
        a, b = left[0], right[0]
        if op == "in":
            return a in b
        if op == "not in":
            return a not in b
        if op not in _ORDER and op not in ("~=", "==="):
            raise _Unreadable(op)
        if _VERSIONED & {left[1], right[1]}:
            return _one(a, op, b)
        if op == "==":
            return a == b
        if op == "!=":
            return a != b
        return None


def marker_holds(marker: str, env: Mapping[str, str]) -> bool | None:
    """Whether a PEP 508 marker holds in ``env``; ``None`` if it cannot be judged."""
    try:
        reader = _Marker(_tokens(marker), env)
        value = reader.expression()
        if reader.peek() is not None:
            return None
        return value
    except _Unreadable:
        return None


# -- what is declared -----------------------------------------------------


def _editable_source(own: Mapping[str, Any]) -> Path | None:
    """The source tree of an editable install, from its ``direct_url.json``."""
    try:
        url = json.loads(own.get("direct_url") or "")
    except ValueError:
        return None
    if not isinstance(url, dict) or not (url.get("dir_info") or {}).get("editable"):
        return None
    parsed = urlparse(str(url.get("url", "")))
    return Path(unquote(parsed.path)) if parsed.scheme == "file" else None


def _declared(own: Mapping[str, Any]) -> tuple[list[tuple[str, str | None]], str]:
    """The declared requirements, each with its group, and where they were read."""
    metadata = [(text, None) for text in own.get("requires") or []]
    source = _editable_source(own)
    if source is None:
        return metadata, f"installed metadata ({DIST} {own.get('version')})"
    pyproject = source / "pyproject.toml"
    try:
        project = tomllib.loads(pyproject.read_text("utf-8"))["project"]
        if normalize(str(project.get("name", ""))) != DIST:
            raise KeyError("name")
        declared = [(text, None) for text in project.get("dependencies") or []]
        for group, items in (project.get("optional-dependencies") or {}).items():
            declared += [(text, group) for text in items]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return metadata, (f"installed metadata ({DIST} {own.get('version')}); "
                          f"cannot read {pyproject}: {exc}")
    return declared, str(pyproject)


# -- the check ------------------------------------------------------------


@dataclass(frozen=True)
class DependencyCheck:
    """What an interpreter's environment lacks of what invariant declares.

    ``missing`` and ``unjudged`` are requirement texts; ``mismatched`` pairs a
    requirement with the version held. ``repair`` is the command that
    reinstalls the environment, ``None`` when nothing is wrong.
    """

    python: str
    source: str
    declared: int
    missing: tuple[str, ...]
    mismatched: tuple[tuple[str, str], ...]
    unjudged: tuple[str, ...]
    repair: str | None

    @property
    def ok(self) -> bool:
        return not self.missing and not self.mismatched

    def summary(self) -> str:
        """The passing text: how many requirements were met, and where read."""
        met = f"{self.declared} declared requirement{'s' if self.declared != 1 else ''} met"
        unjudged = f", {len(self.unjudged)} not judged" if self.unjudged else ""
        return f"{met}{unjudged} ({self.source})"

    def problem_text(self) -> str:
        """What is wrong and the repair; empty when nothing is."""
        if self.ok:
            return ""
        parts = []
        if self.missing:
            parts.append("lacks " + ", ".join(self.missing))
        parts += [f"holds {_name_of(text)} {have}, needs {text}"
                  for text, have in self.mismatched]
        return f"{'; '.join(parts)} (declared in {self.source}); run '{self.repair}'"

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "python": self.python, "source": self.source,
                "declared": self.declared, "missing": list(self.missing),
                "mismatched": [list(pair) for pair in self.mismatched],
                "unjudged": list(self.unjudged), "repair": self.repair}


def _name_of(text: str) -> str:
    match = _REQUIREMENT.match(text)
    return match["name"] if match else text


def check(probe: Mapping[str, Any]) -> DependencyCheck:
    """Judge a probe's answer against the requirements invariant declares."""
    python = str(probe["python"])
    own = probe.get("invariant")
    held = probe.get("distributions") or {}
    if not own:
        return DependencyCheck(python, "no invariant distribution", 1, (DIST,), (), (),
                               _repair(probe, None, (DIST,)))
    declared, source = _declared(own)
    missing, mismatched, unjudged = [], [], []
    for text, group in declared:
        requirement = parse_requirement(text, group)
        if requirement is None:
            unjudged.append(text)
            continue
        have = held.get(requirement.name)
        if requirement.extra is not None and have is None:
            continue
        if requirement.marker:
            env = {**probe.get("environment", {}), "extra": requirement.extra or ""}
            holds = marker_holds(requirement.marker, env)
            if holds is None:
                unjudged.append(text)
                continue
            if not holds:
                continue
        if have is None:
            missing.append(requirement.text)
            continue
        verdict = satisfies(have, requirement.specifiers)
        if verdict is None:
            unjudged.append(text)
        elif not verdict:
            mismatched.append((requirement.text, have))
    needs = tuple(missing) + tuple(text for text, _ in mismatched)
    return DependencyCheck(
        python, source, len(declared), tuple(missing), tuple(mismatched), tuple(unjudged),
        _repair(probe, own, needs) if needs else None,
    )


def _repair(probe: Mapping[str, Any], own: Mapping[str, Any] | None,
            needs: tuple[str, ...]) -> str:
    """The command that reinstalls the environment: the ``uv tool install``
    line its receipt reproduces, else ``pip install`` into it."""
    receipt = _uv_tool_line(Path(str(probe.get("prefix", ""))) / "uv-receipt.toml")
    if receipt is not None:
        return receipt
    pip = f"{probe['python']} -m pip install"
    source = _editable_source(own) if own else None
    if source is not None:
        return f"{pip} --editable {shlex.quote(str(source))}"
    return f"{pip} " + " ".join(shlex.quote(need) for need in needs)


def _uv_tool_line(receipt: Path) -> str | None:
    try:
        tool = tomllib.loads(receipt.read_text("utf-8"))["tool"]
        requirements = list(tool["requirements"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    own = next((entry for entry in requirements
                if isinstance(entry, dict) and normalize(str(entry.get("name"))) == DIST),
               None)
    if own is None:
        return None
    argv = ["uv", "tool", "install"]
    if own.get("editable"):
        argv += ["--editable", str(own["editable"])]
    elif own.get("directory"):
        argv.append(str(own["directory"]))
    else:
        argv.append(f"{own['name']}{own.get('specifier', '')}")
    for entry in requirements:
        if entry is not own and isinstance(entry, dict) and entry.get("name"):
            argv += ["--with", f"{entry['name']}{entry.get('specifier', '')}"]
    if tool.get("python"):
        argv += ["--python", str(tool["python"])]
    argv.append("--force")
    return " ".join(shlex.quote(part) for part in argv)
