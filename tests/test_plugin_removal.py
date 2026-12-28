"""invariant's removal harness (ADR-033 D3, D15, D16; DEC_ADR_033_I7).

The plugins map names this file as its removal test:
``tests/test_plugin_removal.py::test_{mode}_{plugin}``. One test is generated
per run the map's matrix fills (``core/guidelines.removal_matrix``), so each
filled selector is an exact node id: ``test_absent_<id>``,
``test_locked_<id>``, ``test_resolved_<id>`` and, with ``{plugin}`` empty,
``test_empty_``.

Each run is a fresh interpreter, so what one run removes cannot leak into
another:

- ``absent``: the plug-in and its transitive dependants (through
  ``requires`` and ``extends``) are left out of the build. Their modules are
  excluded from its inputs (importing one fails), every other module of the
  package is imported, and the composition root builds its parser without
  their registration (``build_parser(without=...)``). The parser's commands
  are then every group less the removed ones.
- ``resolved`` (a plug-in another one requires, ADR-033 D28): the plug-in's
  code is in the build (its modules import) and its registration is off (its
  group is not in the parser); the plug-ins that extend it, and their
  dependants, are left out as ``absent`` leaves them out. Every other group
  is in the parser.
- ``locked``: built in with nothing granted. invariant has no entitlement
  port, so its locked build is its present one: everything imports and the
  group is in the parser.
- ``empty``: every plug-in left out: the host's modules import and the parser
  builds with none of the plug-ins' groups.

A feature of the Oracle's app has two halves (ADR-045 D14, D15,
DEC_ADR_045_I4B), and no command of its own:

- In the engine its modules cannot be imported and its line in
  ``_ORACLE_FEATURES`` is gone. ``oracle web`` and ``oracle web --wait`` then
  run as they are, up to the socket and back, today's page is asked and so is
  the router for each route, what leads to a conversation is asked where it
  leads, and ``doctor``'s web rows are read. Only what lies
  outside the process is stood in for, by the package's own recorders.
- In the app ``run.mjs without <id>`` copies it without the feature's folder,
  type-checks the copy and builds it; ``empty`` leaves out all of them and
  runs the tests that are left. A Mac without Node skips this half, once the
  engine's has passed. ``locked`` reads what the app in the package was built
  with.

The proof is the build's. The rest of the suite runs where it always runs,
scoped per change and whole on the daily sweep, never inside a removal run
(ADR-010 D10).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from invariant.cli import main as cli_main
from invariant.cli.main import build_parser
from invariant.core import guidelines
from invariant.core.manifest import Manifest
from invariant.core.rules import RuleContext, load_ruleset
from invariant.oracle.appfiles import shipped
from invariant.oracle.contract import FEATURES

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "src"
PACKAGE = SRC / "invariant"
#: What this file's node ids start with in a filled selector.
HERE = f"{Path(__file__).resolve().relative_to(REPO).as_posix()}::"

#: Where the app's features have their folders.
APP = "oracle-app/"

#: Run in a fresh interpreter: block the removed modules, import every
#: other one, build the parser without the removed groups, then serve the
#: app without the removed features' lines and ask doctor about it, and say
#: what there was of all three.
BUILD = r"""
import argparse, importlib, importlib.abc, json, sys

blocked, modules, without, gone = (json.loads(arg) for arg in sys.argv[1:5])


class Removed(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name in blocked or any(name.startswith(b + ".") for b in blocked):
            raise ModuleNotFoundError(f"{name} is not in this build", name=name)
        return None


sys.meta_path.insert(0, Removed())
for name in modules:
    importlib.import_module(name)
import threading
from invariant.cli import main as cli
from invariant.oracle import slots
from invariant.oracle.contract import FEATURES
from invariant.oracle.devices import COOKIE_NAME, DeviceStore
from invariant.oracle.home import oracle_home
from invariant.oracle.launchd import WEB_LABEL, recording_installer
from invariant.oracle.notify import RecordingNotifier
from invariant.oracle.talk import RecordingTalk
from invariant.oracle.tls import RecordingIssuer
from invariant.oracle.web import RecordingWeb, Request

parser = cli.build_parser(without=without)
(action,) = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]

for name in gone:
    del cli._ORACLE_FEATURES[name]
web, notifier, talk, issuer = RecordingWeb(), RecordingNotifier(), RecordingTalk(), RecordingIssuer()
web.addresses = ["100.64.0.4"]
agents = recording_installer(oracle_home() / "LaunchAgents")
page = recording_installer(agents.agents_dir, label=WEB_LABEL, run=agents.run)
cli._oracle_web_addresses = lambda: lambda: list(web.addresses)
cli._oracle_web_server = lambda: web.factory
cli._oracle_web_wait = lambda: web.wait
cli._oracle_web_certificates = lambda: issuer
cli._oracle_notifier = lambda: notifier
cli._oracle_talk = lambda: talk
cli._oracle_windows = lambda: None
cli._oracle_installer, cli._oracle_web_installer = (lambda: agents), (lambda: page)

assert cli._project_index().list() == []  # so the real builder of documents finds none

