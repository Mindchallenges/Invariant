A session and its states
========================

Governs isolation and the push barrier. This is the domain with real
cross-process concurrency — several sessions may run against one checkout.

**Accepted, not yet built (:need:`ADR-014 <DEC_ADR_014>` D5, D6).** In a store project a session
record carries legs: its repo worktree and branch, plus the store's main
checkout, where the docs are written under a lock taken per area, or per file
outside every declared area. The store leg records each lock span (its lease,
its unit, and the shas at which it was acquired and released), and the session
gains a landing record. The store leg lands
when the session releases its units, which is always before the repo's merge;
a failed repo merge leaves the session half-landed, a recorded and resumable
state, never rolled back (ruling 8). The first build is
one repo per session plus its store; more repo legs are designed for and built
later (ruling 6). The existing ``worktree``, ``branch`` and ``base`` fields read the
first repo leg, so records written before this change still load. Increment 4
builds the legs and the lock, increment 5 the landing record and resume.

**Built (ADR-014 increment 4a, :need:`DEC_ADR_014_I4A`).** The store leg and
its spans, and the lease. The repository leg is the record's own
``worktree``, ``branch`` and ``base``, so ``legs`` holds the store leg alone
("What the record carries beyond the state", below), and every record written
before it loads as a one-repo session. ``merged``, ``torn_down`` and
``abandoned`` each release every unit the session holds or waits for, on every
route into them (``_advance``, ``reap_stranded`` and ``repair``), closing its
spans. The lease record itself is the store's, not the session's ("Storage
layout").

**Built (ADR-014 increment 5b, :need:`DEC_ADR_014_I5B`).** The landing record
and resume. The store leg lands at the release that leaves the session holding
no unit (``docs unlock``, or ``session merge`` releasing what is still held),
after a fetch and 5a's replay; the repo leg lands at the merge. A failed repo
merge is recorded and the session stays in ``reviewed``, *half-landed* while
its docs have landed; ``session merge`` or ``session resume`` finishes it.
``abandoned`` is held for a session whose docs landed and whose code did not
unless forced: no gate on the edge, which stays ungated (BUG_037), but a
refusal in the domain's ``_advance`` that ``--force`` passes, recording the
store commits that stay landed in an override (rule ``session.landing``).
``reap_stranded`` and ``repair`` leave such a session alone.

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 1,
:need:`DEC_ADR_021_I1`).** A project's ``session.before_merge`` steps are
entry gates of ``merged`` and its ``session.before_teardown`` steps entry
gates of ``torn_down`` (``core/machines`` attaches them; the shipped
``session.yaml`` is unchanged). ``session merge`` and ``session transition``
run the ``before_merge`` steps before the edge's gates are asked, and
``session teardown`` runs the ``before_teardown`` steps in the worktree it
is about to remove, then asks ``torn_down``'s gates **before it removes
anything**: a refusal removes nothing, and the advance after the removal
reuses those verdicts rather than asking a rule whose tree is gone. A forced
edge runs no step. ``session handoff`` runs and judges the
``before_handoff`` steps before it records the note. With no step declared,
every one of these edges is exactly as before. See "A project's own steps"
below.

**Built (:need:`ADR-021 <DEC_ADR_021>` increment 2,
:need:`DEC_ADR_021_I2`).** ``session merge`` runs the project's
``session.after_merge`` steps once the fast-forward has happened and the
session is ``merged``, in the main checkout; a forced merge and ``session
transition merged`` run none, and are held until a run passes or exits
owed (fail closed), as is a merged session whose branch was deleted by hand
before teardown (:need:`DEC_ADR_021_B144`). The merge stands whatever they do. A ``block`` one is an entry gate of
``torn_down`` that the edge judges and never runs, so a failing one holds
``session teardown`` (asked before anything is removed, so the refusal
removes nothing) and ``session transition torn_down``, and ``session
handoff`` judges it too. ``merged -> abandoned`` stays ungated (BUG_037).

