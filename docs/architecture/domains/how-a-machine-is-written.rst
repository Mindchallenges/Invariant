How a state machine is written
==============================

The five domains, their state machines, and the storage layout. This is the
specification the engine is implemented against.

Three of the five are genuine finite state machines. ``memory`` and ``stats`` are
not — each is a store with invariants over it and operations that repair them
— and they belong here for the same reason the machines do: what they hold
drifts silently, and drift is undetectable without a script that checks it.

Declarative FSM format
----------------------

A state machine is a YAML file. The same schema serves methodologies, session
lifecycle, and work-item lifecycles, so there is one loader and one validator.

.. code:: yaml

   id: tdd
   kind: pipeline
   description: Test-driven development with a docs-first design phase.

   initial: designing
   terminal: [committed, abandoned]

   states:
     designing:
       description: Understand the change against the architecture docs.
       roles: [design]          # the docs-first read gate attaches here
       next: [red, abandoned]
     red:
       description: A failing test that fails on the reported symptom.
       next: [green, abandoned]
     green:
       description: Minimum change that makes the failing test pass.
       entry_gates: [test.new_test_fails]
       next: [refactor, reviewing, abandoned]
     refactor:
       description: Clean up under a green suite.
       entry_gates: [test.all_pass]
       next: [reviewing, red, abandoned]
     reviewing:
       description: Review, coverage, docs, and privacy before committing.
       roles: [review]
       entry_gates: [test.all_pass]
       next: [committed, red, refactor, abandoned]
     committed:
       description: Work is committed locally. Pushing is a session-level event.
       roles: [landing]         # docs.updated and the agent-role gates attach here
       entry_gates: [test.all_pass, coverage.meets_floor, privacy.clean]
     abandoned:
       roles: [abandon]         # reaching it is ungated

Every state, edge, gate and role above is quoted from the shipped ``tdd.yaml``;
only the descriptions are abridged, and the three ``#`` notes are added here. The
structure is the part a reader checks against the engine, so the structure is
the part that is verbatim. Note what it does **not** contain: no
``docs.updated``, no ``agents.*``. Those attach centrally
from the ``design`` and ``landing`` roles, so forking a methodology cannot silently
drop them — a rule the suite pins, and a rule an inline example that declared
them would teach people to break.

**A gate belongs to the outcome it protects, not to the state whose work
precedes it.** Almost every gate above is an ENTRY gate, and that is the
correction rather than a stylistic preference. Written as exit gates they fired
on every edge out of the state, and a state's edges do not all go the same
place: ``reviewing`` advertises four successors, two of which are retreats. A
review that discovered more TDD was owed was refused the retreat by
``coverage.meets_floor`` and ``agents.review_agent_ran`` — gates that exist to
permit *shipping* — so the choice was to satisfy ship gates on a change the
reviewer had just judged unfinished, or to do the work in the wrong state. Both
routes ended at ``--force`` (BUG_037).

Read the machine as preconditions and it comes out right on its own: you may
not start making a test pass until it has failed (``green``), may not clean up
except under a green suite (``refactor``), may not land without coverage, docs
and privacy (``committed``). The retreats then carry what their *destination*
needs, which is usually nothing, and always something the session can actually
produce from where it stands.

Two roles exist to carry this. **``landing``** marks the state a finished change
lands in, and is where the gates a methodology cannot opt out of are injected —
a pipeline machine that declares a ``review`` state and no ``landing`` state is
refused at load, because a role nothing carries injects nothing and the
omission would otherwise be invisible. **``abandon``** marks a state whose meaning
is that the work is being dropped; an edge into one takes only that state's own
entry gates, since the exit gates of the state being left all exist to protect
an outcome and this is the edge with no outcome to protect. Holding it to them
made finishing the precondition of stopping.

The remaining exit gate is the docs-first read, and it stays one for the reason
below: a pipeline starts in its design state, so as an entry gate there it
could never fail.

Fields:

- **``initial``** — the state a fresh instance starts in.
- **``terminal``** — states from which no transition is required; reaching one
  completes the machine.
- **``next``** — the whitelist of legal successors. A transition to anything not
  listed is rejected by the engine regardless of enforcement level; this is
  structural validity, not policy. ``--force`` can walk an edge that is not
  listed, and the record says it was forced. It can never enter a state the
  machine does not declare: that is refused with nothing written
  (:need:`DEC_ADR_001_B138`).
- **``entry_gates``** / **``exit_gates``** — rule ids that must return clean before
  the state is entered or left. Whether a failing gate *blocks* or merely
  *warns* is policy, resolved from the manifest at evaluation time. Prefer
  entry gates: see the note above on which of the two a given obligation
  actually is.
- **``red_phase``** — optional; which of this machine's states does
  proof-of-red. Only a machine declaring ``test.new_test_fails`` needs it, and
  only when that state is not literally called ``red``.

``red_phase`` exists because a rule cannot carry a state name that only one
machine has. ``test.new_test_fails`` selects its evidence by the phase a run was
recorded in, was written against ``tdd`` — which has a ``red`` state — and is
declared by ``bugfix``, which runs ``triaging → reproducing → fixing`` and has no
legal transition to any state called ``red``. Its own exit gate was therefore
satisfiable only by recording a run under a phase name the machine cannot
produce, which writes into durable evidence that the run happened in a state
the pipeline was never in (BUG_030). Renaming ``reproducing`` was rejected: the
state is named for what it proves, and a machine's vocabulary is not a
string comparison's to set. The rule now asks the machine, and a new
methodology answers the question by existing.

A gate names a rule id. The rule's implementation lives in ``core/rules``, which
is the escape hatch for logic YAML cannot express (D5).
