"""A small project whose own checks can each be made to stop something.

``tests/test_adr_044_engine_gates.py`` breaks one check at a time in it, types
the lines that are offered, and asks again. It is ``adr_044_shop``'s project
without house rules: every check blocks (``strict``), and its commands are
scripts that answer as a file beside them says.
"""

from __future__ import annotations

import io
import json
import re
import shlex
import sys
from pathlib import Path

import yaml
from adr_044_shop import Shop, git, put
from test_adr_018_docs_build import REQUIREMENTS, Fake
from test_adr_018_needs import need, needs_json
from test_domains import git_project

FAKE = """#!/bin/sh
if [ -f {stop} ]; then echo '1 failed in 0.01s'; exit 1; fi
echo '1 passed in 0.01s'
"""
COVER = """#!/bin/sh
echo '1 passed in 0.01s'
if [ -f LOW ]; then echo 'app/m.py 10 9 10%'; else echo 'app/m.py 10 0 100%'; fi
"""
HOST = "host-bench-0001"

FILES = {
    ".gitignore": ".build/\nRED\nNO_BUILD\nNO_LINT\nLOW\n.venv/\n.claude/state/\n",
    "t.sh": FAKE.format(stop="RED"),
    "b.sh": FAKE.format(stop="NO_BUILD"),
    "l.sh": FAKE.format(stop="NO_LINT"),
    "c.sh": COVER,
    "app/m.py": "x = 1\n",
    "app/other.py": "x = 1\n",
    "tests/test_m.py": "def test_m():\n    assert True\n",
}


#: Two plug-ins of a project whose removal is proven by a test: ``loose`` alone, and ``sold``,
#: which a build may leave locked because somebody buys it.
RULESET = "docs/guidelines/ruleset.yaml"
PLUGINS = {
    "version": 3, "sections": [], "rules": [],
    "plugins": {
        "owner": "user", "severity": "blocker", "evidence": "imports",
        "host": {"composition_root": ["src/main.py"], "sdk": {"surface": ["src/sdk/**"]}},
        "tiers": [{"id": "pro", "grants": ["sold.use"]}],
        "removal_test": {"selector": "tests/removal.py::{mode}-{plugin}"},
        "map": [{"id": name, "title": name.title(), "root": f"src/{name}",
                 "paths": [f"src/{name}/**"], "entry": [f"src/{name}/plugin.py"], **more}
                for name, more in (("loose", {}), ("sold", {"entitlements": ["sold.use"]}))],
    },
}


def build_with_plugins(root: Path) -> Path:
    """The same project with plug-ins, and full test runs on a schedule."""
    put(root, {RULESET: yaml.safe_dump(PLUGINS, sort_keys=False),
               **{f"src/{name}/{file}.py": "x = 1\n" for name in ("loose", "sold")
                  for file in ("plugin", "m")}})
    return build(root, guidelines={"ruleset": RULESET}, agents={
        "roles": {"judge": ["guideline-judge"]}}, methodology={
        "default": "tdd",
        "gates": {"schedule": {"cadence_days": 7, "gates": ["test.all_pass",
                                                              "coverage.meets_floor"]}}})


def build(root: Path, **more) -> Path:
    put(root, FILES)
    git_project(root, {
        "version": 1,
        "project": {"name": "bench", "ecosystems": ["python"]},
        "commands": {"test": "sh t.sh", "test_one": "sh t.sh {selector}",
                     "coverage": "sh c.sh", "coverage_one": "sh c.sh {selector}",
                     "build": "sh b.sh", "lint": "sh l.sh"},
        "methodology": {"default": "tdd"},
        "paths": {"docs": "docs/architecture", "memory": "memory"},
        "memory": {"managed": True},
        "enforcement": {"profile": "strict", "rules": {
            # What only warns even here, held so that its ways can be typed.
            "agents.design_agent_ran": "block", "item.residue_matches_status": "block",
            "session.branch_is_current": "block"}},
        **more,
    })
    git(root, "tag", "first")
    return root


PAGE = """{title}
{line}

.. comp:: {title}
   :id: {id}

.. mermaid::

   graph TD
     A-->B
"""


def page(title: str, id: str) -> str:
    return PAGE.format(title=title, line="=" * len(title), id=id)


def build_with_docs(root: Path) -> Path:
    """The same project with its docs held strictly: on levels, on short pages,
    each part of the code named, and built by a script (:class:`Documents`)."""
    put(root, {
        "docs/conf.py": "extensions = ['sphinx_needs']\n",
        "docs/requirements.txt": REQUIREMENTS,
        "docs/index.rst": "Bench\n=====\n",
        "docs/architecture/index.rst": "Architecture\n============\n\n.. toctree::\n\n   system/index\n",
        "docs/architecture/system/index.rst": page("The app", "COMP_APP"),
        "docs/decisions/index.rst": "Decisions\n=========\n\nOne page per decision record.\n",
        "docs/backlog.rst": "Backlog\n=======\n",
        "src/till/m.py": "x = 1\n",
    })
    return build(root, docs={
        "format": "sphinx", "needs": {"state": "enforced"}, "pages": {"max_lines": 60},
        "onboarding": "incremental",
        "assess": {"areas": {"from": "globs", "globs": ["src/*"]}, "sections": []},
    }, items={"backend": "sphinx_needs", "path": "docs/backlog.rst"})


