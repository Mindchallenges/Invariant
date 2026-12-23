How hard a rule is, loosening and overriding
============================================

A level is **how a verdict is delivered, not a property of the rule's logic**.
That is what makes D10 and D11 compose: a project retunes policy without
touching code.

+-----------+----------------------------+----------------------------+
| Level     | At ``pre-tool-use``        | At ``stop``, at a          |
|           |                            | transition, in             |
|           |                            | ``invariant check``        |
+===========+============================+============================+
| ``block`` | the call is denied         | work stops                 |
+-----------+----------------------------+----------------------------+
| ``ask``   | the call goes to the       | work stops                 |
|           | **human**, with the        |                            |
|           | verdict as its reason      |                            |
+-----------+----------------------------+----------------------------+
| ``warn``  | the verdict is injected as | reported; nothing stops    |
|           | context; the call proceeds |                            |
+-----------+----------------------------+----------------------------+
| ``off``   | the rule does not run      | the rule does not run      |
+-----------+----------------------------+----------------------------+

**A project's own step** (ADR-021 D1, increment 1) takes its level from
its declaration, ``block`` when it says none, and ``enforcement.rules`` at
any config level re-levels it as it re-levels a registered rule, a lower
level included. A step's level is ``block``, ``warn`` or ``off``; ``off``
also means the lifecycle command does not run it. Its rule binds no host
event, so it is delivered at a transition, in ``session handoff`` and in
``invariant check``, never at ``pre-tool-use`` or ``stop``.

``ask`` is the newest and the one with a seam worth stating. The agent host's
permission contract has always carried an *ask* decision alongside allow and
deny — it routes the call to the operator with the reason attached — and this
library only ever emitted ``deny``, so a rule the project wanted to be *asked*
about had two settings, "stop the work" and "say nothing" (AUTH-01).

Its second row is the important one. **An ``ask`` delivered where there is
nobody to ask stops the work.** The ``stop`` hook's output is a decision the host
acts on, not a question it can put to anyone; a transition gate is evaluated by
a CLI command that may be running unattended. Passing there would mean a level
whose enforcement silently depended on which surface happened to evaluate it,
and this library's standing asymmetry decides that case: a spurious block is
visible and self-correcting, a silent pass is neither. What reaches those
surfaces instead is the override token below.

Loosening a built-in
--------------------

**Built (:need:`ADR-021 <DEC_ADR_021>` D6 to D8, increment 3,
:need:`DEC_ADR_021_I3`).** A configuration *loosens* a built-in when it sets
a registered rule below its level in the shipped ``standard`` profile
(``ask`` is below ``block``), chooses a profile that sets any rule there
(``loose``; ``strict`` sets none), or lets a ``methodology.extra_machines``
entry shadow a shipped machine, whose gates it then replaces. Each loosening
needs a ruling under ``enforcement.rulings``, keyed by the rule's id,
``profile`` or ``machine.<name>``, and holding ``by``, ``date`` (YYYY-MM-DD)
and ``reason``:

.. code:: yaml

   enforcement:
     rules:
       coverage.meets_floor: "off"
     rulings:
       coverage.meets_floor:
         by: owner
         date: "2026-11-15"
         reason: no coverage tool runs on this project yet

Under ``loose``, one ruling keyed ``profile`` covers every rule the profile
lowers (ruling 6), and a level the project sets no lower than the profile's
rides it; a level below the profile's needs its own. Raising a level,
choosing ``strict``, and re-levelling the project's own step (D1) need
nothing. A floored rule (below) is never loosened, whatever a ruling says.
The loosening is judged on the levels as configured, without
``INVARIANT_PROFILE`` or ``INVARIANT_DISABLE``: they are per-invocation
routes, and IDEA_049 is their own question.

Only the user records a ruling (ruling 3, D7). ``invariant rules loosen``
and ``invariant rules carry-over`` write it after a confirmation at a
terminal, and ``config.rulings_by_user`` refuses an agent's edit that adds
or changes one (cli.rst, "Rules and gates"). Both commands write the
project's own level: its in-repo manifest, or in a store project the
repository's ``store.repos.<key>`` block of the store's ``invariant.yaml``,
so a store serving several repositories is not loosened for the others. A
ruling set at the user level is refused at load: it records one project's
decision, and the user level is every project's default. A loosening set at
the user level is ruled in the project like any other.

A ruling's ``by`` and ``date`` show in ``config show --provenance`` with the
level that holds them, ``rules list`` marks each loosened rule with its
ruling, and ``doctor``'s ``rulings`` row lists what is recorded.

The override token, and why it is a grant rather than a flag
------------------------------------------------------------