.. mermaid::

   stateDiagram-v2
       [*] --> registered
       registered --> isolated: isolate (worktree + branch)
       isolated --> working: first edit (an edit tool lands in its own worktree)
       working --> working: commit (local, granular)
       working --> reviewed: review gate passes
       reviewed --> merged: fast-forward merge, in the session's turn to land
       merged --> pushed: push (once, at teardown)
       pushed --> torn_down: remove worktree
       torn_down --> [*]
       registered --> abandoned
       isolated --> abandoned
       working --> abandoned
       abandoned --> [*]

Invariants this domain enforces:

+--------------------------------------+-----------------------------+---------+
| Rule id                              | Meaning                     | Default |
+======================================+=============================+=========+
| ``session.isolated_before_edit``     | No file edit while in       | block   |
|                                      | ``registered`` — isolate    |         |
|                                      | first                       |         |
+--------------------------------------+-----------------------------+---------+
| ``session.no_edit_in_main_checkout`` | Edits land in the session   | block   |
|                                      | worktree, never the shared  |         |
|                                      | checkout                    |         |
+--------------------------------------+-----------------------------+---------+
| ``session.push_enabled``             | Publishing is a session     | block   |
|                                      | step at all                 |         |
|                                      | (``session.push``, off by   |         |
|                                      | default)                    |         |
+--------------------------------------+-----------------------------+---------+
| ``session.push_barrier``             | At most one push per        | block   |
|                                      | session, and only from      |         |
|                                      | ``merged``                  |         |
+--------------------------------------+-----------------------------+---------+
| ``session.ff_merge_target``          | A fast-forward merge must   | block   |
|                                      | be run from the main        |         |
|                                      | checkout, not inside the    |         |
|                                      | worktree                    |         |
+--------------------------------------+-----------------------------+---------+
| ``session.own_file_set_only``        | Commits touch only files    | warn    |
|                                      | this session declared       |         |
+--------------------------------------+-----------------------------+---------+
| ``session.deliverables_complete``    | A session lands only once   | block   |
|                                      | the deliverables it         |         |
|                                      | recorded are done           |         |
+--------------------------------------+-----------------------------+---------+
| ``session.brief_accounted``          | A session a started queue   | block   |
|                                      | entry names has said what   |         |
|                                      | of its brief landed         |         |
+--------------------------------------+-----------------------------+---------+
| ``session.tested_as_landed``         | What came in from the main  | block   |
|                                      | branch since the session's  |         |
|                                      | tests began is tested, and  |         |
|                                      | documents built, over the   |         |
|                                      | tree that lands (ADR-046    |         |
|                                      | D17)                        |         |
+--------------------------------------+-----------------------------+---------+
| ``session.shared_file_asked``        | In a batch: an edit of a    | block   |
|                                      | file another task holds was |         |
|                                      | asked for first (ADR-046    |         |
|                                      | D13)                        |         |
+--------------------------------------+-----------------------------+---------+
| ``session.patches_settled``          | In a batch: every change    | block   |
|                                      | sent to it is taken or      |         |
|                                      | declined, and whom it lands |         |
|                                      | after has landed (D14)      |         |
+--------------------------------------+-----------------------------+---------+
| ``session.parts_declared``           | In a batch: a task says     | block   |
|                                      | which files it changes      |         |
|                                      | before it has a worktree    |         |
|                                      | (D22)                       |         |
+--------------------------------------+-----------------------------+---------+
| ``session.branch_is_current``        | A session branch has not    | warn    |
|                                      | fallen behind the base it   |         |
|                                      | will merge into             |         |
+--------------------------------------+-----------------------------+---------+
| ``session.named_after_isolating``    | Session has a task-derived  | warn    |
|                                      | name and color              |         |
+--------------------------------------+-----------------------------+---------+
| ``session.teardown_complete``        | Worktree removed after push | warn    |
+--------------------------------------+-----------------------------+---------+
| ``session.no_machine_wide_kill``     | No shell command signals    | block   |
|                                      | processes picked by name or |         |
|                                      | command line, with or       |         |
|                                      | without a session (ADR-042  |         |
|                                      | D13)                        |         |
+--------------------------------------+-----------------------------+---------+
| ``session.heavy_run_in_turn``        | No shell command starts the | block   |
|                                      | project's own tests,        |         |
|                                      | coverage or build outside   |         |
|                                      | the turn all heavy runs     |         |
|                                      | wait for, with or without a |         |
|                                      | session (ADR-046 D18)       |         |
+--------------------------------------+-----------------------------+---------+
| ``session.no_window_close``          | No agent's shell command    | block   |
|                                      | closes the window of a      |         |
|                                      | session that is still open  |         |
|                                      | (ADR-045 I7)                |         |
+--------------------------------------+-----------------------------+---------+
| ``questions.filed``                  | A question to the user is   | block   |
|                                      | filed, not put with the     |         |
|                                      | host's own tool, where a    |         |
|                                      | paired device can show it   |         |
|                                      | whole and an alert reaches  |         |
|                                      | one (ADR-045 D18, B236)     |         |
+--------------------------------------+-----------------------------+---------+
| ``questions.settled``                | A session merges with every | block   |
|                                      | question it asked answered  |         |
|                                      | and read, or taken back     |         |
|                                      | (ADR-045 D21)               |         |
+--------------------------------------+-----------------------------+---------+
| ``config.changes_signed``            | No locked setting that got  | block   |
|                                      | looser lands without the    |         |
|                                      | user's passkey or typed yes |         |
|                                      | (ADR-045 I17)               |         |
+--------------------------------------+-----------------------------+---------+
| ``store.docs_lock_held``             | In a store project, a Read  | block   |
|                                      | or edit of a store policy   |         |
|                                      | path holds the path's       |         |
|                                      | docs-lock unit (ADR-014 D5, |         |
|                                      | increment 4b)               |         |
+--------------------------------------+-----------------------------+---------+

