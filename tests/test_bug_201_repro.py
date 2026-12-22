"""Repro for BUG_201 -- see the work-item entry (invariant item show BUG_201).

Red while the defect was live (proof 670d07a); the fix (ADR-038 D17 to D19)
removed its expected-failure marker and left the assertion as it was.

Observed live: the window of a chained start ended before its job was
finished, on an unpaused chain with no other window open. For about 100
minutes nothing was started and nothing was said, while the chain's status
read running.

The test drives the watcher's own path over a real project: the window is seen
alive by the real scan and its start bound to its session; then the window ends
as a window that is closed or terminated does, through the real session-end
hook (``invariant hook session-end``), and Claude Code's per-process record is
gone with the process. The real scan and ``assess`` read what that leaves, and
the real chain step judges it. Only the process facts are canned, and the hands
are recorders: no window opens.

Contract (docs/architecture/oracle.rst, "The crashed window",
DEC_ADR_038_D10): "A bound chained session whose every host is seen not alive
for 60 s, with no other Claude window in the project, no final landing (its row
is live) and no successor started after its start, is reopened". The entry: a
job whose window is gone, "however it ended, is reopened on its own
conversation within about a minute".

Asserted (the symptom): the conversations the chain reopens. Not asserted: the
suspected cause (what liveness the scan gives an ended host, or how
``_crashed`` reads it), so the fix may settle it on either side.
"""

from __future__ import annotations

from chain_shape import only
from test_adr_038_inc2 import Hands, _step
from test_oracle_attention import hook
from test_oracle_host_processes import Facts, Rec, RecordProbe
from test_oracle_scan import NOW, add_worktree, make_project, put_attention, put_session

from invariant.oracle import chainstep
from invariant.oracle.chain import Candidate, ChainSettings
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.recommend import assess
from invariant.oracle.scan import ROW_SESSION, ScanCache, scan_all

HOST = "h9"
SESSION = "s9"
PID = 4242  # the pid ``Hands.start`` says the window opened with


class _Probe(RecordProbe):
    """Canned ``ps`` facts: the one pid is a ``claude`` while its record is there."""

    def process_facts(self, pid):
        return Facts(True) if any(r.pid == pid for r in self.records) else None


def _expect(holds: bool, what: str) -> None:
    """A precondition: its failure is an error, never the expected failure."""
    if not holds:
        raise RuntimeError(f"the repro's own setup is wrong: {what}")


def test_BUG_201_an_unfinished_job_whose_window_ended_is_reopened(tmp_path, monkeypatch):
    manifest = make_project(tmp_path, "demo")
    key, root = str(manifest.state_root), str(manifest.root)
    probe = _Probe()

    def document(now: float) -> dict:
        """What one tick of the watcher hands the chain step, read afresh."""
        cache = ScanCache(probe=probe, pid_alive=lambda pid: any(
            r.pid == pid for r in probe.records))
        return assess(scan_all(ProjectIndex(oracle_home()), clock=lambda: now, cache=cache), now)

    # A chained start opens a window; its session binds and is at work.
    hands = Hands()
    ledger_home = tmp_path / "home"
    ledger_home.mkdir()
    step, _ = _step(ledger_home, hands)
    step.start_now(key, "demo", root, Candidate("queue", "IDEA_1", entry="Q1"),
                   ChainSettings(), NOW)
    worktree = add_worktree(manifest, "job")
    put_session(manifest, id=SESSION, name="job", state="working", worktree=str(worktree),
                branch="session/job", origin=root, host_session_id=HOST, heartbeat=NOW)
    put_attention(manifest, HOST, pid=PID, turn="running")
    probe.records = [Rec(HOST, PID, name="demo-IDEA_1", cwd=str(worktree), started=NOW)]
    step.step(document(NOW + 30), NOW + 30)
    current = only(step.current(key))
    _expect(current is not None and current.get("session") == SESSION, "the start is not bound")

    # The window ends before the job does: its hook runs, its process record goes.
    monkeypatch.chdir(manifest.root)
    _expect(hook("session-end", {"session_id": HOST})[0] == 0, "the session-end hook failed")
    probe.records = []
    gone = document(NOW + 100)
    [row] = [r for p in gone["projects"] for r in p["rows"] if r["kind"] == ROW_SESSION]
    [host] = row["hosts"]
    _expect(host["attention"]["ended"] is True and host["alive"] is not True,
            f"the window did not end: {host}")

    # The chain sees it gone, and still gone a minute later.
    step.step(gone, NOW + 100)
    later = NOW + 100 + chainstep.GONE_SECONDS
    step.step(document(later), later)

    reopened = [call[3] for call in hands.calls if call[0] == "resume"]
    assert reopened == [HOST], (
        f"the chain reopened {reopened or 'nothing'} for the unfinished job whose window ended "
        f"{chainstep.GONE_SECONDS} s ago; its host reads alive={host['alive']}, "
        f"pid={host['pid']}, ended={host['attention']['ended']}, and the start is still "
        f"followed as {(only(step.current(key)) or {}).get('state')}")
