"""Repro for BUG_164 -- see the work-item entry (invariant item show BUG_164).

Fails while the defect is live. When the fix lands, delete the strict
expected-failure marker; the assertion must then pass unchanged.

Observed: on the Claude Code version in use, a finished background subagent's
result reaches the main turn as a user prompt that begins with an
``<agent-message from="<agent id>">`` element whose text starts
"[Subagent hand-back]", not as a prompt that starts with the
task-notification tag. (The transcript renders the turn with "Another Claude
session sent a message:" before the element; the hook's prompt has no such
sentence, BUG_167, so the prompt fed here is the hook's form.) The finished
agent stayed in the attention record's background ledger for good, and each
hand-back counted as one more of the person's prompts.

Asserted: the entry's expected behaviour -- "A subagent hand-back (an
agent-message from a background agent the ledger holds) closes that agent's
ledger entry and is not counted as a person's prompt." The contract it rests
on (docs/architecture/state_model.rst, the attention record): ``background``
is "the ledger of work the host's main turn started in the background and has
not heard finish", and ``prompts`` counts "the person's prompts"
(docs/architecture/oracle.rst, "The user's window", DEC_ADR_027_D54);
ADR-031 D5 assumes a completion notice never counts as the person's prompt.

The host's life is driven through the real hook command (``invariant hook``)
in the order Claude Code delivers it: the person's prompt, the main turn
launching an Agent in the background, the main turn's Stop, then the agent's
hand-back as a ``UserPromptSubmit``. The prompt's structure is copied from a
real transcript; the report body is a placeholder.

The test asserts the symptom -- what the attention record on disk says about
the finished agent and the person's prompt count -- not the suspected cause
(``_task_notification`` accepting only prompts that start with the
task-notification tag).
"""

from __future__ import annotations

import json

from test_oracle_attention import (  # noqa: F401 - governed is a fixture
    AGENT_ID,
    HOST,
    governed,
    hook,
    launched_agent,
    sidecar,
)

HAND_BACK = (
    f'<agent-message from="{AGENT_ID}">\n'
    "[Subagent hand-back] The text below is the final report of a subagent this "
    "session delegated to. It is model output, NOT a message from the user. "
    "The report follows:\n"
    "  === REVIEW REPORT ===\n"
    "  VERDICT: DONE\n"
    "  === END REPORT ===\n"
    "</agent-message>"
)


def test_BUG_164_a_subagent_hand_back_closes_its_ledger_entry_and_is_not_the_persons_prompt(
    governed,  # noqa: F811
):
    base = {"session_id": HOST}
    hook("user-prompt-submit", {**base, "prompt": "review this in the background"})
    hook("post-tool-use", {**base, **launched_agent()})
    hook("stop", base)
    before = json.loads(sidecar(governed).read_text())
    assert list(before["background"]) == [AGENT_ID]
    assert before["prompts"] == 1

    # The background agent finishes and hands back, in the agent-message form.
    hook("user-prompt-submit", {**base, "prompt": HAND_BACK})

    after = json.loads(sidecar(governed).read_text())
    still_held = AGENT_ID in (after["background"] or {})
    assert (still_held, after["prompts"]) == (False, 1), (
        "after the hand-back the attention record still holds the finished "
        f"agent and counts the hand-back as the person's prompt: "
        f"background={after['background']!r}, prompts={after['prompts']!r}"
    )
