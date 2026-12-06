"""invariant's removal harness (ADR-033 D3, D15, D16; DEC_ADR_033_I7).

The plugins map names this file as its removal test:
``tests/test_plugin_removal.py::test_{mode}_{plugin}``. One test is generated
per run the map's matrix fills (``core/guidelines.removal_matrix``), so each
filled selector is an exact node id: ``test_absent_<id>``,
``test_locked_<id>`` and, with ``{plugin}`` empty, ``test_empty_``.

Each run is a fresh interpreter, so what one run removes cannot leak into
another:

- ``absent``: the plug-in and its transitive dependants are left out of the
  build. Their modules are excluded from its inputs (importing one fails),
  every other module of the package is imported, and the composition root
  builds its parser without their registration (``build_parser(without=...)``).
  The parser's commands are then every group less the removed ones.
- ``locked``: built in with nothing granted. invariant has no entitlement
  port, so its locked build is its present one: everything imports and the
  group is in the parser.
- ``empty``: every plug-in left out: the host's modules import and the parser
  builds with none of the plug-ins' groups.

The proof is the build's. The rest of the suite runs where it always runs,
scoped per change and whole on the daily sweep, never inside a removal run
(ADR-010 D10).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from invariant.cli.main import build_parser
from invariant.core import guidelines
from invariant.core.manifest import Manifest
from invariant.core.rules import RuleContext, load_ruleset

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src"
PACKAGE = SRC / "invariant"
#: What this file's node ids start with in a filled selector.
HERE = f"{Path(__file__).resolve().relative_to(REPO).as_posix()}::"

#: Run in a fresh interpreter: block the removed modules, import every
#: other one, build the parser without the removed groups, and say which
#: commands it has.
BUILD = r"""
import argparse, importlib, importlib.abc, json, sys

blocked, modules, without = (json.loads(arg) for arg in sys.argv[1:4])


class Removed(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name in blocked or any(name.startswith(b + ".") for b in blocked):
            raise ModuleNotFoundError(f"{name} is not in this build", name=name)
        return None


sys.meta_path.insert(0, Removed())
for name in modules:
    importlib.import_module(name)
from invariant.cli.main import build_parser

parser = build_parser(without=without)
(action,) = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
print(json.dumps({
    "commands": list(action.choices),
    "loaded": sorted(name for name in blocked if name in sys.modules),
}))
"""


def the_map() -> guidelines.PluginMap:
    ruleset, failure = load_ruleset(RuleContext(manifest=Manifest.locate(REPO), cwd=REPO))
    assert failure is None, failure
    assert ruleset is not None and ruleset.plugins is not None, "no plugins block"
    return ruleset.plugins


def package_files() -> list[str]:
    """Every module of the package, project-relative: its data files and its
    ``__main__`` (which runs the command line when imported) left out."""
    return sorted(
        path.relative_to(REPO).as_posix() for path in PACKAGE.rglob("*.py")
        if "data" not in path.relative_to(PACKAGE).parts[:1] and path.name != "__main__.py"
    )


def module_of(rel: str) -> str:
    parts = Path(rel).relative_to("src").with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def every_command() -> tuple[str, ...]:
    (action,) = [
        a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction)
    ]
    return tuple(action.choices)


def build_without(block: guidelines.PluginMap, removed: set[str]) -> dict:
    """The build with ``removed`` plug-ins left out, run in a fresh interpreter."""
    files = package_files()
    gone = {rel for rel in files if any(p.id in removed for p in block.holders(rel))}
    blocked = sorted(module_of(rel) for rel in gone)
    modules = [module_of(rel) for rel in files if rel not in gone]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(SRC), *filter(None, [os.environ.get("PYTHONPATH")])]
    )}
    proc = subprocess.run(
        [sys.executable, "-c", BUILD, json.dumps(blocked), json.dumps(modules),
         json.dumps(sorted(removed))],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


def prove(mode: str, plugin_id: str) -> None:
    block = the_map()
    every = every_command()
    if mode == guidelines.EMPTY:
        removed = {p.id for p in block.plugins}
    elif mode == guidelines.ABSENT:
        removed = {plugin_id, *block.dependants_of([plugin_id])}
    else:
        removed = set()
    built = build_without(block, removed)
    assert built["loaded"] == []
    assert built["commands"] == [name for name in every if name not in removed]
    if mode == guidelines.LOCKED:
        assert plugin_id in built["commands"]


def _run(mode: str, plugin_id: str):
    def test() -> None:
        prove(mode, plugin_id)

    test.__name__ = f"test_{mode}_{plugin_id}"
    test.__doc__ = f"The removal run {mode}{':' + plugin_id if plugin_id else ''}."
    return test


for _run_of in guidelines.removal_matrix(the_map()):
    if _run_of.selector and _run_of.selector.startswith(HERE):
        _name = _run_of.selector[len(HERE):]
        globals()[_name] = _run(_run_of.mode, _run_of.plugin)


def test_every_run_the_map_fills_names_a_test_here():
    names = {
        run.selector[len(HERE):] for run in guidelines.removal_matrix(the_map())
        if run.selector is not None
    }
    assert names and all(callable(globals().get(name)) for name in names)


def test_a_removed_module_cannot_be_imported():
    """The exclusion holds: a build that leaves a plug-in out and then asks
    for one of its modules fails, rather than finding it anyway."""
    block = the_map()
    held = next(rel for rel in package_files() if block.holders(rel))
    owner = block.holders(held)[0].id
    env = {**os.environ, "PYTHONPATH": str(SRC)}
    blocked = [module_of(held)]
    proc = subprocess.run(
        [sys.executable, "-c", BUILD, json.dumps(blocked), json.dumps(blocked),
         json.dumps([owner])],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert proc.returncode != 0 and "is not in this build" in proc.stderr