Every gate the CLI evaluates can be passed deliberately — ``session transition --force --reason``, ``pipeline advance --force --reason``, ``item transition --force --reason`` — and each appends an override to the record. For a long time
the gates that actually stop an agent could not be: seven rules fire at
``pre-tool-use`` and five at ``stop``, and a blocking verdict there was final. No
flag, no marker, no prompt, no recorded exception. The only relief was editing
committed project policy, mid-task, to get past a single call (BUG_049).

::

   invariant override <rule.id> --reason '<why>' [--calls N]
   invariant override <rule.id> --clear

It is a **grant written down before the call**, and it has to be, because a
tool call is not a command the operator types: it carries no argument they can
add, and no environment a running host will re-read — a hook subprocess
inherits the environment the host was launched with, which is why
``INVARIANT_DISABLE`` cannot reach one mid-session.

.. mermaid::

   graph TD
       V["a verdict that stops the call"] --> A{"level"}
       A -- "ask, at pre-tool-use" --> H["the human decides, in band"]
       A -- "ask, anywhere else" --> S["work stops"]
       A -- block --> G{"an unspent grant<br/>for this rule?"}
       S --> G
       G -- no --> D["denied — the verdict is the reason"]
       G -- yes --> P["one call passes; the grant is spent"]
       P --> R["appended to session.overrides:<br/>rule, reason, surface"]

Four properties are deliberate:

- **Spending it is recorded**, in the same ``overrides`` list a forced transition
  writes to, naming the rule, the reason and the surface. An override that
  leaves no trace is indistinguishable from the gate never having run.
- **It is spent only where the verdict actually stops something.** A token
  burnt by a rule that was passing anyway would be gone at the moment the
  operator needed it.
- **It is consumed at the delivery surface, never inside ``core/rules``.** A rule
  is a question about the world, and asking it must not change the world.
- **An unspent grant is loud** — ``session status`` prints it above the fold,
  because a held override is enforcement the operator turned off and may well
  have forgotten.

**A grant naming a guideline** (ADR-012 ruling 4, IDEA_031 A3.7). The id may
name a guideline of the project's ruleset instead of a rule:

::

   invariant override <guideline-id> --reason '<why>'

The rule registry stays fixed, so the grant passes one guideline inside its
family gate, ``guidelines.mechanical_clean``, for one evaluation. In that
evaluation the guideline's new blocker findings are reported as passed by
override, naming the grant, and do not block. Everything else stands: its
unanswerable findings, its baselined and excepted ones, every warn finding and
every other guideline's. ``guidelines.baseline_only_shrinks`` reads no such
grant, because its failures concern the baseline, not a guideline. The grant
is refused unless the id names a pattern, boundary or cochange guideline at
``blocker`` in the ruleset of the tree in hand, and ``--calls`` above one is
refused. No guideline id may equal a registered rule id
(``guidelines.ruleset_valid`` refuses one), so the id never means both.

The four properties hold as they do for a rule:

- **Spending it is recorded** in ``session.overrides``, in the shape a rule's
  spend has, with surface ``cli``.
- **It is spent only where the verdict actually stops something:** at a
  ``pipeline advance`` that succeeds while the family gate blocks or asks in
  this project and passed only because of the grant. At ``warn``, or when the
  gate still fails on another finding, the grant is held and the command says
  so.
  A held grant belongs to the session, not to the pipeline: it stays until
  spent or withdrawn, so a later pipeline in the same session whose change has
  a new blocker finding of that guideline spends it, announced in that
  advance. It cannot do so quietly, because ``session status`` and every
  evaluation of the family gate name it; withdraw one you no longer mean with
  ``--clear``.
- **It is consumed at the delivery surface:** the CLI spends it after the
  advance. The gate reads it and never spends it, so ``pipeline gates``,
  ``check``, ``doctor`` and the oracle's gate cache can evaluate the gate as often
  as they like.
- **An unspent grant is loud:** ``session status`` prints it, and every
  evaluation of the family gate names it, used or not.

A grant on a judgement guideline passes its missing, stale or failing verdict
at ``guidelines.verdicts_complete`` and ``guidelines.blocking_verdicts``, and
never a verdict the user overturned (BUG_203, :need:`DEC_ADR_040_B203`): the
override is refused on a guideline the project owns, and a grant held from
before the overturn passes nothing. Only the user, on a guideline the user
owns, may give one over the overturn itself.

``ask`` and the token are not alternatives. ``ask`` puts the human in the loop at
``pre-tool-use`` and reaches nothing else; the token reaches ``stop`` too and
leaves a record, which a host-side approval does not — a human approval arrives
back through the host and is not observable to this library at all.