made, make = [], cli._oracle_features
cli._oracle_features = lambda parts: made.append(make(parts)) or made[-1]
devices = DeviceStore(oracle_home())
token = devices.redeem(devices.issue("phone", ttl=300).code)[1]
served = []
for wait in (False, True):
    # What the parser hands the command, which is the host's: its group may be gone.
    assert cli.cmd_oracle_web(argparse.Namespace(
        port=7341, wait=wait, allow_loopback=False)) == 0, wait
    app = web.servers[-1].app
    router = app.front._routes

    def answers(r):
        return bool(router.find(r.method, r.path.replace("<", "").replace(">", "")))

    served.append({
        "features": [feature.id for feature in made[-1]],
        "today": app.handle(Request("GET", "/", {
            "host": "100.64.0.4:7341", "cookie": f"{COOKIE_NAME}={token}"}, b"")).status,
        "answering": sorted(feature.owner for feature in FEATURES
                            if feature.owner and all(map(answers, feature.routes))),
        "left over": [r.path for feature in FEATURES if feature.owner in gone
                      for r in feature.routes if answers(r)],
        "a conversation": [slots.leads(made[-1], slots.conversation("k")),
                           cli._app_addresses().conversation("k")],
        "at work": [t.name for t in threading.enumerate() if t is not threading.main_thread()]})
assert cli.cmd_oracle_install(argparse.Namespace(
    web=True, port=None, interval=None, dry_run=False)) == 0
