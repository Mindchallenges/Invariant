``domains/stats``
=================

.. comp:: ``domains/stats``
   :id: COMP_DOMAINS_STATS
   :part_of: SUB_USE_CASES

   what a session took and what it cost. Not an FSM either, for
   the same reason ``memorystore`` is not: there is no lifecycle to advance, but
   there is a store with invariants over it and operations that repair them.
   Owns the join from a host session to an invariant session, the rebuildable
   raw store, and the rendered report. See ADR-002.

The two labelled arrows around ``stats`` — ``CLI -. injects .-> CCTEL``, dotted,
and ``CCTEL -- implements SampleSource --> STATS``, solid — are the same rule
applied to a case that could easily have inverted it (ADR-002 D2). Reading a host's
transcripts is host knowledge, and the arithmetic over what is read is not —
so ``core/stats`` declares a ``SampleSource`` protocol, ``hosts/`` implements it, and
the CLI injects the implementation. Had the domain imported the reader
directly, the arrow would have run ``domains → hosts`` and the binding would have
stopped being replaceable. The precedent is ``core/items``, which already defines
a model with pluggable backends.

``domains/stats → domains/session`` and ``→ domains/pipeline`` are horizontal, not
upward. The join from a host session to an invariant session is knowledge of
*what a session is*, which this document reserves to a domain; putting it in
the CLI would have traded a documentation edit for an architecture violation.
