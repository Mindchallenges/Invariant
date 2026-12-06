"""Repro for BUG_176 — see the work-item entry (docs/backlog/BUG_176).

Failed while the defect was live; since the fix, a plain regression test
with its assertions unchanged.

Observed (2026-11-29 to 2026-12-02): a chained window called
AskUserQuestion, the host's attention record went to waiting (kind
permission, "Claude needs your permission"), and seconds later the same
Claude session was resumed in a second window, which interrupted the call.
Days later the phone page still showed a Needs you card "Claude needs your
permission (2877 min)", and the host's pid source read "conflict" with both
pids alive.

Asserted, from the entry's Expected:

(a) "A wait whose tool call was interrupted, or whose session was taken over
    by another window, is cleared, or shown as something else ..., never as
    a pending permission." The takeover is what the scan can see: two live
    per-process records for one host session, which the scan reports as
    ``pid_source: conflict`` (docs/architecture/oracle.rst, "Where the pid
    comes from"). The test builds that world and asserts the panel shows no
    "Waiting for your permission" card under Needs you.

(b) "A wait that came from AskUserQuestion is shown as a question, not as a
    permission." The test drives the real hook command in the order the
    live host delivered it -- the prompt, the AskUserQuestion PreToolUse
    (docs: ``waiting: question``), then the host's permission Notification
    -- and asserts the panel's card reads "Waiting for your answer".

The tests assert the symptom -- the card the person sees -- not the
suspected causes (no clearing event for an interrupted call, the conflict
not read by ``signals.turn_state``, the Notification overwriting the kind).
"""

from __future__ import annotations

from test_oracle_attention import hook
from test_oracle_host_processes import LIVE, OTHER_LIVE, Rec, RecordProbe, alive_pids
from test_oracle_scan import (
    HOUR,
    NOW,
    THE_HOST_PID,
    FakeProbe,
    iso,
    make_project,
    put_attention,
    put_session,
)

from invariant.oracle import panel
from invariant.oracle.home import oracle_home
from invariant.oracle.index import ProjectIndex
from invariant.oracle.recommend import assess
from invariant.oracle.scan import ScanCache, scan_all

HOST = "fb176c4d-1111-2222-3333-444455556666"
SESSION = "s-176"
PERMISSION_CHIP = "Waiting for your permission"


def _needs_you_chips(cache: ScanCache) -> list[list[str]]:
    snapshots = scan_all(ProjectIndex(oracle_home()), clock=lambda: NOW, cache=cache)
    shown = panel.view(assess(snapshots, NOW), acting=True)
    needs = next((g for g in shown["groups"] if g["id"] == "needs"), None)
    return [[c["text"] for c in card["chips"]] for card in (needs["cards"] if needs else [])]


def _session(tmp_path):
    alpha = make_project(tmp_path, "alpha")
    put_session(alpha, id=SESSION, name=f"chained-{SESSION}", state="working",
                origin=str(alpha.root), host_session_id=HOST, heartbeat=NOW - 48 * HOUR)
    return alpha


def test_BUG_176_a_session_taken_over_by_a_second_window_shows_no_pending_permission(
    tmp_path,
):
    alpha = _session(tmp_path)
    # The attention record as the live host left it: a permission wait from
    # two days ago, the turn still running, the first window's pid.
    put_attention(alpha, HOST, pid=LIVE, turn="running",
                  turn_since=iso(NOW - 48 * HOUR - 150),
                  waiting={"kind": "permission", "message": "Claude needs your permission",
                           "since": iso(NOW - 48 * HOUR)})
    # The session was resumed in a second window: two live Claude processes
    # hold the one host session.
    probe = RecordProbe([Rec(HOST, LIVE), Rec(HOST, OTHER_LIVE)],
                        {"alpha": {HOST: NOW - 48 * HOUR}})

    chips = _needs_you_chips(ScanCache(probe=probe, pid_alive=alive_pids))

    assert not any(PERMISSION_CHIP in " ".join(c) for c in chips), (
        f"a session another window took over is still shown as a pending "
        f"permission under Needs you: {chips}")


def test_BUG_176_an_ask_user_question_wait_is_shown_as_a_question(tmp_path, monkeypatch):
    alpha = _session(tmp_path)
    monkeypatch.chdir(alpha.root)
    monkeypatch.setenv("CLAUDE_PID", str(THE_HOST_PID))
    base = {"session_id": HOST, "cwd": str(alpha.root)}

    hook("user-prompt-submit", {**base, "hook_event_name": "UserPromptSubmit",
                                "prompt": "go on"})
    hook("pre-tool-use", {
        **base, "hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion",
        "tool_input": {"questions": [{"question": "Which option?",
                                      "options": [{"label": "A"}, {"label": "B"}]}]},
    })
    # What the host sent next, as the live attention record shows it.
    hook("notification", {**base, "hook_event_name": "Notification",
                          "notification_type": "permission_prompt",
                          "message": "Claude needs your permission"})

    probe = FakeProbe({"alpha": {HOST: NOW - 30}})
    chips = _needs_you_chips(ScanCache(probe=probe))

    assert chips == [["Waiting for your answer"]], (
        f"an AskUserQuestion wait is not shown as a question: {chips}")
