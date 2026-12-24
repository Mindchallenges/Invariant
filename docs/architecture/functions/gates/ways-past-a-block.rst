The ways past a block
=====================

What happens between a guideline gate that fails and the list a person or an agent reads
(:need:`DEC_ADR_044`, :need:`DEC_ADR_044_I1`). The list is worked out once, as data, and each surface
draws that data. None of these surfaces holds a way's words, and no guideline gate advises one. The
engine's own gates still do, until ADR-044's increment 2.

.. mermaid::

   sequenceDiagram
       participant S as pipeline advance, check, pipeline ack
       participant G as the gate (core/rules)
       participant B as core/blocked
       participant A as who refuses the command
       participant R as core/routes
       S->>G: evaluate
       G-->>S: a verdict that fails, with stopped
       S->>B: choices(context, verdicts, the step)
       B->>B: one case a rule, whichever gates it stops
       loop for each case
           B->>A: would the pass, the standing pass, the lowering, the removal, the known list be taken?
           A-->>B: nothing, or a refusal: one plain sentence, one full text
           B->>R: choices(case)
           R->>R: each way's offer: open, or why not
           R-->>B: what follows, the open ways, the others with their reason
       end
       B-->>S: the choices
       S->>R: lines, for a terminal
       S-->>S: --json carries the same as data

**What follows** if the work lands without a fix comes from how the rule is checked, never from the
rule's text. Every engine and every kind of check declares one of six answers:

.. list-table::
   :header-rows: 1
   :widths: 14 40 46

   * - Answer
     - Declared by
     - After a pass
   * - ``file``
     - expressions, imports, a registry's open entry, a finding over whole files
     - the next change to that file stops again
   * - ``change``
     - a rule answered by a test, one about the tree or the map
     - the next change that needs it stops again
   * - ``step``
     - a gate at one action
     - asked again at the next such action
   * - ``main``
     - markers, two files that change together
     - never asked again: it counts as already there
   * - ``once``
     - a finding over the change
     - never asked again: no later inspection is given this change
   * - ``history``
     - the privacy gate
     - never: it stays in the history

**Whether a way is open** is decided by the code that would refuse its command, and by whether the
command would clear this case:

.. list-table::
   :header-rows: 1
   :widths: 24 38 38

   * - Way
     - Asked of
     - Closed as well where
   * - Give it a one-time pass
     - ``guideline_override_refusal``
     - something could not be read or run, or there is no task to keep it with
   * - Give this line, or this file, a standing pass
     - ``exception_refusal``
     - a place has no fingerprint (a line); no file set aside would clear it (a file)
   * - Make the rule only warn
     - ``lowering_refusal``
     - it would stop the work as a warning too
   * - Remove the rule
     - ``removal_refusal``
     - never
   * - Record today's findings as known
     - ``KnownList.refusal``
     - never; what cannot be read of the list or the main branch is a refusal of its own
   * - Pass every checkpoint, this once
     - the step that was refused
     - nothing here is a step

A change to who may take a way is made in the function in the middle column. The list on every surface
follows without an edit.

**Two readers.** A refusal has a sentence for a person, plain and without an id, and the text the
command prints. The list shows the first, the refused command the second.

**When the rules cannot be read** (the ruleset, the known list, or the main branch to compare with), no
rule can be named. The case is the gate's own: fix it, or push the step through.

Still to come: the engine's own gates (:need:`DEC_ADR_044`, increment 2), a rule's own sentence
(increment 3), a stuck task that carries the list (increment 5). A signing request carries it since
increment 4 (:doc:`/architecture/functions/signing/ways-to-settle`).
