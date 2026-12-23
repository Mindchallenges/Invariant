What a pipeline keeps as evidence
=================================

**Judgement verdicts are evidence too** (ADR-012 D5, A4 increment 1).
``evidence["verdicts"]`` is an append-only list of the cited verdicts accepted
by ``invariant guidelines verdict`` and ``invariant guidelines verdicts submit``.
``domains/guidelines`` checks a submission through ``core.rules.plan_verdicts``
and records what it accepted through ``PipelineDomain.record_verdicts``. A
refused verdict never enters the list (ruling 6), and a bulk submission with
one invalid entry enters nothing (DN-11). One entry:

.. code:: json

   {
     "rule": "data.single-open",
     "status": "pass",
     "citations": [{"path": "app/store.py", "lines": [42, 58], "blob": "9c41e07ab2d3"}],
     "tests": [],
     "na_condition": null,
     "note": "close() runs before the next open on every path",
     "ruleset": "5be0c2d91f7a",
     "state": "reviewing",
     "surface": "cli",
     "change": "77d0a1c3be52",
     "token": "<32 hex digits, one per submission>",
     "agent": "compliance-reviewer",
     "model": "<the host's own value>"
   }

- **``blob``** is ``digest_of`` the cited file's bytes in the tree at
  submission. A later edit of the file makes the verdict stale, and
  ``guidelines.verdicts_complete`` reads a stale verdict as a missing one (A4
  increment 3).
- **``ruleset``** is the digest the rule was judged against (DN-6, as
  amended by :need:`DEC_ADR_012_B115`): the pin, or the tree's digest for a
  rule the pin lacks. With no pin, or a pin whose digest is null, the tree's
  digest stands in for the pin. A rule the change edited cannot be judged,
  and its verdict is refused; "edited" means its statement, applies_to
  (with exclude) or check changed (ADR-037 ruling 11), so a ruling that
  moved only its exceptions or ruled entry keeps the pin. At the gate, a recorded ``ruleset`` that is not
  the digest the rule is judged against now, or a rule the change has since
  edited, makes the verdict stale; nothing repins.
- **``state``** is the state the verdict was checked in: a review-role
  state (DN-2), or the landing state while the session has not merged
  (:need:`DEC_ADR_046_D17`). ``record_verdicts`` refuses, with nothing written, a record
  whose state the pipeline has since left.
- **``point``** (:need:`DEC_ADR_046_D17`) is the commit of the base branch the
  change stood on when it was judged. A verdict that cites nothing is stale once
  the change stands on another one and nobody carried it over. A record without the
  key is read as before.
- **``after_sync``** is on a verdict, and on a test run, made in the landing state after a
  ``session sync``: the commit of the base branch that was taken in.
- **``carried``** is on a record the engine wrote at a ``session sync`` in place of one
  whose ground did not move: ``{"from", "onto"}``, the base branch's commits before
  and after. The record is appended; the one it stands for is not touched. It keeps
  that one's status, note, tests, ruleset, ``change``, state, agent and token. Each citation
  whose file changed names the new ``lines`` and ``blob`` and, under ``was``, the old ones.
  All four keys are the engine's: a submission naming one is refused as an unknown key,
  and the gate's re-check drops them.
- **No clock time.** The record is evidence about the change, ordered by
  position. A later verdict on a rule is appended beside the earlier one.
  The latest answers the rule at the gate; an earlier one is never brought
  back over a latest one gone stale (A4 increment 3).
- **Append-only, with one set-once exception.** No record is rewritten or
  removed, except that the host may set ``agent`` once on a record that has
  none (the user's A4.8 ruling a), and ``model`` once on a record of that agent
  that has none (the A7 ruling 11). Nothing else on a record ever changes.
- **``token``** is the submission's: 32 random hex digits, the same on every
  record one accepted submission wrote, and printed by the command (A4
  increment 8). The engine owns it, so a submission naming it is refused as
  an unknown key (ruling b). A record written before A4.8 has none.
- **``agent``** is the acting agent, stamped by the host after the command
  returns (DN-12, A4 increment 8). The verdict command runs through a shell,
  and a shell call carries no hook payload, so the CLI cannot see who
  submitted it. The host's ``PostToolUse`` sees ``agent_type``. For a verdict
  command, it reads the token out of the command's own output (ruling c,
  the same link the host binding below uses) and calls
  ``PipelineDomain.stamp_verdict_agent(session, token, agent)``. The session
  is placed by the check an actor row clears. The stamp lands only on
  records carrying that token with no agent yet, and never overwrites. A
  main-loop turn, or a host that cannot name the agent, stamps nothing, and
  the verdict stands as accepted.
- **``model``** is what that agent's own transcript showed it running on, on the
  same stamp in the same save (the A7 ruling 11, A7 increment 3). An opaque
  string, read fresh for the stamp. When it cannot be read, the key is absent
  and the agent is still stamped. A record whose agent is another agent's does
  not take it. A submission naming it is refused as an unknown key.
