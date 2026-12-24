"""A small program in place of a Claude window, for ADR-046's rehearsal.

    python window_program.py window <folder> <entry> <ref> <host> <life>   a task's window
    python window_program.py next <folder> <order>...                      a finished one's hand-over

It runs invariant's own commands, in invariant's own state root, as an agent would: the session,
its worktree, the edits through the host's hook, the patches, the landing. What each task does is said in
``<folder>/tasks.json``. Everything that would reach outside is replaced by :func:`install`, which the
rehearsal's own process calls too: a window that opens is this program, one that ends is ended by the
number written down when it began, and nothing is typed, shown or measured.

A window ends itself when the rehearsal opens the gate ``over``, and after ``LIFE_SECONDS`` whatever
happens, so none can be left behind.
"""

from __future__ import annotations

import contextlib
import dataclasses
import io
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

LIFE_SECONDS = 1200
#: Every wait of minutes, in seconds of the rehearsal.
START_GAP, READ, GONE, POLL = 0.4, 0.8, 1.0, 0.2


class Outside:
    """The folder the rehearsal's processes share: the tasks, the gates, who was started."""

    def __init__(self, folder: Path) -> None:
        self.folder = Path(folder)

    @property
    def tasks(self) -> dict:
        return json.loads((self.folder / "tasks.json").read_text())

    def note(self, name: str, **said) -> None:
        with (self.folder / f"{name}.jsonl").open("a") as out:
            out.write(json.dumps({"at": time.time(), "pid": os.getpid(), **said}) + "\n")

    def notes(self, name: str) -> list[dict]:
        path = self.folder / f"{name}.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def open_gate(self, name: str) -> None:
        (self.folder / f"gate-{name}").touch()

    def waits_for(self, name: str) -> None:
        while not (self.folder / f"gate-{name}").exists():
            if (self.folder / "gate-over").exists():
                raise SystemExit(0)  # the rehearsal is over: every window goes by itself
            time.sleep(POLL)

    def host_of(self, pid: int) -> str | None:
        return next((w["host"] for w in reversed(self.notes("windows")) if w["window"] == pid), None)

    def opens(self, entry: str, ref: str, host: str, life: int, prompt: str = "",
              where: str | None = None) -> dict:
        """A window: this program, its number written down."""
        (self.folder / f"prompt-{host}").write_text(prompt)
        done = self._start("window", entry, ref, host, str(life), where=where)
        self.note("windows", window=done.pid, host=host, entry=entry, ref=ref, life=life,
                  looks=prompt.startswith("Several tasks"))
        return {"name": f"example-{ref}-{entry}", "pid": done.pid}

    def _start(self, *argv: str, where: str | None = None) -> subprocess.Popen:
        env = {k: v for k, v in os.environ.items()
               if k not in ("INVARIANT_SESSION_ID", "INVARIANT_HANDOFF", "CLAUDE_PID",
                            "INVARIANT_HOST_SESSION_ID")}
        log = (self.folder / "output.log").open("a")
        done = subprocess.Popen(
            [sys.executable, __file__, argv[0], str(self.folder), *argv[1:]], env=env, cwd=where,
            stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
        STARTED.append(done)
        return done

    def hands_over(self, argv: list[str]) -> None:
        self.note("handovers", started=self._start("next", *argv).pid)

    def ends(self, pid: int) -> None:
        """End one window, by the number that was written down."""
        assert any(w["window"] == pid for w in self.notes("windows"))
        os.kill(pid, signal.SIGTERM)


#: What this process started, so that it can be waited for: a child nobody waits for looks alive.
STARTED: list[subprocess.Popen] = []


def installed(outside: Outside):
    """invariant's command line with everything that reaches outside replaced."""
    from invariant.cli import host_close, session_next
    from invariant.cli import main as cli
    from invariant.core.room import NORMAL, Reading
    from invariant.hosts import claude_code_launch as launch
    from invariant.oracle import batchstep, chainstep
    from invariant.oracle.closehost import HostSeams
    from invariant.oracle.scan import ScanCache, pid_exists
    from invariant.oracle.usage import PlanUsage

    batchstep.START_GAP_SECONDS, batchstep.READ_SECONDS = START_GAP, READ
    chainstep.GONE_SECONDS, chainstep.REOPEN_DELAYS = GONE, (GONE, 3.0, 6.0)
    chainstep.ENDING_GRACE_SECONDS = 5

    def alive(pid) -> bool:
        for child in STARTED:
            child.poll()
        return pid_exists(pid)

    def seams() -> HostSeams:
        return HostSeams(
            records=list, alive=alive, terminate=outside.ends, in_terminal=lambda pid: False,
            facts=lambda pid: SimpleNamespace(
                is_host=True, start="then", tty=None) if alive(pid) else None,
            close_tab=lambda tty: ("closed_tab", ""), self_closing=lambda pid: True)

    class Starter:
        def process_name(self, pid):
            return "claude" if outside.host_of(pid) else None

        def close(self, pid, delay):
            raise AssertionError("no window is ended this way in a batch")

        def hand_over(self, order):
            outside.hands_over(order.argv())

    class Notes:
        def notify(self, notice):
            outside.note("notices", title=notice.title, text=notice.message,
                         sound=bool(notice.sound))

    class NoProbe:
        def host_processes(self):
            return []

    def hands(index):
        real = REAL_HANDS(index)

        def start(key, label, prompt, entry):
            life = sum(w["entry"] == entry for w in outside.notes("windows"))
            return outside.opens(entry, label, f"host-{entry.lower()}-{life}", life, prompt)

        def resume(key, cwd, host, label, line, entry):
            life = sum(w["entry"] == entry for w in outside.notes("windows"))
            return outside.opens(entry, label, host, life, line, where=cwd)

        return dataclasses.replace(real, start=start, resume=resume, nudge=None)

    REAL_HANDS = cli._real_chain_hands
    launch.ClaudeCodeProbe = NoProbe
    host_close.claude_code_seams = seams
    session_next.HandOver.__init__.__defaults__ = (POLL, *session_next.HandOver.__init__.
                                                   __defaults__[1:])
    for name, value in {
        "_chain_hands": hands, "_oracle_host_seams": seams, "_handoff_closer": Starter,
        "_oracle_notifier": Notes, "_hand_over_probe": lambda: outside.host_of,
        "_oracle_names_in_use": set, "_oracle_cache": lambda: ScanCache(),
        "_chain_typer": lambda: (lambda tty, text: ("failed", "no window is typed into here")),
        "_machine_reading": lambda: Reading(0.2, NORMAL),
        "_oracle_plan_usage": lambda index: lambda: PlanUsage(1.0, None, 1.0, None, time.time()),
        "_attention_process_lookup": lambda: lambda pid: None,
    }.items():
        setattr(cli, name, value)
    return cli


# -- one task's window ----------------------------------------------------------------------


@dataclasses.dataclass
class Said:
    code: int
    out: str
    err: str

    @property
    def json(self):
        return json.loads(self.out)


class Agent:
    """What the task's agent does, by its row in ``tasks.json``."""

    def __init__(self, outside: Outside, cli, entry: str, ref: str, host: str, life: int) -> None:
        self.outside, self.cli, self.entry, self.host, self.life = outside, cli, entry, host, life
        self.does = outside.tasks[ref]
        self.ref, self.root = ref, Path(outside.tasks["root"])
        self.name = f"{ref}-{entry}"
        os.environ.update(CLAUDE_PID=str(os.getpid()), INVARIANT_HOST_SESSION_ID=host,
                          CLAUDE_PROJECT_DIR=str(self.root))
        self.prompt = (outside.folder / f"prompt-{host}").read_text()

    # -- the commands -------------------------------------------------------------------------

    def run(self, where: Path, *argv: str, stdin: str = "") -> Said:
        out, err = io.StringIO(), io.StringIO()
        os.chdir(where)
        sys.stdin = io.StringIO(stdin)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = self.cli.main(list(argv))
        self.outside.note("commands", entry=self.entry, argv=argv, code=code)
        return Said(code, out.getvalue(), err.getvalue())

    def must(self, where: Path, *argv: str, stdin: str = "") -> Said:
        said = self.run(where, *argv, stdin=stdin)
        assert said.code == 0, (self.ref, argv, said)
        return said

    def hook(self, event: str, **more) -> dict:
        body = {"session_id": self.host, "cwd": str(Path.cwd()), **more}
        return self.must(Path.cwd(), "hook", event, stdin=json.dumps(body)).json

    def git(self, *argv: str) -> str:
        return subprocess.run(["git", *argv], cwd=self.tree, check=True, capture_output=True,
                              text=True).stdout.strip()

    # -- a task from start to end --------------------------------------------------------------

    def works(self) -> None:
        os.chdir(self.root)
        self.hook("user-prompt-submit", prompt="go on")
        if self.life and self.does.get("dies"):
            named = re.search(r"invariant session resume (.+) first", self.prompt)
            assert named, self.prompt
            self.must(self.root, "session", "resume", named[1])
            self.tree = self._tree()
        else:
            self.sid = f"s{self.entry.lower()}{self.life}"
            self.must(self.root, "session", "start", self.name, "--id", self.sid)
            if self.prompt.startswith("Several tasks") and not self._looks():
                return
            if self.does.get("stays"):
                self.outside.waits_for("never")
            self.must(self.root, "session", "isolate", "--execute", "--id", self.sid)
            self.tree = self._tree()
            self.must(self.tree, "session", "transition", "working")
            self.must(self.tree, "pipeline", "start", "--task", self.ref)
            self._builds()
        self._lands()

    def _looks(self) -> bool:
        """Say its files before anything else, as its first prompt has it; whether it goes on."""
        says = self.does["says"]
        argv = says if says else ["--unknown", "--why", "nobody can tell"]
        while True:
            answer = self.run(self.root, "session", "parts", *argv, "--id", self.sid, "--json")
            if answer.json["answer"] != "not yet":
                self.outside.note("looks", entry=self.entry, answer=answer.json["answer"])
                return answer.code == 0

    def _tree(self) -> Path:
        self.sid = f"s{self.entry.lower()}0" if self.does.get("dies") else self.sid
        listed = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=self.root,
                                check=True, capture_output=True, text=True).stdout.splitlines()
        return next(Path(line.removeprefix("worktree ")) for line in listed
                    if line.startswith("worktree ") and line.endswith(f"-{self.sid}"))

    def _builds(self) -> None:
        if self.does.get("then says"):
            self.must(self.tree, "session", "parts", *self.does["then says"])
        for name in self.does["edits"]:
            self._edits(name)
        for item_type, title in self.does.get("files", ()):
            self.must(self.tree, "item", "new", item_type, "--title", title)
        if self.does.get("asks"):
            self.must(self.tree, "session", "report", "--outcome", "needs-user", "--note",
                      "which of the two?")
            self.hook("stop", stop_hook_active=True)
            self.outside.waits_for("answer")
            self.hook("user-prompt-submit", prompt="the second one")
            self.must(self.tree, "session", "report", "--outcome", "working")
        if self.does.get("dies"):
            os._exit(9)

    def _edits(self, name: str) -> None:
        """One more line in ``name``, asked for first where another task has the file."""
        call = {"tool_name": "Edit", "tool_input": {"file_path": str(self.tree / name)}}
        out = self.hook("pre-tool-use", **call).get("hookSpecificOutput", {})
        refused = out.get("permissionDecision") == "deny"
        if refused:
            assert "session.shared_file_asked" in out["permissionDecisionReason"], out
            self.must(self.tree, "session", "patch", "ask", name, "--why", "one more line")
        path = self.tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = path.read_text().splitlines(True) if path.exists() else []
        at = self.does.get("at", len(lines))
        path.write_text("".join([*lines[:at], f"by {self.ref}\n", *lines[at:]]))
        self.hook("post-tool-use", **call)
        if refused:
            self.must(self.tree, "session", "patch", "offer")

    def _takes(self) -> bool:
        """Take each change that was sent; whether all it is to get are in."""
        said = self.must(self.tree, "session", "patch", "list", "--json").json["patches"]
        for patch in said:
            if patch["state"] == "offered" and patch["holder"] == self.entry:
                self.must(self.tree, "session", "patch", "apply", patch["id"])
        return sum(p["state"] in ("applied", "offered") and p["holder"] == self.entry
                   for p in said) >= self.does.get("takes", 0)

    def _tested(self) -> None:
        self.must(self.tree, "pipeline", "test", "--selector=tests/test_app.py")

    def _lands(self) -> None:
        while not self._takes():
            time.sleep(POLL)
        if self.does.get("gate"):
            self.outside.waits_for(self.does["gate"])
        self.git("add", "-A")
        self.git("commit", "-qm", f"the work of {self.ref}")
        self._tested()
        self.must(self.tree, "session", "brief", "met")
        while self.run(self.tree, "session", "turn", "--wait", "0.05").code:
            time.sleep(POLL)
        if self.run(self.tree, "session", "sync").code:
            # Both added at one place of the backlog, a common file: the later one keeps both.
            attributes = self.root / ".git" / "info" / "attributes"
            attributes.parent.mkdir(exist_ok=True)
            attributes.write_text("docs/backlog/** merge=union\n")
            self.must(self.tree, "session", "sync")
        if self.run(self.tree, "check", "session.tested_as_landed").code:
            self._tested()
        self.must(self.tree, "session", "review")
        self.must(self.root, "session", "merge", "--id", self.sid)
        self.outside.note("landed", entry=self.entry, ref=self.ref)
        self.hook("stop", stop_hook_active=True)
        self.must(self.root, "session", "teardown", "--id", self.sid)


def main(argv: list[str]) -> int:
    signal.alarm(LIFE_SECONDS)
    verb, folder, *rest = argv
    outside = Outside(Path(folder))
    cli = installed(outside)
    if verb == "next":
        from invariant.cli import session_next

        code = session_next.main(rest)
        for child in STARTED:
            child.poll()
        return code
    entry, ref, host, life = rest
    try:
        Agent(outside, cli, entry, ref, host, int(life)).works()
    except (Exception, SystemExit) as exc:
        if getattr(exc, "code", 1):  # a command line that was refused leaves this way too
            outside.note("broken", entry=entry, error=repr(exc))
        raise
    outside.waits_for("never")  # an open window, until it is ended
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
