"""One small project that every way of checking a guideline can stop.

Each case of :data:`CASES` breaks one rule in a folder of its own, so a gate
names that rule alone. ``tests/test_adr_044_blocked.py`` runs the real commands
in it. The project is built once a module, and :class:`Shop` puts it back to
its first commit before each test.
"""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import yaml
from test_domains import git_project

from invariant.cli.main import main
from invariant.core.manifest import Manifest

RULESET = "docs/guidelines/ruleset.yaml"
KNOWN = "docs/guidelines/known.txt"
REGISTRY = "docs/guidelines/duplication.yaml"
GATES = ("guidelines.mechanical_clean", "guidelines.verdicts_complete",
         "guidelines.blocking_verdicts")
NOTE = "Billing is reached past its front."

FAKE_TEST = """#!/bin/sh
if [ -f RED ]; then echo '1 failed in 0.01s'; exit 1; fi
echo '1 passed in 0.01s'
"""


def _rule(rule_id, title, folder, check, **more) -> dict:
    return {
        "id": rule_id, "section": "shop", "title": title, "statement": "It holds.",
        "severity": "blocker", "phases": ["design", "review", "landing"],
        "applies_to": [folder], "check": check, **more,
    }


RULES = [
    _rule("shop.no-print", "No printing", "app/**", {
        "kind": "pattern", "engine": "regex", "in": "code", "match": r"\bprint\("}, owner="user"),
    _rule("shop.no-ignore", "No silenced lints", "lib/**", {
        "kind": "pattern", "engine": "markers", "markers": ["suppression"]}),
    _rule("shop.core-alone", "The core stands alone", "kern/**", {
        "kind": "boundary", "engine": "imports", "forbid": ["tools/**"]}),
    _rule("shop.fits", "The shape is kept", "fit/**", {
        "kind": "boundary", "engine": "fitness", "test": "tests/test_shape.py"}),
    _rule("shop.api-told", "The interface is written down", "api/**", {
        "kind": "cochange", "form": "pair", "when": {"change": "any"},
        "then": {"all_of": ["docs/api.md"]}}),
    _rule("shop.no-twins", "No known twin is left", "dup/**", {
        "kind": "cochange", "form": "registry", "registry": REGISTRY,
        "outcomes": {"contained": "blocker"}}),
    _rule("shop.has-front", "Each part has a front", "parts/**", {
        "kind": "exists", "root": "parts", "globs": ["front.py"]}),
    _rule("shop.listed", "The list is complete", "names/**", {
        "kind": "listed", "file": "names/list.txt", "entry": r"^- (?P<id>\w+)$",
        "ids": ["one", "two"]}),
    _rule("shop.seams", "Seams are kept", "judge/**", {
        "kind": "judgement", "evidence": "citation", "scope": "diff"}, owner="user"),
    _rule("shop.whole", "The file reads well", "whole/**", {
        "kind": "judgement", "evidence": "citation", "scope": "file"}),
]

PLUGINS = {
    "owner": "user", "severity": "blocker", "evidence": "imports",
    "host": {
        "composition_root": ["src/main.py"],
        "sdk": {"surface": ["src/sdk/**"], "version": "2.0.0",
                "compat_test": "tests/test_compat.py"},
    },
    "capabilities": ["network", "camera"],
    "map": [
        {"id": "loose", "title": "Loose", "root": "src/loose", "paths": ["src/loose/**"],
         "entry": ["src/loose/plugin.py"], "sdk": ">=1.0.0"},
        {"id": "ext", "title": "External", "source": {"package": "example-ext",
                                                      "version": ">=1.0.0"},
         "sdk": ">=1.0.0 <2.0.0", "capabilities": ["network"]},
    ],
}

BODY = {
    "version": 3,
    "sections": [{"id": "shop", "title": "The shop"}],
    "layers": {"owner": "user", "map": [
        {"id": "inner", "title": "Inner", "paths": ["domain/**"]},
        {"id": "outer", "title": "Outer", "paths": ["ui/**"]}]},
    "rules": RULES,
    "plugins": PLUGINS,
}

