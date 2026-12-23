``domains/landing``
===================

.. comp:: ``domains/landing``
   :id: COMP_DOMAINS_LANDING
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D16, DEC_ADR_046_D17, DEC_ADR_046_I6, DEC_ADR_046_I7
   :uses: COMP_CORE_LANDINGTURN, COMP_CORE_GIT, COMP_CORE_PARTS, COMP_CORE_SHARING, COMP_CORE_VERDICTS, COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_DOMAINS_SESSION, COMP_DOMAINS_PIPELINE

   **Owns:** the operations a landing is made of: taking, waiting for and giving back the turn;
   taking in the base branch and keeping account of it; having the verdicts carried over; saying
   what is owed again; holding the turn around a merge; and the words for who lands and who waits.

   **Never does:** judge whether a verdict still holds (``core/verdicts``) or whether the tests are
   enough (``core/rules``); write a session's or a pipeline's record itself (it asks the domain that
   owns each); run the merge (the command line does); print; know a host.

- A *Service Layer* (``patterns.rst#enterprise.service-layer``): ``session turn``, ``session sync``,
  ``session merge`` and ``session resume`` run the same operations.
- **Handed in** (``patterns.rst#enterprise.dependency-injection``): the session and the pipeline
  domain, the clock, the sleep, and ``window``, a function from a host session to ``Window``: whether
  its process is gone, and whether it is at work. Without one, only the clock tells. Two more functions
  say which tasks have to land before a session, and which files it shared with another task.
- **A session that lands after another** (:need:`DEC_ADR_046_D15`) gets no place in the line while that one
  has not landed or ended, and leaves the one it has. ``wait`` goes on looking and joins then.
- **A session's sign** is read from its record: its state, whether its host ended, and its last
  report. ``stuck``, ``blocked`` and ``needs-user`` give up the turn: the reports with which a session
  waits, as ``core/sharing`` has them.
- **Waiting** looks every 2 seconds and sleeps in between. A look that changes nothing writes
  nothing, but for the sign of life once a minute.
- **``sync``** asks everything that can refuse it before git runs, as it always did. A rebase that
  stops is undone, and the files where both changed the same lines are named. Those that are common, or
  that the session shared with another task, are named apart, since only they may be brought together by
  hand.
- **The account** goes on the session's record first, then the verdicts are carried over. If the
  process dies in between, nothing is carried over: slower, never wrong.
- **``merging``** holds the turn around the merge and the project's steps after it. It refuses when
  somebody else has it. Afterwards the turn goes to the next one; after a refusal it stays with a
  session that had taken it before, and is given back when the merge itself took it.
