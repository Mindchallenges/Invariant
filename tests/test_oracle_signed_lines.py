# ruff: noqa: F811 - the fixtures imported below are named as parameters
"""The line for the Mac does what the signed plan does, or nothing (DEC_ADR_045_I13B).

A person reads the plan on the phone and types the line at the Mac, in whatever folder
they stand in. So each line is run, or read by its command's own reader, from another
project's folder, and what it would do is held against what was asked for.
"""

from __future__ import annotations

import json
import re
import shlex
from types import SimpleNamespace

import pytest
import yaml
from settings_projects import git, make
from test_adr_020_switch import make_repo, store_root
from test_adr_044_blocked import broken, built, shop  # noqa: F401 - the fixtures
from test_adr_044_signature_routes import RULE, User
from test_oracle_signed_targets import (  # noqa: F401 - the fixtures
    WHY,
    Screen,
    asked,
    user,
)

from invariant.cli import main as cli
from invariant.core import routes, settings
from invariant.core.home import user_config_path
from invariant.core.settings_values import as_typed, read
from invariant.oracle import signoffwords as words


def _asking(*given, **more):
    """A plan as the feature reads it, its lines typed as the engine has them."""
    return words.Asking(*given, for_task=routes.for_task, effort_words=str, **more)

FOLDER = re.compile(r"^cd <[^>]*> && ")


# -- a setting ----------------------------------------------------------------------------------


@pytest.fixture
def two(tmp_path, monkeypatch):
    """Two registered projects, and a third folder that is one too."""
    roots = {name: make(tmp_path / name.lower(), name) for name in ("Billing", "Website", "Other")}
    entries = [SimpleNamespace(key=f"key-{name}", name=name, root=str(root))
               for name, root in roots.items()]
    monkeypatch.setattr(cli, "_project_index", lambda: SimpleNamespace(list=lambda: entries))
    monkeypatch.chdir(roots["Billing"])
    return SimpleNamespace(roots=roots, entries=entries, who=User(monkeypatch), tmp=tmp_path)


def said(capsys, *argv) -> dict:
    capsys.readouterr()
    cli.main(["--json", *argv])
    return json.loads(capsys.readouterr().out)


#: What is typed; whether the line names the place itself, or the folder it is typed in.
CHANGES = {
    "here": (("commands.test", "make check"), "folder"),
    "a value with a dollar": (("commands.test", "echo $HOME && make 'x y'"), "folder"),
    "a value that looks like an option": (
        ("--project", "Billing", "--", "commands.test", "-n"), "named"),
    "a switch": (("session.push", "on", "--project", "Billing"), "named"),
    "a number": (("methodology.gates.coverage_min", "10", "--project", "Website"), "named"),
    "several": (("session.push", "on", "--project", "Billing", "--project", "Website"), "named"),
    "every one": (("session.push", "on", "--all-projects"), "named"),
    "your default": (("session.push", "on", "--level", "user"), "named"),
    "your default taken out": (("commands.test", "--unset", "--level", "user"), "named"),
    "taken out here": (("methodology.gates.coverage_min", "--unset"), "folder"),
    "taken out there": (
        ("methodology.gates.coverage_min", "--unset", "--project", "Website"), "named"),
    "this Mac's own": (("chain.machine_cap", "9"), "named"),
    "this Mac's own taken out": (("chain.machine_cap", "--unset"), "named"),
}


@pytest.mark.parametrize("name", CHANGES)
def test_a_settings_line_is_the_same_change(two, capsys, monkeypatch, name):
    typed, where = CHANGES[name]
    path = user_config_path()
    held = yaml.safe_load(path.read_text())
    held |= {"defaults": {"commands": {"test": "make old"},
                          "methodology": {"gates": {"coverage_min": 20}}},
             "chain": {"machine_cap": 3}}
    path.write_text(yaml.safe_dump(held))
    options, at = (list(typed), typed.index("--") if "--" in typed else len(typed))
    asked = ["config", "set", *options[:at], *WHY, *options[at:]]
    first = said(capsys, *asked)
    assert first["refused"] == "not signed yet", first
    screen = Screen(two.who.request, two.tmp, registered=lambda: two.entries)
    line = screen.found.signing.line
    assert (FOLDER.match(line) is not None) == (where == "folder"), line
    monkeypatch.chdir(two.roots["Billing" if where == "folder" else "Other"])
    program, *argv = shlex.split(FOLDER.sub("", line))
    assert program == "invariant"
    # Its digest covers the setting, the value, each file it is written in and its level.
    assert said(capsys, *argv[:2], "--dry-run", *argv[2:])["plan"] == first["plan"], line


def test_a_setting_says_how_far_it_reaches(two, capsys):
    def table(*argv):
        done = said(capsys, "config", "set", *argv, *WHY)
        assert done["refused"] == "not signed yet", done
        return Screen(two.who.request, two.tmp, registered=lambda: two.entries)

    wide = table("session.push", "on", "--level", "user")
    assert wide.table["Where"] == "this Mac, for every project without a value of its own"
    path = user_config_path()
    path.write_text(path.read_text() + "defaults:\n  commands:\n    test: make old\n")
    out = table("commands.test", "--unset", "--level", "user")
    assert out.found.does.startswith("Takes the value out, so the one below it holds again.")