class Documents:
    """The docs project's builder: what its next build holds, or how it fails."""

    def __init__(self, bench: Bench) -> None:
        self.fake = Fake(bench.root / "docs", bench.root.parent / "builder")
        self.holding()

    def holding(self, *decisions: str, linked: bool = True) -> None:
        self.fake.green(needs_json([need("COMP_APP", "comp", "architecture/system/index", 4), *(
            need(one, "dec", "decisions/x", 3, "accepted",
                 **({"implements": ["COMP_APP"]} if linked else {})) for one in decisions)]))

    def failing(self, said: str) -> None:
        self.fake.red(said)


class Bench(Shop):
    """The project with a task begun in it, on a branch of its own."""

    def __init__(self, root: Path, capsys, monkeypatch) -> None:
        for line in git(root, "worktree", "list", "--porcelain").splitlines():
            if line.startswith("worktree ") and Path(line[9:]).resolve() != root.resolve():
                git(root, "worktree", "remove", "--force", line[9:])
        super().__init__(root, capsys, monkeypatch)
        self.stand_in, self.setenv = monkeypatch.chdir, monkeypatch.setenv

    def begin(self, *, pipeline: bool = True) -> str:
        git(self.root, "checkout", "-q", "-b", "work", "master")
        started = self.json("session", "start", "task", "--base", "master")
        self.id = started["session"]["id"]
        if pipeline:
            self.ok("pipeline", "start", "--task", "t")
        return self.id

    def json(self, *argv: str) -> dict:
        _code, text = self.run(*argv, "--json")
        assert "{" in text, f"{shlex.join(argv)}\n{text}"
        return json.JSONDecoder().raw_decode(text[text.index("{"):])[0]

    # -- what a check says ---------------------------------------------------------------

    def asked(self, check: str) -> dict:
        """``check``'s verdict, with its choices where it stops something."""
        (verdict,) = self.json("check", check)["verdicts"]
        return verdict

    def ways(self, check: str) -> dict[str, dict]:
        (choices,) = self.asked(check)["choices"]
        return {way["id"]: way for way in choices["offers"]}

    def follow(self, fixes, line: str, **filled: str) -> None:
        """Type one of ``fixes``, its open places filled in."""
        (found,) = [fix for fix in fixes if fix.partition("  #")[0].strip() == line]
        typed = found.partition("  #")[0].strip()
        for name, value in filled.items():
            typed = typed.replace(f"<{name}>", shlex.quote(value))
        code, text = self.typed(typed)
        assert code == 0, f"{typed}\n{text}"

    # -- the host --------------------------------------------------------------------------

    def bound(self) -> None:
        """The task's conversation is the one the hooks hear."""
        self.ok("session", "adopt", HOST, "--id", self.id)

    def hook(self, event: str, **body) -> dict:
        stdin, sys.stdin = sys.stdin, io.StringIO(json.dumps(
            {"session_id": HOST, "cwd": str(Path.cwd()), **body}))
        try:
            self._capsys.readouterr()
            assert self.run("hook", event)[0] == 0
        finally:
            sys.stdin = stdin
        return json.loads(self.last or "{}")

    def run(self, *argv: str) -> tuple[int, str]:
        code, text = super().run(*argv)
        self.last = text
        return code, text

    def told(self, answer: dict) -> str | None:
        """Why a tool call was refused, or a turn may not end; ``None`` where it may."""
        if answer.get("decision") == "block":
            return str(answer["reason"])
        said = answer.get("hookSpecificOutput", {})
        return (str(said["permissionDecisionReason"])
                if said.get("permissionDecision") in ("deny", "ask") else None)

    def edits(self, path: str, text: str = "x = 2\n") -> str | None:
        return self.told(self.hook("pre-tool-use", tool_name="Write", tool_input={
            "file_path": str(self.root / path), "content": text}))

    def types(self, command: str) -> str | None:
        return self.told(self.hook("pre-tool-use", tool_name="Bash",
                                   tool_input={"command": command}))

    def ends_its_turn(self) -> str | None:
        return self.told(self.hook("stop"))

    def refusal(self, check: str, said: str | None) -> dict:
        """What ``check`` said of a call the host asked about, as :meth:`asked` has it."""
        mark = f"[BLOCK] {check}:"
        if said is None or mark not in said:
            return {"ok": True, "skipped": False, "level": "block", "fixes": []}
        mine = said.split(mark, 1)[1].split("\n[", 1)[0]
        return {"ok": False, "skipped": False, "level": "block",
                "fixes": re.findall(r"^ +try: (.*)$", mine, re.MULTILINE)}

    # -- a task with a copy of its own -----------------------------------------------------

    def in_its_copy(self, **files: str) -> Path:
        """The task in a worktree of its own, its work committed there."""
        self.begin()
        self.ok("session", "isolate", "--execute")
        tree = Path(self.json("session", "status", "--id", self.id)["session"]["worktree"])
        self.stand_in(tree)
        self.ok("session", "transition", "working")
        put(tree, files or {"app/m.py": "x = 2\n"})
        git(tree, "add", "-A")
        git(tree, "commit", "-qm", "two")
        return tree

    def ran_to_its_end(self) -> None:
        self.ok("pipeline", "advance", "committed", "--force", "--reason", "r")

    def settle(self, settings: dict) -> None:
        """The project's own settings changed on its main branch."""
        path = self.root / ".claude/invariant.yaml"
        path.write_text(yaml.safe_dump(
            {**yaml.safe_load(path.read_text(encoding="utf-8")), **settings}), encoding="utf-8")
        git(self.root, "commit", "-qam", "settings")