- **Audit only.** No gate, standing, staleness check or landing record reads
  ``agent``, ``model`` or ``token`` (D1 item 2). The gate's re-check drops all three
  with ``state`` and ``surface``. ``invariant pipeline status --json`` prints them.
  None needs a migration: a record without them loads unchanged.
- **``signed``** (ADR-037 increment 5, :need:`DEC_ADR_037_D17`) is the id of
  the signed record whose verdict request the owner signed on the oracle page,
  ``sr-`` and the request's twelve hex digits. Nothing has written it since
  ADR-040 increment 5 retired that request (:need:`DEC_ADR_040_I5`), but a
  record written before keeps it, the evidence being append-only. It stays
  the engine's key, as ``token`` is: a submission naming it is refused as an
  unknown key, and the gate's re-check drops it. No gate reads it.
- **``change``** (BUG_203, :need:`DEC_ADR_040_B203`) is the digest of the
  session's change when the verdict was judged, or when the user overturned
  it: every file that differs from the merge base or that git does not track,
  by path, content and executable bit (``core/git.change_digest``), whatever
  is committed. The engine's key, as ``state`` is: a submission naming it is
  refused as an unknown key, and the gate's re-check drops it. Absent on a
  record made before it, or where git could not say; such a record clears no
  overturn. Read only to tell whether an overturn is answered.
- **``overturned``** (ADR-040 increment 4, :need:`DEC_ADR_040_I4`) marks the
  user's fail recorded by ``invariant guidelines verdicts overturn`` before
  the session's merge, and holds the status it overturned (``pass`` or
  ``na``). The record copies the overturned verdict's citations, blobs,
  tests and ruleset, with ``status: fail`` and the user's note, in the state
  the pipeline was in. The engine's key, as ``signed`` is: a submission
  naming it is refused as an unknown key. It is the one key besides
  ``status`` and ``change`` a standing reads: a rule with such a record stands
  ``overturned``, a failure at any severity read without the re-check, until
  a ``pass`` or ``na`` on the rule is appended over a change that differs from
  what was overturned (ADR-040 ruling 13; before it, until any later verdict
  was). The reading runs over the session's pipelines in order and starts
  afresh after one that holds a ``guidelines_landings`` entry, so an
  overturn outlives an abandoned pipeline. The standing carries that as
  data, ``holds_any_severity`` and its own ``fix`` line, so
  ``guidelines.blocking_verdicts`` holds the landing on it at ``warn`` as at
  ``blocker`` without testing the standing's kind. ``refuses_grant`` joins
  them (BUG_203, :need:`DEC_ADR_040_B203`): why a held grant that was not
  given over this overturn passes it nothing ("The two override lists").

Two lists beside ``evidence["verdicts"]``, each append-only and written in the
same save as the verdicts they speak of (ADR-037 increment 5):

- **``evidence["signatures"]``** held each signed record a verdict request
  wrote, whole: ``{id, digest, who, when, nonce, key_id, authenticator_data,
  client_data_json, signature, plan, kept, rejected}``. Nothing has appended
  to it since ADR-040 increment 5 retired the verdict request
  (:need:`DEC_ADR_040_I5`); a pipeline recorded before keeps it as written,
  and nothing reads it.
- **``evidence["pin_judgements"]``** holds ``{rule, pin, tree, state}`` for
  each verdict recorded against the pin while the tree's ruleset digest was
  another (ADR-037 ruling 11, :need:`DEC_ADR_037_D16`): the log of each rule
  judged against the pin although an exception, a baseline or a ruled entry
  moved the digest. No gate reads it.