print()
print(json.dumps({
    "commands": list(action.choices),
    "served": served,
    "doctor": [[label, ok] for label, ok, _said in cli._oracle_web_checks(set())
               if label in ("oracle library search", "oracle speech") or label in gone],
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


def every_feature() -> list[str]:
    """What the composition root puts the app's half in the engine together
    from: the plug-ins' and the host's own."""
    return list(cli_main._ORACLE_FEATURES)


def of_the_app(block: guidelines.PluginMap) -> set[str]:
    return {p.id for p in block.plugins if (p.root or "").startswith(APP)}


def modules_of(block: guidelines.PluginMap, ids: set[str]) -> list[str]:
    """The package's modules the plug-ins ``ids`` hold."""
    return sorted(
        module_of(rel) for rel in package_files()
        if any(p.id in ids for p in block.holders(rel))
    )


def build_without(
    block: guidelines.PluginMap, removed: set[str], unregistered: set[str] = frozenset(),
) -> dict:
    """The build with ``removed`` plug-ins left out and ``unregistered`` ones
    built in with their registration off, run in a fresh interpreter. A
    feature that could not be made, begun or ended is said there on stderr,
    and fails it."""
    ours = of_the_app(block)
    blocked = modules_of(block, removed)
    modules = [name for name in map(module_of, package_files()) if name not in blocked]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(SRC), *filter(None, [os.environ.get("PYTHONPATH")])]
    )}
    proc = subprocess.run(
        [sys.executable, "-c", BUILD, json.dumps(blocked), json.dumps(modules),
         json.dumps(sorted((removed | unregistered) - ours)), json.dumps(sorted(removed & ours))],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0 and "invariant: oracle-" not in proc.stderr, proc.stderr
    return json.loads(proc.stdout.splitlines()[-1])


def app_without(gone: set[str], *, whole: bool = False) -> list[str]:
    """The plug-ins of the app built without ``gone``, or, ``whole``, without
    any and with the tests that are left run."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("the engine's half is proven; no Node here to build the app with")
    words = ["--all", "--tests"] if whole else sorted(gone)
    proc = subprocess.run([node, "oracle-app/scripts/run.mjs", "without", *words],
                          cwd=REPO, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return json.loads(proc.stdout.splitlines()[-1])["plugins"]


def served_with(left: list[str]) -> dict:
    """What a run of ``oracle web`` comes to with the features ``left``: made,
    today's page answering, every route of theirs and none of another's, a card
    and a notice leading to a conversation's own screen where it is there, and else
    no card doing so and a notice to the front, and nobody at work any more once it is over."""
    own = "oracle-sessions" in left
    return {"features": left, "today": 200, "at work": [], "left over": [],
            "a conversation": ([True, "/app/conversation/?of=k"] if own else [False, "/"]),
            "answering": sorted(f.owner for f in FEATURES if f.owner in left)}


def doctor_with(left: list[str]) -> list[list]:
    """``doctor``'s rows about the app: the library's own, and speaking, the host's."""
    library = [["oracle library search", True]] if "oracle-documents" in left else []
    return [*library, ["oracle speech", True]]


def prove(mode: str, plugin_id: str) -> None:
    block = the_map()
    every = every_command()
    unregistered: set[str] = set()
    if mode == guidelines.EMPTY:
        removed = {p.id for p in block.plugins}
    elif mode == guidelines.ABSENT:
        removed = {plugin_id, *block.dependants_of([plugin_id])}
    elif mode == guidelines.RESOLVED:
        removed = set(block.extenders_of(plugin_id))
        unregistered = {plugin_id}
    else:
        removed = set()
    built = build_without(block, removed, unregistered)
    assert built["loaded"] == []
    assert built["commands"] == [
        name for name in every if name not in removed | unregistered
    ]
    left = [name for name in every_feature() if name not in removed]
    assert built["served"] == [served_with(left)] * 2
    assert built["doctor"] == doctor_with(left)
    ours, in_package = of_the_app(block), shipped()
    assert in_package is not None and set(in_package.plugins) == ours
    if mode == guidelines.LOCKED:
        assert plugin_id in (left if plugin_id in ours else built["commands"])
    if mode == guidelines.RESOLVED:
        assert modules_of(block, {plugin_id}), f"{plugin_id} holds no module to build"
    if removed & ours:
        in_the_app = app_without(removed & ours, whole=mode == guidelines.EMPTY)
        assert in_the_app == [name for name in in_package.plugins if name not in removed]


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


def test_the_map_owes_a_resolved_run_for_a_required_plugin():
    """init requires configure, so configure is proven buildable with its
    command off (ADR-033 D28, ruling 28)."""
    keys = {run.key for run in guidelines.removal_matrix(the_map())}
    assert "resolved:configure" in keys
    assert callable(globals().get("test_resolved_configure"))


def test_a_feature_of_the_app_is_proven_in_both_its_halves(monkeypatch):
    """Without Node the engine's half still ran before anything is skipped, and
    the app is asked for only where a feature of it is gone."""
    block, asked = the_map(), []
    ours = of_the_app(block)
    assert ours and all(modules_of(block, {plugin_id}) for plugin_id in ours)

    def built(gone: str | None = None) -> dict:
        left = [name for name in every_feature() if name != gone]
        return {"commands": list(every_command()), "served": [served_with(left)] * 2,
                "doctor": doctor_with(left), "loaded": []}

    monkeypatch.setattr(sys.modules[__name__], "build_without",
                        lambda *_: asked.append("engine") or built("oracle-queues"))
    monkeypatch.setattr(shutil, "which", lambda _program: None)
    with pytest.raises(pytest.skip.Exception, match="the engine's half is proven"):
        prove(guidelines.ABSENT, "oracle-queues")
    monkeypatch.setattr(sys.modules[__name__], "build_without", lambda *_: built())
    prove(guidelines.LOCKED, "oracle-queues")
    assert asked == ["engine"]


def test_the_sign_offs_are_proven_absent_and_locked():
    """They ask the user for what holds an agent, so a build that leaves them out
    is one whose agents ask on today's page alone (DEC_ADR_045_I13B)."""
    keys = {run.key for run in guidelines.removal_matrix(the_map())}
    assert {"absent:oracle-signing", "locked:oracle-signing"} <= keys
    assert the_map().dependants_of(["oracle-signing"]) == ()
    assert modules_of(the_map(), {"oracle-signing"}) == [
        "invariant.oracle.signerkeys", "invariant.oracle.signoffs",
        "invariant.oracle.signoffwords"]


def test_the_tasks_and_their_conversations_are_proven_absent_and_locked():
    """A build without the feature has no module of either, answers for neither, and leads
    to a conversation as today's page has it (DEC_ADR_045_I14B, ruling 42)."""
    keys = {run.key for run in guidelines.removal_matrix(the_map())}
    assert {"absent:oracle-sessions", "locked:oracle-sessions"} <= keys
    assert the_map().dependants_of(["oracle-sessions"]) == ()
    assert modules_of(the_map(), {"oracle-sessions"}) == [
        "invariant.oracle.conversations", "invariant.oracle.leftovers", "invariant.oracle.newtalk",
        "invariant.oracle.talkwords",
        "invariant.oracle.taskcards", "invariant.oracle.tasks", "invariant.oracle.taskscreen",
        "invariant.oracle.taskwords"]
    (contract,) = [f for f in FEATURES if f.owner == "oracle-sessions"]
    assert {"/task", "/conversation", "/leftovers", "/conversation/new"} <= {
        route.path for route in contract.routes}


def test_the_settings_are_proven_absent_and_locked_with_all_their_subjects():
    """A waiting task's model and a device's alerts go with the settings: a build without
    them has no module of either and answers for neither (DEC_ADR_045_I18B)."""
    keys = {run.key for run in guidelines.removal_matrix(the_map())}
    assert {"absent:oracle-settings", "locked:oracle-settings"} <= keys
    assert modules_of(the_map(), {"oracle-settings"}) == [
        "invariant.oracle.ownalerts", "invariant.oracle.phones", "invariant.oracle.rulebook",
        "invariant.oracle.rulewords", "invariant.oracle.settings",
        "invariant.oracle.settingturns", "invariant.oracle.taskmodel"]
    (contract,) = [f for f in FEATURES if f.owner == "oracle-settings"]
    assert {"/settings/task", "/alerts"} <= {route.path for route in contract.routes}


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
         json.dumps([owner]), "[]"],
        cwd=REPO, env=env, capture_output=True, text=True, check=False,
    )
    assert proc.returncode != 0 and "is not in this build" in proc.stderr