def test_a_project_whose_settings_lie_in_a_store(two, capsys, monkeypatch, tmp_path):
    """Its own level there, and the one it shares."""
    root = make_repo(tmp_path / "widgets")
    monkeypatch.chdir(root)
    assert cli.main(["init", "--home", "store", "--name", "Widgets", "--yes"]) == 0
    store = store_root()
    git(store, "add", "-A")
    git(store, "-c", "user.email=t@example.invalid", "-c", "user.name=T", "commit", "-qm", "kept")
    two.entries.append(SimpleNamespace(key="key-w", name="Widgets", root=str(root)))
    for level, where in ((), "Widgets"), (("--level", "store"), (
            "Widgets, and every project that shares its store")):
        monkeypatch.chdir(two.roots["Other"])
        first = said(capsys, "config", "set", "commands.test", "make check", "--project",
                     "Widgets", *level, *WHY)
        assert first["refused"] == "not signed yet", first
        screen = Screen(two.who.request, two.tmp, registered=lambda: two.entries)
        assert screen.table["Where"].lower() == where.lower()
        _program, *argv = shlex.split(screen.found.signing.line)
        assert said(capsys, *argv[:2], "--dry-run", *argv[2:])["plan"] == first["plan"]


def test_a_store_every_project_shares_is_said_to_be_that():
    it = _asking("config set", {
        "key": "session.push", "name": "Push", "was": "Off", "becomes": "On", "typed": ["on"],
        "level": "store"}, "Ada", places=("Billing",), registered=lambda: ("Billing",))
    what = words.asked(it)
    assert {row.name: row.value for row in words.signs(what, it, None)}["Where"] == (
        "Billing, and every project that shares its store")
    assert "--level store" in what.line and "--project Billing" in what.line


@pytest.mark.parametrize("key, value", [
    ("oracle.chain.stall_after", 5400), ("oracle.chain.hours", [22, 6]),
    ("host.forbidden_models", ["haiku", "small"]), ("host.forbidden_models", []),
    ("vars", {"a": "b c"}), ("session.push", True), ("oracle.chain.daily_cap", None)])
def test_a_value_is_typed_as_its_reader_reads_it(key, value):
    found = settings.catalogue().find(key)
    (typed,) = as_typed(found, value)
    assert read(found, typed) == value
    assert as_typed(found, value, unset=True) == ["--unset"]


# -- a ruling, typed elsewhere --------------------------------------------------------------------


def test_a_ruling_typed_in_another_project_does_nothing_there(shop, asked, tmp_path, monkeypatch):
    screen = asked("guidelines", "except", RULE, "app/m.py", *WHY)
    other = make(tmp_path / "other", "Other")
    before = (other / ".claude/invariant.yaml").read_bytes()
    monkeypatch.chdir(other)
    monkeypatch.setattr(cli, "_stdin_is_terminal", lambda: True)
    code, text = shop.run(*shlex.split(screen.found.signing.line)[1:])
    assert code != 0 and "session" in text
    assert (other / ".claude/invariant.yaml").read_bytes() == before


def test_a_ruling_asked_in_no_task_names_the_folder(shop, asked, monkeypatch):
    monkeypatch.setattr(cli.Context, "current_session", lambda self, strict=True, target=None: None)
    screen = asked("guidelines", "retire", RULE, *WHY)
    assert screen.found.signing.line.startswith("cd <the project’s folder> && invariant guidelines")
    assert "Task" not in screen.table


def test_a_way_only_at_the_mac_is_of_the_same_task(shop, asked):
    broken(shop, "regex")
    screen = asked("override", RULE, *WHY)
    session = screen.request.plan["payload"]["session"]
    at_mac = [way for way in screen.found.others.open if way.at_mac]
    assert "force" in {way.id for way in at_mac}
    for way in at_mac:
        for line in way.line.splitlines():
            args = cli.build_parser().parse_args(shlex.split(re.sub(r"<[^>]*>", "x", line))[1:])
            assert args.id == session


def test_the_defaults_carry_what_they_were_asked_with(shop, asked):
    screen = asked("guidelines", "adopt", "--to", "owner")
    payload = screen.request.plan["payload"]
    assert payload["asked"] == {"layer": [], "update": []}
    given = {"layer": ["entities=core/a b/**", "adapters=x/**"], "update": ["solid.open-closed"]}
    for asked_with, line in ((given, True), (None, False)):
        what = words.asked(_asking(
            "guidelines adopt", {**payload, "asked": asked_with}, "Ada"))
        assert (what.line is not None) == line
    what = words.asked(_asking("guidelines adopt", {**payload, "asked": given}, "Ada"))
    args = cli.build_parser().parse_args(shlex.split(what.line)[1:])
    assert (args.layer, args.update, args.id) == (*given.values(), payload["session"])


def test_a_command_nobody_knows_has_no_line():
    """What it was typed with is not known, and part of it may do something else."""
    what = words.asked(_asking("something new", {}, "Ada"))
    assert what.line is None and what.no_line == words.UNKNOWN_LINE
    assert words.asked(_asking("queue add", {"model": "m"}, "Ada")).no_line == (
        words.PASSKEY_ALONE)


@pytest.mark.parametrize("identity, names, typed", [
    ("example.org/acme/billing", {"example.org/acme/billing": "My books"}, "'My books'"),
    ("example.org/acme/billing", {}, "<the project>")])
def test_a_project_is_named_as_it_is_registered(identity, names, typed):
    """Its repository may be called otherwise, and another project may have that name."""
    it = _asking("queue join", {"entry": "Q1", "joined": ["Q2"]}, "Ada",
                      registered=lambda: (names.get(identity),))
    assert words.asked(it).line == f"invariant queue join Q1 Q2 --project {typed}"
