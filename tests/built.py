"""A state on disk that many tests begin from, built once and copied for each.

``invariant init`` and a few edits of a queue are some twenty processes, and a
test that needs them as its beginning proves nothing by running them again. The
first test that asks for a state builds it, for its worker; every one gets a
copy of its own, so none sees what another did.
"""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path

_BUILT: dict[str, Path] = {}


def begun(name: str, into: Path, factory, build: Callable[[Path], None]) -> Path:
    """``into``, holding what ``build`` makes of an empty folder. ``factory`` is
    pytest's ``tmp_path_factory``; ``name`` is the state's in the whole run."""
    if name not in _BUILT:
        made = factory.mktemp("built") / "state"
        made.mkdir()
        build(made)
        _BUILT[name] = made
    return Path(shutil.copytree(_BUILT[name], into, symlinks=True))


def scratch(into: Path, factory, request) -> Path:
    """A copy of the scratch project the ``project`` fixture makes; the fixture runs
    only for the first."""
    def build(made: Path) -> None:
        shutil.copytree(request.getfixturevalue("project"), made, dirs_exist_ok=True,
                        symlinks=True)

    return begun("a scratch project", into, factory, build)
