``hosts/claude_code_telemetry``
===============================

.. comp:: ``hosts/claude_code_telemetry``
   :id: COMP_HOSTS_CLAUDE_CODE_TELEMETRY
   :part_of: SUB_HOSTS

   **Owns:** reading back what Claude Code recorded of what a session spent
   (ADR-002), as a ``SampleSource`` for ``core/stats``, and the subagent model
   the audit reads.

   Increment 2b of ADR-027 (:need:`DEC_ADR_027_D27`): how a host's last turn
   ended, when it ended on a failed request (``turn_end``, ``turn_ends``): the
   ``error`` code, and for a usage limit its ``quotaLimits`` window and reset,
   read from the same remembered tail as the activity.

   ``scan_tail`` and ``parse_timestamp`` are public since ADR-029 increment 1:
   ``claude_code_talk`` reads a window's conversation on the same tail rules
   (:need:`DEC_ADR_029_D16`).

   **Never does:** drive the host or parse a hook payload.

A7 increment 3 adds the audit record (ADR-012 rulings 9 to 11), and one arrow:
``CC --> CCTEL``, labelled for the one name it carries. ``claude_code`` asks
``subagent_model`` for the model a subagent run's own transcript shows, the first
time that run acts in a pipeline and at a verdict stamp. The two modules stay
apart for the reason given below, where ``claude_code_telemetry`` is described: the
hook owns when to ask and what the answer is for, and the reader owns the
undocumented format. Both are one host's modules, so no layer boundary is crossed
and nothing needs injecting, as with ``CC -. reads the claim token named by .-> CCLAUNCH``. It adds no import weight to the hook path, since ``claude_code`` already
reached the reader through ``claude_code_launch``. ``core/rules.RuleContext`` removes
``evidence.audit`` when it is built, so no rule can see the record, whoever builds
the context.

``claude_code_telemetry`` is a second, deliberately separate module for the same
host. It is a different relationship: ``claude_code`` *drives* the host through
hooks and installed assets, while this one *reads back* what the host already
wrote down — its per-project JSONL transcripts. A reader has no business in a
module about hook payload schemas, and the split keeps a change to one from
touching the other. Besides the cost samples, it reads a transcript's newest
turn from the file's tail (``last_turn``, BUG_078), which the oracle's probe
takes as a host's last activity, its subagents' transcripts included
(BUG_096; :doc:`oracle.md </architecture/oracle>`, "Last activity"). ``subagent_model`` reads the
newest model from one subagent run's file by the same tail rules, for the audit
record (ADR-012 A7.3). That one name is the only thing ``claude_code`` imports from
here, and everything about the format stays on this side of it.

The telemetry reader is also the library's only dependency on another program's **undocumented**
format, and that shapes the code: every field access tolerates absence, an
unparseable record is skipped rather than fatal, and the file is a cache keyed
on a content fingerprint. A format change degrades a report and never breaks a
session.

Narrowing those transcripts to one project is where that format bites hardest.
The host names a project directory after the path it ran in, with separators
replaced — a **lossy** mangling, in which ``<root>/app/v2`` and ``<root>/app-v2``
are one string. A worktree of the project must be counted and an unrelated
sibling checkout must not, so the reader resolves the ambiguity with evidence
rather than with the name: the filesystem for paths below the project, and
``core/git`` for the worktrees placed beside it. Both are downward reads for a
fact only they hold, the same shape as ``core/ → adapters/`` above.

**The narrowing runs in both directions, and the origin is resolved upward
first.** A session worktree is a *place the project is being worked on*, not a
project, so its report is the project's: ``ClaudeCodeTranscripts.roots()``
resolves the origin up to the repository's main checkout before narrowing.
Without that, an origin inside a worktree narrowed to the worktree — whose
mangled name is *longer* than the parent's — so the parent's transcripts failed
the prefix test and nothing above the worktree was visible at all. Since the
methodology mandates that a session run isolated, per-state attribution had
effectively never functioned under the only workflow the library permits
(BUG_017). Resolving upward hands the narrowing the main checkout's prefix,
which is the input the main-checkout case always got, so a sibling checkout
stays excluded by the same evidence (BUG_015).

One asymmetry survives deliberately. A torn-down worktree placed by the default
sibling convention (``<root>-wt-<id>``) loses its attribution permanently: the
path is gone, git no longer lists it, and its single-dash name is not the
hidden-directory spelling the naming heuristic recognises. A torn-down worktree
under the hidden worktrees directory stays attributed. That is evidence-honest
rather than a second defect — the alternative is admitting a name no evidence
supports, which is how BUG_015 happened.