FILES = {
    ".gitignore": ".build/\nRED\n.claude/state/\n",
    "t.sh": FAKE_TEST,
    "app/m.py": "x = 1\n", "app/other.py": "x = 1\n",
    "lib/m.dart": "int x = 1;\n",
    "kern/m.py": "x = 1\n", "tools/t.py": "y = 1\n",
    "fit/m.py": "x = 1\n", "fit/n.py": "x = 1\n",
    "api/m.py": "x = 1\n", "docs/api.md": "The interface.\n",
    "dup/m.py": "x = 1\n",
    "parts/m.py": "x = 1\n",
    "names/list.txt": "- one\n", "names/m.py": "x = 1\n",
    "judge/m.py": "x = 1\n", "judge/n.py": "x = 1\n",
    "whole/m.py": "x = 1\n",
    "domain/m.py": "x = 1\n", "ui/v.py": "z = 1\n",
    "src/main.py": "x = 1\n", "src/sdk/api.py": "x = 1\n",
    "src/loose/plugin.py": "x = 1\n", "src/loose/m.py": "x = 1\n",
    REGISTRY: yaml.safe_dump({"version": 1, "entries": [
        {"id": "twin", "paths": ["dup/m.py"], "status": "open", "class": "contained"}]}),
    KNOWN: "# rule-id  path  fingerprint  count\n",
}


@dataclass(frozen=True)
class Broken:
    """One change that breaks one rule, and a later one to the same file."""

    rule: str
    write: dict[str, str]
    then: dict[str, str]
    #: The selector to record a red run of, for a rule its test answers.
    test: str | None = None


CASES = {
    "regex": Broken("shop.no-print", {"app/m.py": "x = 1\nprint(x)\n"},
                    {"app/m.py": "x = 1\nprint(x)\ny = 2\n"}),
    "markers": Broken("shop.no-ignore",
                      {"lib/m.dart": "// ignore: unused_field\nint x = 1;\n"},
                      {"lib/m.dart": "// ignore: unused_field\nint x = 1;\nint y = 2;\n"}),
    "imports": Broken("shop.core-alone", {"kern/m.py": "import tools.t\n"},
                      {"kern/m.py": "import tools.t\ny = 2\n"}),
    "fitness": Broken("shop.fits", {"fit/m.py": "x = 2\n"}, {"fit/m.py": "x = 3\n"},
                      test="tests/test_shape.py"),
    "pair": Broken("shop.api-told", {"api/m.py": "x = 2\n"},
                   {"api/m.py": "x = 3\n", "docs/api.md": "The interface, again.\n"}),
    "registry": Broken("shop.no-twins", {"dup/m.py": "x = 2\n"}, {"dup/m.py": "x = 3\n"}),
    "exists": Broken("shop.has-front", {"parts/m.py": "x = 2\n"}, {"parts/m.py": "x = 3\n"}),
    "listed": Broken("shop.listed", {"names/m.py": "x = 2\n"}, {"names/m.py": "x = 3\n"}),
    "layer": Broken("layers.inner-depends-inward", {"domain/m.py": "import ui.v\n"},
                    {"domain/m.py": "import ui.v\ny = 2\n"}),
    "plug-in imports": Broken(
        "plugins.host-imports-entry-only", {"app/other.py": "import src.loose.m\n"},
        {"app/other.py": "import src.loose.m\ny = 2\n"}),
    "declared": Broken("plugins.loose.removal-test", {"src/loose/m.py": "x = 2\n"},
                       {"src/loose/m.py": "x = 3\n"}),
    "semver": Broken("plugins.sdk-semver", {"src/sdk/api.py": "x = 2\n"},
                     {"src/sdk/api.py": "x = 3\n"}, test="tests/test_compat.py"),
}


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True,
                          text=True).stdout.strip()


