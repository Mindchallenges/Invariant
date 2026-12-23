``core/plan``
=============

.. comp:: ``core/plan``
   :id: COMP_CORE_PLAN
   :part_of: SUB_ENGINE

   **Owns:** Reading a session's deliverable set: the entries, the next number, how far
   along it is, and how to render it

   **Never does:** Change one; know where the list is stored, or that a session
   is what holds it

``SESSION → PLAN`` is the newest arrow into ``core/``, and it is drawn for the
reason ``SESSION → STATS`` is. The deliverable set a session owes is *stored* on
the session document and *mutated* by the domain, which owns the store, the
locking and the refusals — but the questions asked of it are arithmetic over a
list, and a rule will have to ask them. A rule lives in ``core/rules``, and
``core/`` may not import ``domains/``, so a plan reader inside the domain would be
a question the layer above cannot reach and the layer below may not. The
precedent is exact: ``core/stats.breakdown`` does the arithmetic that
``domains/stats`` renders.

``CLI --> PLAN`` is the second caller that arrow was drawn for. ``session plan show`` renders the checklist and ``session status`` and ``session list`` report how
far along it is, and all three read ``core/plan`` directly rather than through
the domain — the domain owns the mutations, and asking it to also own the
arithmetic would put a read-only question behind a store, a lock and a set of
refusals that have nothing to say about it. The CLI reaching past a domain into
``core/`` is downward and therefore allowed, and it is the same shape as
``CLI --> RULES``.

What that arrow must not become is a second renderer. ``core.plan.render_lines``
is the only place a plan is turned into lines, because the numbers it prints
are the numbers ``session plan done <n>`` takes, and two renderings of one list
is two chances for those to disagree.

One judgement in that module is worth naming here because it is the kind that
gets re-decided by accident. An **empty** plan is not a complete one — a
session with no deliverables is *unplanned*, not *finished* — and the obvious
inline spelling, ``done == total``, is ``True`` for an empty list. Written at three
call sites it would be written wrong at one of them, so it is computed once, in
``core/plan.progress``, and every caller reads the answer.
