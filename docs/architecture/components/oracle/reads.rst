What the machine says, as values
================================

The app's features are given values and never a document's keys, so that each decides what it
shows and none guesses (:need:`DEC_ADR_045_I5`, :need:`DEC_ADR_045_I14`).

.. comp:: ``oracle/reads``
   :id: COMP_ORACLE_READS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SCAN, COMP_ORACLE_HISTORY, COMP_ORACLE_SIGNALS, COMP_CORE_QUEUE, COMP_CORE_PLAINWORDS, COMP_DOMAINS_WORKITEM, COMP_ORACLE_SESSIONREADS, COMP_ORACLE_TITLES, COMP_ORACLE_WAITS, COMP_ORACLE_CHAIN, COMP_ORACLE_CALLREADS

   **Owns:** ``Reads``, one moment of the machine as frozen values
   (``patterns.rst#domain.value-object``): each ``Project`` with its tasks, the starts the
   chain follows, its sessions, its circles and what is offered now, the week's ``Usage``, which
   also says whether a loosened setting holds every project, and which settings those are
   (``loosened``). ``Reader`` fills them from the scan's assessed rows, the chain as
   ``chainview`` reads it, the history and the backlog's titles, once for every device and
   route, and keeps a read for two seconds, or until ``drop``: something was done from the
   app, so what was read may be so no more. ``Project.alone`` says whether nothing else starts beside what
   runs, which is never so in a batch until it is ending, and what holds a batch stands in ``idle`` as an idle chain's hold does
   (:need:`DEC_ADR_046_I8`). Nobody waits there for a read under way. What a
   read does not say is ``None`` here, never a guess, and a project that cannot be read says where the reading failed.
   ``Reads.task_of`` finds the task and the session a key names, by an entry or by
   a session. ``calls`` are the rows that wait for the user (:need:`COMP_ORACLE_CALLREADS`).
   ``Session.calls`` is what of a task calls for the user now, from :need:`COMP_ORACLE_CALLREADS`, ``asks`` what its agent waits
   for of that, ``signoff`` the request for the user's signature that waits, and ``comes_back`` how a conversation that is not
   open does (:need:`DEC_ADR_045_I15B`). What the chain knows of a lost conversation is left out where nobody can
   tell whether it is open. The reader is handed ``seen``, a row as its conversation shows it now, and the
   open sign-offs, so that every feature reads the same.
   It hands out the one limit a feature asks for by name (``UNALLOWED``), so none asks the chain.

   **Never does:** decide what anything means for the user; write; import ``hosts/``.

.. comp:: ``oracle/sessionreads``
   :id: COMP_ORACLE_SESSIONREADS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SIGNALS, COMP_ORACLE_ATTACH, COMP_CORE_PLAINWORDS

   **Owns:** ``about``, all that a session's row says beside what ``reads.Session`` has: its
   route and where on it it is, its plan, what waits or failed, the step that is due
   (``Due``), what stops it (``Stopper``) with the ways past it as the gate cache has them and which checkpoints
   were asked (:need:`DEC_ADR_044_I5`), its last events, its branch and folder. ``reads``
   hands it out as ``Reads.about``.

   **Never does:** word anything: a cause, a rule and a step keep the engine's names.

.. comp:: ``oracle/titles``
   :id: COMP_ORACLE_TITLES
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_PLAINWORDS

   **Owns:** what a task goes by, never an id: its item's title, the title of the item it
   serves, its label or its first prompt's first sentence where those are plain words. A line
   and a sheet name it alike because both ask here.

   And how its stop is named: ``stop_key``, ``session_stop`` and ``stop_of``, which ``reads`` hands out.

   **Never does:** read the backlog.

.. comp:: ``oracle/waits``
   :id: COMP_ORACLE_WAITS
   :part_of: SUB_ORACLE

   **Owns:** ``never_behind``, what keeps a queued task from ever starting. ``core/queue``
   judges each wait alone; behind an entry that can never start, a task can never start
   either, and what is to be decided is the first thing that failed or is gone.

   **Never does:** change a wait.