def put(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def build(root: Path) -> Path:
    """The project, committed, everything it holds in order but the open entry."""
    put(root, FILES | {RULESET: yaml.safe_dump(BODY, sort_keys=False)})
    git_project(root, {
        "version": 1,
        "project": {"name": "shop", "ecosystems": ["python", "dart"]},
        "commands": {"test": "sh t.sh", "test_one": "sh t.sh {selector}"},
        "methodology": {"default": "chore"},
        "guidelines": {"ruleset": RULESET, "baseline": KNOWN},
        "enforcement": {"profile": "strict"},
    })
    git(root, "tag", "first")
    return root


class Shop:
    """The project with a task begun in it, and its commands."""

    def __init__(self, root: Path, capsys, monkeypatch) -> None:
        self.root, self._capsys = root, capsys
        monkeypatch.chdir(root)
        # A person at a terminal who says yes to what they are shown.
        monkeypatch.setattr("invariant.cli.main._stdin_is_terminal", lambda: True)
        monkeypatch.setattr("builtins.input", lambda prompt="": "y")
        git(root, "checkout", "-q", "-f", "master")
        git(root, "reset", "-q", "--hard", "first")
        git(root, "clean", "-qfdx")
        shutil.rmtree(self._records(), ignore_errors=True)
        for branch in git(root, "branch", "--format=%(refname:short)").split():
            if branch != "master":
                git(root, "branch", "-qD", branch)
        self._tasks = 0

    # -- the commands ----------------------------------------------------------------

    def run(self, *argv: str) -> tuple[int, str]:
        self._capsys.readouterr()
        code = main(list(argv))
        captured = self._capsys.readouterr()
        return code, captured.out + captured.err

    def ok(self, *argv: str) -> str:
        code, text = self.run(*argv)
        assert code == 0, f"{shlex.join(argv)}\n{text}"
        return text

    def json(self, *argv: str) -> dict:
        self._capsys.readouterr()
        main([*argv, "--json"])
        return json.loads(self._capsys.readouterr().out)

    def typed(self, line: str) -> tuple[int, str]:
        """One line of a way, its open places filled in as a person would."""
        filled = (line.replace("<who>", "owner").replace("<why>", "the release waits")
                  .replace("<signer>", "owner"))
        program, *argv = shlex.split(filled)
        assert program == "invariant", line
        return self.run(*argv)

    # -- the work --------------------------------------------------------------------

    def begin(self) -> None:
        """A task on a branch of its own, in review. The first one of a test
        is the same in every test, so it is begun once and its records are put
        back after that."""
        self._tasks += 1
        git(self.root, "checkout", "-q", "-b", f"work-{self._tasks}", "master")
        begun, records = self.root.parent / "begun", self._records()
        if self._tasks == 1 and begun.is_dir():
            shutil.copytree(begun, records)
            return
        self.ok("session", "start", f"task-{self._tasks}", "--base", "master")
        self.ok("pipeline", "start", "--task", "t")
        self.ok("pipeline", "advance", "reviewing", "--force", "--reason", "r")
        if self._tasks == 1:
            shutil.copytree(records, begun)

    def _records(self) -> Path:
        """Where the project keeps its tasks and their runs."""
        return Manifest.locate(self.root).state_root

    def change(self, files: dict[str, str], test: str | None = None) -> None:
        put(self.root, files)
        git(self.root, "add", "-A")
        if test is not None:
            self.red(test)

    def red(self, selector: str) -> None:
        (self.root / "RED").write_text("1")
        self.run("pipeline", "test", "--selector", selector)

    def land(self) -> None:
        """What landed is on the main branch, whatever stood against it."""
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "landed", "--allow-empty")
        branch = git(self.root, "rev-parse", "--abbrev-ref", "HEAD")
        git(self.root, "checkout", "-q", "master")
        git(self.root, "merge", "-q", "--ff-only", branch)
        self.ok("session", "transition", "abandoned", "--force", "--reason", "landed by hand")

    # -- what the gates say ----------------------------------------------------------

    def verdicts(self) -> list[dict]:
        return self.json("check", *GATES)["verdicts"]

    def stopped(self) -> dict[str, dict]:
        """The rules that stop the work now, each with its choices."""
        found: dict[str, dict] = {}
        for verdict in self.verdicts():
            for one in verdict.get("choices", ()):
                found.setdefault(one["case"]["rule"], one)
        return found
