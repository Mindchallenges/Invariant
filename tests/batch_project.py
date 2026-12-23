"""A repository with a batch on, and tasks in it: what ADR-046 increment 7's tests share.

Everything is what a session runs: real worktrees, the hook with a host's payload, and
invariant's own commands. The batch is switched on through the hand the command line
gives the chain step, since no command does it before increment 8.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

from test_adr_046_landing import Project, git

from invariant.cli import main as cli
from invariant.core.queue import read_queue

BODY = "".join(f"line {n}\n" for n in range(1, 21))


class Batch(Project):
    """A project whose queue runs tasks side by side."""

    def __init__(self, root, monkeypatch, on: bool = True, **manifest) -> None:
        super().__init__(root, monkeypatch, **manifest)
        for name in ("shared.py", "other.py", "third.py", "with space.py"):
            self.write(self.root, name, BODY)
        self.write(self.root, "docs/queue.json", '{"version": 1, "next": 1, "entries": []}\n')
        self.commit(self.root, "what the tasks share")
        if on:
            self.ctx.sharing.switch_on()

    @property
    def ctx(self):
        return cli.Context(cwd=self.root)

    @property
    def record(self) -> dict | None:
        return self.store.read("sharing.json")

    def entries(self) -> dict:
        return {e.id: e for e in read_queue(self.root / "docs" / "queue.json").entries}

    # -- tasks ---------------------------------------------------------------------

    def queued(self, ref: str, *parts: str) -> str:
        said = self.must(self.root, "queue", "add", ref, "--json",
                         *(["--parts", *parts] if parts else []))
        return said.json["entry"]["id"]

    def started(self, entry: str) -> str:
        """The chain starts ``entry``: its parts noted, the entry marked. Its session's id."""
        self.ctx.sharing.start(entry)
        cli._queue_of(self.ctx.manifest).begin(entry, entry)
        sid = f"s{entry.lower()}"
        ref = self.entries()[entry].ref
        self.must(self.root, "session", "start", f"{ref}-{entry}", "--id", sid)
        return sid

    def isolated(self, sid: str) -> Path:
        self.must(self.root, "session", "isolate", "--execute", "--id", sid)
        tree = next(Path(p) for p in self.worktrees() if p.endswith(f"-{sid}"))
        self.must(tree, "session", "transition", "working")
        self.must(tree, "pipeline", "start", "--task", sid)
        return tree

    def task(self, ref: str, *parts: str) -> Path:
        """A running task of the queue in its own worktree."""
        return self.isolated(self.started(self.queued(ref, *parts)))

    def by_hand(self, sid: str) -> Path:
        """A session started by hand, with no entry on the queue."""
        self.must(self.root, "session", "start", sid, "--id", sid)
        return self.isolated(sid)

    def sid(self, tree: Path) -> str:
        return tree.name.rpartition("-")[2]

    def key(self, tree: Path) -> str:
        return self.ctx.sharing.look().task_of(self.sid(tree)).key

    # -- what an agent does ---------------------------------------------------------

    def hook(self, event: str, tree: Path, name: str, tool: str = "Edit") -> dict:
        payload = {"tool_name": tool, "tool_input": {"file_path": str(tree / name)},
                   "cwd": str(tree), "session_id": f"host-{self.sid(tree)}"}
        self.monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(self.root))
        self.monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
        said = self.must(tree, "hook", event)
        return said.json.get("hookSpecificOutput", {})

    def tries(self, tree: Path, name: str) -> str | None:
        """The hook's answer to an edit of ``name``: why it is refused, or ``None``."""
        out = self.hook("pre-tool-use", tree, name)
        refused = out.get("permissionDecision") == "deny"
        return out["permissionDecisionReason"] if refused else None

    def edits(self, tree: Path, name: str, text: str) -> str:
        """An edit that is let through; what the hook says after it."""
        assert self.tries(tree, name) is None
        self.write(tree, name, text)
        return self.hook("post-tool-use", tree, name).get("additionalContext", "")

    def patch(self, tree: Path, *argv: str):
        return self.run(tree, "session", "patch", *argv)

    def patched(self, tree: Path, *argv: str) -> dict:
        """A ``session patch`` command that succeeds, as its document."""
        return self.must(tree, "session", "patch", *argv, "--json").json

    def ask(self, tree: Path, *names: str, why: str = "one more line") -> list[dict]:
        return self.patched(tree, "ask", *names, "--why", why)["patches"]

    def standing(self, patch: str) -> dict:
        return self.ctx.sharing.look().patches[patch].to_dict()

    # -- landing --------------------------------------------------------------------

    def tested(self, tree: Path, *selectors: str) -> None:
        self.must(tree, "pipeline", "test",
                  *(f"--selector={s}" for s in selectors or ("tests/test_app.py",)))

    def holds(self, tree: Path) -> str:
        """What ``session.patches_settled`` says; empty where it holds nothing."""
        said = self.run(tree, "check", "session.patches_settled")
        return "" if said.code == 0 else said.out + said.err

    def lands(self, tree: Path) -> None:
        self.must(tree, "session", "turn")
        self.must(tree, "session", "sync")
        if self.run(tree, "check", "session.tested_as_landed").code:
            self.tested(tree)
        self.must(tree, "session", "review")
        self.must(self.root, "session", "merge", "--id", self.sid(tree))


def changed_in(where: Path, rev: str = "HEAD") -> set[str]:
    """The files the commit ``rev`` changes."""
    return set(git(where, "show", "--format=", "--name-only", rev).splitlines())


def with_line(text: str, after: int, new: str) -> str:
    lines = text.splitlines(keepends=True)
    return "".join([*lines[:after], f"{new}\n", *lines[after:]])