**A project with a ruleset** has ``guidelines.blocking_verdicts`` on the entry of ``reviewed`` and of
``merged`` as well (BUG_205, :need:`DEC_ADR_046_D17`). ``core/machines`` attaches it, as it attaches
the family to a pipeline's landing, so a project without a ruleset prints no skipped blocker at every
landing. ``guidelines.verdicts_complete`` stays the pipeline's: at the merge only what blocks in the
``standard`` profile is asked again. How a landing goes:
:doc:`/architecture/functions/one-landing-at-a-time`.

What force passes, and what it does not
---------------------------------------

``--force`` passes a gate that blocks, or an edge the machine does not declare, and
records which. It never passes the machine's list of states
(:need:`DEC_ADR_001_B138`). A transition goes through the domain's ``_advance``, which
answers in this order:

.. mermaid::

   graph TD
       STEP["a transition into a target state"] --> EDGE{"does an edge lead there<br/>from the record's state?"}
       EDGE -- yes --> GATES
       EDGE -- "no, unforced" --> REFUSED["refused, nothing written"]
       EDGE -- "no, forced" --> KNOWN{"does the machine<br/>declare the target?"}
       KNOWN -- no --> REFUSED
       KNOWN -- "yes: a structural override" --> GATES{"do its gates pass?"}
       GATES -- "a block, unforced" --> REFUSED
       GATES -- "yes, or forced" --> WRITTEN["written, with the override if one was needed"]

A transition into the state the record is already in is not asked for an edge, only
whether the machine declares that state. An abandon held because the session's docs
landed (above) is refused after the gates, unless forced.

Two commands write ``abandoned`` past ``_advance``, asking no edge and no gate:
``session reap``, for a session whose worktree and branch are both gone, and ``state
repair``, for one whose worktree is gone. They take a session in any state, an
undeclared one included, that is not already ``torn_down`` or ``abandoned`` and not
held because its docs landed. They write a history row and no override.

An undeclared *source* is a missing edge like any other. A record can hold a state
the machine does not have: an earlier build wrote one, somebody edited the file, or
the project's machine renamed a state. ``session transition <state> --force --reason``
takes it to a declared state and records the state it left. Until then ``session
review``, ``session merge``, ``session teardown`` and ``session push`` refuse it,
forced or not; ``session status`` still reads it.
Asking for the undeclared state again is refused too, although the record is already
in it.

The one edge a hook walks: the first edit
-----------------------------------------

