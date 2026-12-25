The two override lists
======================

The session record carries two, and the difference between them is tense.

+-----------------------+----------------------+----------------------------------------+
| Field                 | Holds                | Written by                             |
+=======================+======================+========================================+
| ``overrides``         | overrides that have  | a forced transition, a structural edge |
|                       | been **spent**       | walked deliberately, a one-shot token  |
|                       |                      | consumed at a hook                     |
+-----------------------+----------------------+----------------------------------------+
| ``pending_overrides`` | grants nothing has   | ``invariant override <rule> --reason`` |
|                       | spent **yet**        |                                        |
+-----------------------+----------------------+----------------------------------------+
| ``standdown``         | enforcement held for | ``invariant standdown --reason`` — see |
|                       | an **interval**      | below                                  |
+-----------------------+----------------------+----------------------------------------+

A structural edge is one the machine does not declare between two states it does,
or the step out of a state it does not declare (:need:`DEC_ADR_001_B138`). The row's
``structural`` says so and its ``from`` names the state left.

``overrides`` is the audit trail and has always existed. ``pending_overrides`` is
the half that was missing, and it exists because of where the gates that stop
an agent actually live. Every gate the CLI evaluates could already be passed
with ``--force --reason``; twelve rules are evaluated by *hooks*, and a blocking
verdict there was final — no flag, no marker, no prompt, no recorded exception
(BUG_049). A hook fires on a tool call, which carries no argument the operator
can add and no environment a running host will re-read, so the appeal has to be
something written down **before** the call and found by it.

.. mermaid::

   stateDiagram-v2
       [*] --> granted: invariant override <rule> --reason
       granted --> granted: a call that rule did not stop
       granted --> spent: the call it was granted for
       granted --> withdrawn: invariant override <rule> --clear
       spent --> [*]
       withdrawn --> [*]

The self-loop is the property worth stating: a grant is consumed only where the
verdict **actually stops the call**. A token burnt by a rule that was passing
anyway would be gone at the moment the operator needed it. Consumption happens
in the host adapter, at the delivery surface, and never inside
``core.rules.evaluate`` — a rule is a question about the world, and asking it must
not change the world.

One check takes no grant: ``config.rulings_by_user``, which keeps an agent from writing the user's
word. The command refuses it (:need:`DEC_ADR_044_I2`).

Spending one appends to ``overrides`` with the rule, the reason and the surface
that spent it, so the compliance record shows a gate passed deliberately rather
than a gate that quietly did not fire. An unspent grant prints in
``session status``, because a held override is enforcement the operator turned off
and may well have forgotten.

A grant may name a guideline instead of a rule (ADR-012 ruling 4). It is held
and spent in the same shape, with the guideline id as its ``rule``, and the gate
it passes is the guideline's family gate: ``guidelines.mechanical_clean`` for a
pattern, boundary or cochange guideline (A3 increment 7), and
``guidelines.verdicts_complete`` for a judgement guideline, whose missing, stale
or failing verdict it passes, a warn guideline's included (A4 increment 5,
DN-9). Each gate reads only the grants of its own kind, names them with their
reasons, and carries what each passed in ``Verdict.overridden``; the CLI's
``pipeline advance`` is the one surface that spends a guideline grant, and only
where the gate stops work and passed because of the grant. The self-loop holds
across pipelines: a guideline grant nothing spent stays in ``pending_overrides``
for the rest of the session. Where the family gate warns, as both do in ``loose``
and ``standard``, nothing spends it, so it holds until ``--clear``; ``session status``
names it and its gate, and every evaluation of the gate names it.

A grant row is ``{rule, reason, calls, granted}``, with ``by`` and ``signed``
where the user gave it, and ``over`` where the user gave it over an overturn
(BUG_203, :need:`DEC_ADR_040_B203`). ``over`` names that overturn, by the start
of the pipeline holding it and the place of the user's fail in its
``evidence["verdicts"]``. A verdict the user overturned is passed by a grant
only when ``over`` names the overturn that stands; every other grant on the
rule stays held and passes nothing, whichever came first. The key is additive:
a grant without it, one an older build wrote included, was given over no
overturn.

.. mermaid::

   stateDiagram-v2
       [*] --> judged: a verdict is recorded
       judged --> overturned: the user overturns it
       overturned --> overturned: a fail, or a new pipeline
       overturned --> judged: the change differs, then a pass or na
       judged --> overturned: the change is put back to what was overturned
       overturned --> passed: the user's own grant over this overturn (owner user only)
       judged --> passed: a grant on the rule, for one evaluation
       note right of overturned
           an override is refused on a rule the project owns,
           and a grant from before passes nothing
       end note

Standing enforcement down
-------------------------

``Session.standdown`` is the third of these fields and the only one that is a
state rather than a list. It answers the want the other two cannot: *stop
asking for the next while*.

None of the routes that looked like this were it. ``loose`` is an observation
mode and still blocks ``session.no_edit_in_main_checkout`` and ``privacy.clean``,
correctly. ``INVARIANT_DISABLE`` takes exact ids with no wildcard and no ``all``,
and an environment variable does not reach a hook mid-session anyway — the hook
subprocess inherits what the host was launched with. What was left was editing
committed project policy for the duration of one task, which either lands in a
commit by accident or quietly becomes the project's real policy (IDEA_003).

Three properties are what make it a control rather than a hole:

- **Expiry is derived, not stored.** ``core.rules.standdown_in_force`` recomputes
  on every evaluation whether the hold still applies, from the pipeline the
  scope names. Nothing has to run for it to lapse, which matters because an
  expiry that depends on a later command running is an expiry that does not
  happen. The default scope is the shortest useful one — the current pipeline,
  or, where none is running yet, the next one to start: a hold thrown for work
  outside a pipeline waits rather than expiring, because expiring on ``pipeline start`` would undo it before anything ran under it (BUG_052).
- **``privacy.clean`` is held out unless named.** It is the one gate whose
  failure cannot be undone after the fact; nothing un-writes an identifier out
  of a published history. Folding it in costs ``--include privacy.clean``, a
  separate sentence the operator wrote.
- **It is loud on every turn.** ``build_context`` puts it above the lifecycle
  lines, and each held rule reports ``stood down — <reason>`` rather than
  vanishing — so a held gate reads as a ``[skip:BLOCK]`` on the default verdict
  stream rather than as a pass.
