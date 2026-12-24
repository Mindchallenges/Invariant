"""``invariant config show``: how every setting stands (ADR-045 I17).

Each line keeps the key and the value a script and an agent read, and says
behind it what the Settings screen says, in the same words. With a key, one
setting is told whole. The settings as they stand are handed in
(``domains/settingread.Standing``), so this imports no host code.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any


def add_show_arguments(parser: Any) -> None:
    parser.add_argument("key", nargs="?", help="one setting, told whole")
    parser.add_argument("--provenance", action="store_true",
                        help="the level each value comes from, by its own label")


def show_command(args: Any, manifest: Any, standing: Callable[[], Any],
                 emit: Callable[[Any, Any, str], int], extra: Mapping[str, Any],
                 line: str | None, *, known: Callable[[str], bool],
                 usage: Callable[[str], Exception]) -> int:
    """``extra`` is what the payload holds besides, and ``line`` what is said of
    a store the project keeps its records in."""
    if args.key is not None:
        if not known(args.key):
            raise usage(f"{args.key} is not a setting; 'invariant config show' lists every one")
        return _one(args, standing(), emit)
    rows = list(manifest.iter_provenance())
    if args.provenance:
        width = max(len(key) for key, _, _ in rows)
        text = "\n".join(f"  {key:<{width}}  {value!r:<28} [{source}]"
                         for key, value, source in rows)
        said: list[Any] = []
    else:
        said = list(standing().rows())
        words = {reading.key: reading for reading in said}
        text = "\n".join(_line(key, value, words) for key, value, _ in rows)
    if line is not None:
        text += f"\n{line}"
    return emit(args, {**extra, "settings": [_row(reading) for reading in said]}, text)


def _line(key: str, value: Any, words: Mapping[str, Any]) -> str:
    reading = words.get(key)
    behind = "" if reading is None else f"   # {reading.title}: {reading.says}"
    return f"  {key} = {value!r}{behind}"


def _row(reading: Any) -> dict[str, Any]:
    return {"key": reading.key, "name": reading.title, "value": reading.says,
            "source": reading.source}


def _one(args: Any, standing: Any, emit: Callable[[Any, Any, str], int]) -> int:
    reading = standing.read(args.key)
    allowed = standing.allowed(reading)
    lines = [f"{reading.title}: {reading.says}", reading.found.says, reading.source,
             *([allowed] if allowed else [])]
    return emit(args, {**_row(reading), "says": reading.found.says, "set": reading.value,
                       "lock": reading.found.entry.lock, "allowed": allowed}, "\n".join(lines))
