"""Repro for BUG_202 -- see the work-item entry (invariant item show BUG_202).

Failed while the defect was live; the fix (DEC_ADR_042_D12) made the
assertion pass unchanged.

Observed live: an agent ran ``pkill -f 'cat$' -U <uid>``, meaning a stray
``cat`` of its own, and the windows of other sessions ended. BSD pkill stops
reading options at the first pattern, so ``-U`` and the user id were two more
patterns, and with ``-f`` a pattern is searched in the whole command line.

The test builds a window's launch as invariant does (``plan_launch``,
``TmuxLauncher``) and takes the two command lines that outlive the launch: the
launch shell, which stays the parent of ``claude``, and the ``tmux
new-session`` a tmux server keeps as its own for as long as it runs. It reads
the entry's arguments as BSD pkill does and searches those lines with them.
Nothing is run, listed or signalled: the tmux runner is a recorder, the plan
is a preview, and the matching is a pure function of the strings.

The temporary directory and the user id are the test's own, so that neither a
temporary folder's random name nor a short id (``0``, ``20``) can match by
accident. The controls run ahead of the assertion, each a setup error if it
does not hold: the entry's arguments do find a stray ``cat``, what the agent
meant (``-U`` ahead of the pattern) matches no window, and neither does what
it ran once the id is taken out of the lines.

Contract (DEC_ADR_042_D2, DEC_ADR_042_D5): a window's Claude is ended by its
recorded pid or its session's exact name, after checks. The entry: "The launch
path carries no user id, or other string a common pattern hits."

Asserted (the symptom): the windows that command would have ended. Not
asserted: what the launch folder is called or where it is
(``test_bug_202_launch_path``), or the second half of the entry, the pre-tool
hook's rule on machine-wide kills (DEC_ADR_042_D13, ``test_bug_202_guard``).
"""

from __future__ import annotations

import getopt
import os
import re
import tempfile
from types import SimpleNamespace

from invariant.hosts import claude_code_launch as launch
from invariant.hosts import tmux

UID = "918273645"
RAN = ("-f", "cat$", "-U", UID)  # what the agent ran
MEANT = ("-U", UID, "-f", "cat$")  # what it meant
STRAY = "/bin/cat"

#: The options of BSD pkill(1), its signal aside; those with a colon take a value.
PKILL_OPTIONS = "ILafilnovxF:G:P:U:d:g:t:u:"


def _expect(holds: bool, what: str) -> None:
    """A precondition: its failure is an error, never the expected failure."""
    if not holds:
        raise RuntimeError(f"the repro's own setup is wrong: {what}")


def _matched(arguments: tuple[str, ...], lines: dict[str, str]) -> list[str]:
    """Which of ``lines``, one user's processes, BSD ``pkill <arguments>`` signals.

    ``getopt.getopt`` stops at the first operand, as BSD getopt(3) does, so
    every word from the pattern on is a pattern; any one that is found is a match.
    """
    options, patterns = getopt.getopt(list(arguments), PKILL_OPTIONS)
    _expect(("-f", "") in options, "the arguments do not match on the command line")
    return [name for name, line in lines.items()
            if any(re.search(pattern, line) for pattern in patterns)]


def _windows() -> dict[str, str]:
    """The command lines a launched window leaves running, as ``ps`` prints them."""
    plan = launch.plan_launch("/opt/bin/claude", "demo", "next: x", "/work/demo",
                              stage=False, self_closing=True)
    ran: list[list[str]] = []

    def run(argv, **_kwargs):
        ran.append(argv)
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    tmux.TmuxLauncher(tmux.Tmux(run=run, which=lambda name: f"/opt/bin/{name}",
                                environ={})).launch(plan)
    [server] = ran
    shell = f"{launch.LAUNCH_SHELL} {plan.launch_file}"
    _expect(plan.shell_line.endswith(shell) and plan.shell_line in server,
            f"the window does not run its launch file: {server}")
    return {"launch shell": shell, "tmux server": " ".join(server)}


# Repro for BUG_202 -- see the work-item entry.
def test_BUG_202_a_pkill_meant_for_a_stray_cat_matches_no_launched_window(monkeypatch):
    monkeypatch.setattr(os, "getuid", lambda: int(UID))
    monkeypatch.setattr(tempfile, "tempdir", "/scratch")
    windows = _windows()

    without_id = {name: line.replace(UID, "") for name, line in windows.items()}
    _expect(_matched(RAN, {"stray": STRAY}) == ["stray"], "the command misses the stray cat")
    _expect(_matched(MEANT, windows) == [], "the pattern itself matches a window")
    _expect(_matched(RAN, without_id) == [], "something other than the user id matches")

    ended = _matched(RAN, windows)
    assert ended == [], (
        f"pkill {' '.join(RAN)}, meant for a stray cat, also matches a launched window's "
        f"{' and '.join(ended)}: {windows['launch shell']}")
