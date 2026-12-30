``core/suggestions``
====================

.. comp:: ``core/suggestions``
   :id: COMP_CORE_SUGGESTIONS
   :part_of: SUB_ENGINE
   :uses: COMP_CORE_QUEUE
   :decided_by: DEC_ADR_045_B287

   **Owns:** what is done with an entry nobody decided yet, on a queue in memory. ``standing``: until when it is put off, on the day it
   is asked, a ``PutOff``, or ``None`` once it is counted, and ``until``, the same of an entry's word for it alone. ``times``: the days each way of putting off means, from one day on.
   ``awaiting``: the queued entries that wait for some of them, by their id, by their work item, or through a finished entry that left
   its rest to one or a failed one it tries again. ``behind``: the suggestions that wait for one, and those behind them. ``dismiss``: the
   edit that takes several off and lets every wait on them go, also of what is under way or failed.

   **Never does:** read or write a file or a clock; decide whether an entry is a suggestion by the project's own setting
   (``domains/queue`` does); say who may dismiss.

How it works
------------

.. mermaid::

   flowchart LR
       DQ["domains/queue: under the lock"]:::component -- "dismiss" --> THIS["core/suggestions"]:::component
       CV["oracle/chainview: what may be done"]:::component -- "standing, awaiting, behind" --> THIS
       DE["oracle/deeds: putting one off"]:::component -- "times" --> THIS
       CS["oracle/chainstep: is it to be said?"]:::component -- "until" --> THIS
       RD["oracle/reads: PutOff and times, handed on"]:::component --> THIS
       THIS -- "Entry, Queue, carriers_of, the retry a wait follows" --> Q["core/queue"]:::component

- ``dismiss`` replaces a wait by what is left of it, and drops one nothing is left of. A wait that never led to the suggestion is not
  touched, also one that can never be met.
- ``behind`` ends at an entry that is no suggestion of its own (``mode``): it stays, and what waits for it waits for something that is
  there.
- ``PutOff`` is a *Value Object* (``patterns.rst#domain.value-object``). The rest are functions and name none.