``isolated --> working`` is fired by the work itself, not by a command. Every
other edge is walked by a verb somebody runs; this one was drawn as automatic
from the start and, until BUG_062, nothing fired it — so a session sat in
``isolated`` through every commit it made, ``session review`` refused it from
there, and every session that ever merged had either had ``session transition working`` typed by hand or been forced past the edge. The decision (2026-10-20)
was to implement the trigger rather than redraw the edge as manual, because a
state that records nothing about progress is an instrument that reads the
same whatever happened.

What fires it, exactly: the **PostToolUse of an edit tool** (``Edit``, ``Write``,
``MultiEdit``, ``NotebookEdit``) whose destination path lies inside a session's
own worktree. The host adapter reports only *where the bytes landed and who it
is*; ``SessionDomain.advance_on_edit`` makes every judgement, and advances only
when all of these hold:

+----------------------------------+----------------------------------+
| Condition                        | Why                              |
+==================================+==================================+
| The writer is **identified** —   | An edit aimed at the shared      |
| ``Resolution.proven``, so not    | checkout resolves to "the only   |
| the ``origin`` guess             | session left standing", which    |
|                                  | names a session without          |
|                                  | identifying one (the BUG_028     |
|                                  | distinction)                     |
+----------------------------------+----------------------------------+
| That session is in               | ``working --> working`` is the   |
| **``isolated``**                 | commit loop, not an edit         |
|                                  | counter, and a row per edit      |
|                                  | would stamp the heartbeat the    |
|                                  | next transition's ``elapsed`` is |
|                                  | measured from; an edit after     |
|                                  | ``reviewed`` must not quietly    |
|                                  | retreat the session              |
+----------------------------------+----------------------------------+
| The path is inside **that        | An edit into a peer's worktree   |
| session's own** worktree         | is nobody's first edit: the      |
|                                  | writer did not edit its own      |
|                                  | tree, and the owner did not edit |
|                                  | at all                           |
+----------------------------------+----------------------------------+
| The path is **not exempt** —     | The exemption exists because     |
| ``session.exempt_paths``, the    | writing those is not work on the |
| work-item store, the report      | branch, so writing one is not    |
| store                            | the session starting its work.   |
|                                  | Asked through                    |
|                                  | ``core.rules.is_exempt_path``,   |
|                                  | the isolation rules' own helper  |
+----------------------------------+----------------------------------+

Three properties are decisions rather than consequences:

- **Only a completed call.** PostToolUse fires after the tool has run, so an
  edit refused at pre-tool-use — or one a rule is still deciding — advances
  nothing; that is the same reason ``_bind_by_successful_edit`` lives there.
  Pre-tool-use stays a question that does not change the world.
- **A shell write does not fire it.** A command line names no destination a
  hook can trust, and recovering one by parsing it is a guess about where
  bytes landed — the reason BUG_027 fixed ``privacy.clean`` by reading staged
  content rather than by widening a list of command shapes. A session that
  edits only through the shell still reaches ``working`` by
  ``invariant session transition working``, which remains the generic route.
- **Never forced, never raised.** The edge goes through ``_advance`` like any
  other, so a project whose session machine gates it, or lacks it, keeps the
  session where it was; and the hook absorbs a store failure rather than fail
  a tool call that has already run (BUG_001's posture).

No migration. A record already sitting in ``isolated`` — with commits, as every
session before this fix did — advances on its next qualifying edit, and until
then reads as it always did. Two hooks racing on a session's first two edits
write the row once: the edge is decided again from the record as it stands under
its lock, and the second finds the session in ``working`` already and writes
nothing. This passage used to allow the row twice, and to call that the worst
case, on the argument that an owner is one writer. It is not: one session is
many processes, and until BUG_108 a hook that saved the copy it had loaded
earlier could lose what another had just written. How a write holds the
record is :doc:`record-lock`.

.. comp:: The session machine
   :id: COMP_MACHINE_SESSION
   :part_of: COMP_DOMAINS_SESSION

   ``data/machines/session.yaml``: a session's states and edges, from its first
   edit to its landing and teardown, which ``domains/session`` advances.
