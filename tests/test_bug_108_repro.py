"""Repro for BUG_108 -- see the work-item entry (invariant item show BUG_108).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure marker; the assertion must then pass unchanged.

Symptom: two processes that write one session's record at once lose each
other's writes. What the second one wrote while the first was between its load
and its save is gone once that save lands.

Both writers go through the public methods the commands and hooks call. Writer
A declares a file, in this process. Writer B is a real second process on the
same temporary state root, as a parallel hook is, and makes one change of the
three kinds the entry names: a declared file, a plan entry, a binding.

The interleave is forced, not raced. A's store runs B at the moment A writes
the record, so A has loaded and has not saved.

* While the defect is live, B finishes there, and then A saves.
* Once writes are serialised, B cannot finish there. So it gets GRACE_SECONDS,
  far longer than its write takes and well inside the store's lock timeout.
  Then A saves, and B finishes after it. The bound decides nothing about the
  verdict on the live defect.

Contract: the entry's Expected line, "Concurrent writers in one session never
lose each other's writes to the session record", and DEC_ADR_046_D12.

Asserted (the symptom): what the record holds once both writers have returned
without an error. Not asserted: the suspected cause. Nothing here names a lock,
so the fix may take any route that leaves both changes on the record. A harness
failure goes through ``pytest.fail``, which the marker does not expect, so it
never reads as this defect.
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest
from test_domains import git_project

import invariant
from invariant.core.store import JsonStore
from invariant.domains.session import SessionDomain

SESSION = "s1"
RECORD = f"sessions/{SESSION}.json"
#: Longer than writer B's whole write, and well under the store's lock timeout.
GRACE_SECONDS = 3.0
#: What writer B may take in all before the test fails instead of waiting on.
BOUND_SECONDS = 30.0

#: The second writer. It says it is ready immediately before it writes, which
#: keeps the interpreter's start-up out of the grace period.
SECOND_WRITER = """
import pathlib, sys
from invariant.core.manifest import Manifest
from invariant.domains.session import SessionDomain

root, session, change = sys.argv[1:]
sessions = SessionDomain(Manifest.locate(pathlib.Path(root)))
print("ready", flush=True)
if change == "file":
    sessions.add_files(session, ["src/from_b.py"])
elif change == "plan entry":
    sessions.plan_add(session, "Deliver the part from writer B")
elif change == "binding":
    sessions.adopt_host_session(session, "host-from-b")
else:
    raise SystemExit(f"unknown change {change}")
"""

#: Whether the record holds writer B's change.
KEPT: dict[str, Callable] = {
    "file": lambda session: "src/from_b.py" in session.files,
    "plan entry": lambda session: "Deliver the part from writer B" in [
        entry["title"] for entry in session.plan],
    "binding": lambda session: session.host_session_id == "host-from-b",
}


class InterruptedStore(JsonStore):
    """Calls ``interrupt`` once, as the session's record is about to be written.

    Whichever route a writer takes, it has loaded the record by then.
    """

    def __init__(self, root: Path, interrupt: Callable[[], None]) -> None:
        super().__init__(root)
        self.interrupt: Callable[[], None] | None = interrupt

    def write(self, rel: str, data) -> None:
        if rel == RECORD and self.interrupt is not None:
            interrupt, self.interrupt = self.interrupt, None
            interrupt()
        super().write(rel, data)


def _write_at_once(m, change: str) -> None:
    """A loads the record, B makes ``change``, A saves. Both have returned."""
    second: list[subprocess.Popen] = []

    def run_second_writer() -> None:
        process = subprocess.Popen(
            [sys.executable, "-c", SECOND_WRITER, str(m.root), SESSION, change],
            cwd=m.root,
            # The same build of invariant as this test.
            env={**os.environ, "PYTHONPATH": str(Path(invariant.__file__).parents[1])},
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        second.append(process)
        if process.stdout.readline() != "ready\n":
            pytest.fail(f"writer B never reached its write: {process.communicate()[1]}")
        try:
            process.wait(GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            pass  # B is waiting for A, which only A's save can end

    try:
        SessionDomain(m, store=InterruptedStore(m.state_root, run_second_writer)).add_files(
            SESSION, ["src/from_a.py"])
        if not second:
            pytest.fail("writer A never wrote the record through its store")
        try:
            _, stderr = second[0].communicate(timeout=BOUND_SECONDS)
        except subprocess.TimeoutExpired:
            pytest.fail("writer B did not finish once writer A had")
        if second[0].returncode != 0:
            pytest.fail(f"writer B failed: {stderr}")
    finally:
        for process in second:
            process.kill()
            process.wait()


# Repro for BUG_108 -- see the work-item entry.
@pytest.mark.xfail(strict=True, raises=AssertionError,
                   reason="BUG_108 is live -- delete this marker with the fix")
@pytest.mark.parametrize("change", list(KEPT))
def test_BUG_108_what_two_processes_write_at_once_is_all_on_the_record(
        change, tmp_path, monkeypatch):
    # A host in this suite's own environment must not own the session first.
    monkeypatch.delenv("INVARIANT_HOST_SESSION_ID", raising=False)
    m = git_project(tmp_path / "proj")
    SessionDomain(m).start("two writers", session_id=SESSION)

    _write_at_once(m, change)

    session = SessionDomain(m).require(SESSION)
    lost = []
    if "src/from_a.py" not in session.files:
        lost.append("writer A's file")
    if not KEPT[change](session):
        lost.append(f"writer B's {change}")
    assert not lost, (
        f"written without an error and then gone from the session's record: {lost} "
        f"(files {session.files}, plan {session.plan}, host {session.host_session_id})")