.. mermaid::

   sequenceDiagram
       participant A as subagent (Bash)
       participant C as invariant CLI
       participant P as pipeline evidence
       participant H as PostToolUse hook
       A->>C: invariant guidelines verdict ...
       C->>P: record_verdicts (each record carries the token)
       C-->>A: recorded 1 verdict (..., token <hex>)
       H->>H: agent_type on the payload, verdict command, token in the output
       H->>H: _actor_session (the actor row's place check)
       H->>H: subagent_model (that run's own transcript, bounded tail read)
       H->>P: stamp_verdict_agent(session, token, agent, model), set once

``invariant guidelines verdicts show`` reads the list and writes nothing (A4
increment 4): it prints the standing the gate reads for each owed rule, and
the records on rules the change no longer owes.

The key is additive. A record older than it has no ``verdicts``, which reads as
"no verdict submitted", and no record is migrated.

**The audit record is evidence no rule can read** (ADR-012 D1 item 2, the A7
rulings 9 to 11, A7 increment 3). ``evidence["audit"]`` says which subagents a
host saw in this pipeline and what models they ran on:

.. code:: json

   {
     "host": "claude_code",
     "agents": {
       "compliance-reviewer": {
         "tier": "standard",
         "asked": null,
         "models": ["<the host's own value>"],
         "runs": ["<the host's id for the run>"]
       }
     }
   }

- **``host``** is the adapter that observed. The first one stays.
- **``tier``** is the agent's effective tier at the last read, or null. A local
  agent has none.
- **``asked``** is the model requested at dispatch, or else the ``model`` line of
  the agent's installed copy, or null. A dispatch's request wins whichever
  arrives first, because a foreground subagent acts before the hook sees the
  dispatch that started it. It is per agent, so the last dispatch naming a model
  answers: a later one naming none clears nothing.
- **``models``** is what was observed, read from that run's own transcript, never
  derived from ``asked``. Possibly empty.
- **``runs``** is the run ids already read, so a run is read once.

The host writes it through ``PipelineDomain.record_audit`` on ``PostToolUse``: the
first time a subagent run acts in a pipeline (asked first through
``audit_unread``, since this sits on every call), when a dispatch resolves here,
and at a verdict stamp. Each write passes the same place check as the record
beside it, an actor row's or a dispatch's. A main-loop turn names no agent and
is not recorded. Any failure records nothing and leaves the hook's answer alone,
and a missing fact stays null.

- **No rule can see it.** ``RuleContext`` removes the key when it is built, on a
  copy, so this holds whoever builds the context, the oracle's gate cache
  included. One fact is derived from it first (:need:`DEC_ADR_030_D4`):
  ``forbidden_agents``, each agent whose observed models, else its asked one,
  the configured forbidden-model list holds. The role gates and
  ``test.new_test_fails`` read that membership and nothing else of the record,
  and the failure it gives blocks whatever level the gate is configured at
  (``Verdict.floor``, :need:`DEC_ADR_030_D5`). An audit write still moves the
  record's write time, so the cache
  evaluates once more and gets the same answer.
- **The landing record copies none of it.** A test pins the gate's verdict, the
  standings and the landing record equal with and without it.
- **Who reads it.** ``invariant pipeline status``: ``--json`` and one text line,
  and a ``models`` line naming the agents that ran with no model known, which
  the forbidden list could not judge (:need:`DEC_ADR_030_D3`).
- **No migration.** A record older than the key has none and prints no line.

**A landing keeps what the guidelines family decided** (ADR-012 DN-7, A4
increment 6). An advance that succeeds into a state with the ``landing`` role,
with at least one ``guidelines.*`` gate on the edge, appends one entry to
``evidence["guidelines_landings"]``, in the same save that moves the state.
``domains/pipeline.guidelines_landing`` copies it from the verdicts that
advance evaluated, so it is what the gates decided there, not a later
re-derivation. One entry:

.. code:: json

   {
     "from": "reviewing",
     "to": "committed",
     "forced": false,
     "gates": [
       {"rule": "guidelines.ruleset_valid", "level": "block", "ok": true,
        "skipped": false, "blocks": false, "message": "..."},
       {"rule": "guidelines.mechanical_clean", "level": "warn", "ok": true,
        "skipped": false, "blocks": false, "message": "...",
        "ruleset": "5be0c2d91f7a", "findings": []},
       {"rule": "guidelines.verdicts_complete", "level": "block", "ok": true,
        "skipped": false, "blocks": false, "message": "...",
        "ruleset": "5be0c2d91f7a",
        "standings": [{"rule": "data.single-open", "severity": "blocker",
                       "standing": "missing", "status": null, "reason": "",
                       "problems": [], "set_aside": null, "blocks": false,
                       "warns": false, "override": "reviewed by hand",
                       "overridden": true}]}
     ],
     "grants": [{"guideline": "data.single-open",
                 "gate": "guidelines.verdicts_complete",
                 "reason": "reviewed by hand", "outcome": "spent",
                 "passed": "data.single-open: no verdict", "why": ""}]
   }

- **``gates``** is every ``guidelines.*`` gate the edge evaluated, as it was
  delivered: its level, ``ok``, ``skipped``, ``blocks`` and ``message``. ``ruleset``
  (the digest the gate judged against), ``findings`` (``mechanical_clean``'s, in
  D5's record shape) and ``standings`` (``verdicts_complete``'s, one per owed
  rule) appear only where the gate computed them. An acknowledged warn gate
  keeps its findings under the acknowledgement's text. ``detail`` and ``fixes``
  are not kept.
- **``grants``** is each grant either family gate read or relied on, spent or
  held, with what it passed and why it is held: ``core.rules.grant_outcomes``,
  the decision the CLI spends from. The CLI consumes a spent grant after the
  save, into ``session.overrides``.
- **``forced``** is the advance's, as on the history row. A forced landing
  records the same shape, and the gate it went past shows ``blocks: true``;
  its override row stays in ``overrides``.
- **A refused advance records nothing**, and nor does a landing with no
  guidelines gate on it (no ruleset configured or pinned).
- **No clock time, no agent, one reader.** The entry is ordered by position and
  carries no acting agent (DN-12). It is the audit record of why a landing was
  allowed, which ``invariant pipeline status --json`` prints with the rest of the evidence. The
  session's own landing reads the last one (:need:`DEC_ADR_046_I6`): a rule that a
  grant passed there, or that the landing was forced past, is not held up a second time
  at the review and the merge. The grant is spent by then, and it was given for this work.

The key is additive under the round-trip contract (BUG_061): a record older
than it has none, a build that does not know it writes it back intact, and
no record is migrated.
