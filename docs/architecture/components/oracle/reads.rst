What the machine says, as values
================================

The app's features are given values and never a document's keys, so that each decides what it
shows and none guesses (:need:`DEC_ADR_045_I5`, :need:`DEC_ADR_045_I14`).

.. comp:: ``oracle/reads``
   :id: COMP_ORACLE_READS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SCAN, COMP_ORACLE_HISTORY, COMP_ORACLE_SIGNALS, COMP_CORE_QUEUE, COMP_CORE_SUGGESTIONS, COMP_CORE_PLAINWORDS, COMP_DOMAINS_WORKITEM, COMP_ORACLE_SESSIONREADS, COMP_ORACLE_TITLES, COMP_ORACLE_WAITS, COMP_ORACLE_CHAIN, COMP_ORACLE_CALLREADS, COMP_ORACLE_LINEWORDS, COMP_ORACLE_MOMENTS, COMP_CORE_ERRORS, COMP_CORE_MANIFEST, COMP_CORE_SPACE

   **Owns:** ``Reads``, one moment of the machine as frozen values
   (``patterns.rst#domain.value-object``): each ``Project`` with its tasks, the starts the
   chain follows, its sessions, its circles and what is offered now, the week's ``Usage``, which
   also says whether a loosened setting holds every project, and which settings those are
   (``loosened``), or that they cannot be checked (``Usage.unchecked``). ``Reader`` fills them from the scan's assessed rows, the chain as
   ``chainview`` reads it, the history and the backlog's titles, a new one each time it is asked. When it is asked, and who gets
   which read, is :need:`COMP_ORACLE_AHEAD`'s (:need:`DEC_ADR_050`). ``Project.alone`` says whether nothing else starts beside what
   runs, which is never so in a batch until it is ending, and what holds a batch stands in ``idle`` as an idle chain's hold does
   (:need:`DEC_ADR_046_I8`). What a
   read does not say is ``None`` here, never a guess, and a project that cannot be read says where the reading failed.
   ``Project.items`` are its work items by id (``Item``: the title, how it stands, open, delivered or closed, and the needs it says
   decide it), out of the same read of the backlog the titles are from (:need:`COMP_ORACLE_PROJECTREADS`); a ``Task`` has the item it ``serves``, the ``increments`` it
   carries and the ``commit`` its landing is, for who leads from a task to its design, and says whether it ``sorts_notes``, whether the
   backlog put it on the line (``mirrored``), which then starts it by a setting of its own, whether by that or the line's own setting only the user starts it (``by_hand``), and whether the line goes past it, since it is only a
   suggestion (``aside``) (:need:`DEC_ADR_045_I24B`). Of a suggestion it says until when it is ``put_off``, which tasks wait for it (``awaited``) and which suggestions
   stand ``behind_it`` (:need:`DEC_ADR_045_B287`), and its title ``whole``, which a line cuts; an ``Item`` has its whole ``text`` for one that was made without words.
   ``Usage`` has all that is known of the week's budget: both shares and when each starts anew, the limit, when it was read, and whether the user said go ahead since.
   It carries the free space too (``space``, :need:`DEC_ADR_051_D8`), which can hold every line as the budget does: the reader asks for it once at each read, against the user's limits as they are then, and ``short`` says that nothing starts by itself for want of it. ``None`` is a machine nobody asked.
   What the chain says of that hold is as old as the watcher's last step, so ``Idle.withheld`` is worded anew with this read's number, and is ``None`` once there is room. ``Idle.sole`` says that the limit it names is all that holds the line, as far as the chain knows.
   ``Reads.left`` is what no task has and nobody is called for, a conversation or a folder (``Left``), ``Project.stayed`` are the tasks that stay behind: their conversation is not known to be open, nothing of them calls, and they have landed or no task under way on the line has them, so that no card and no stop around now leads to one (:need:`DEC_ADR_045_I27B`). ``Project.landing`` says that a task which has landed still holds the line, since work in its conversation goes on or that is about to close. A ``Start`` has all the chain keeps of it, the tries to reopen its conversation among them, whether these are ``spent``, and whether a bug is proved first; ``followed`` gives that as the technical details have it, for every screen alike. ``Reads.older`` is what Oracle runs and what is installed, while the two differ (``Older``). ``Project.pause`` says who paused it (``Pause``), and ``called`` what a session goes by, for who names one that is no row any more (:need:`DEC_ADR_045_I26B`).
   ``Reads.task_of`` finds the task and the session a key names, by an entry or by
   a session, ``Reads.entry_of`` the task alone, by its entry, however it stands. ``Task.route`` is the route a task has of its own, ``Session.route`` the one a session is on, both in words (``route_words``, which the reader is handed), or ``None``. ``Task.effort`` is in words, which the reader is
   handed (``effort_words``). ``calls`` are the rows that wait for the user (:need:`COMP_ORACLE_CALLREADS`).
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
   :uses: COMP_ORACLE_SCAN, COMP_ORACLE_SIGNALS, COMP_ORACLE_ATTACH, COMP_CORE_PLAINWORDS

   **Owns:** ``about``, all that a session's row says beside what ``reads.Session`` has: its
   route and where on it it is, its plan, what waits or failed, the step that is due
   (``Due``), what stops it (``Stopper``) with the ways past it as the gate cache has them and which checkpoints
   were asked (:need:`DEC_ADR_044_I5`), its last events, its branch and folder, its conversations by their ids, when the last one ended, the documents it holds and waits for (``Held``, ``Queued``), the steps its project owes (``Owed``) and what its conversation runs in (``Program``). ``reads``
   hands it out as ``Reads.about``. ``left_of`` says the same of a row no task has: whether it is a folder or a conversation, how that stands in the scan's own word, and the step that is due, with why it is none that can be run
   (:need:`DEC_ADR_045_I26B`). A row that calls for the user is none. ``spelled`` is what a conversation no task has goes by, out of the name of its window: ``opened_as`` says it of a row,
   and whoever opens one asks it beforehand (:need:`DEC_ADR_045_I26D`).

   **Never does:** word anything: a cause, a rule and a step keep the engine's names.

.. comp:: ``oracle/titles``
   :id: COMP_ORACLE_TITLES
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_PLAINWORDS

   **Owns:** what a task goes by, never an id: its item's title, the title of the item it
   serves, its label or its first prompt's first sentence where those are plain words. A line
   and a sheet name it alike because both ask here. ``whole_title`` is the same uncut, for a suggestion that is read.

   And how its stop is named: ``stop_key``, ``session_stop`` and ``stop_of``, which ``reads`` hands out.

   **Never does:** read the backlog.

.. comp:: ``oracle/moments``
   :id: COMP_ORACLE_MOMENTS
   :part_of: SUB_ORACLE

   **Owns:** how a time is said, by the Mac's own days: ``at`` as the technical details have it, ``day`` ("12 Dec"), ``whole_day`` ("12 December"), ``back_on`` ("tomorrow, 13 December"), ``since`` ("since yesterday") and ``lasted``, for how long something is so ("2 days"). ``reads`` hands them on to the features, and the host's own cards ask here (:need:`DEC_ADR_045_I27B`).
   ``lasted`` and ``linewords.span`` count alike from a minute on, and are two because of what is shorter. On a line and in the budget something may have only just begun or been read, so ``span`` says "less than a minute". A task's technical details,
   the leftovers and the sheet of a step ask ``lasted``, which begins at "1 minute". One function would change the sentences of one of the two.

   **Never does:** know what the time is of.

.. comp:: ``oracle/waits``
   :id: COMP_ORACLE_WAITS
   :part_of: SUB_ORACLE

   **Owns:** ``never_behind``, what keeps a queued task from ever starting. ``core/queue``
   judges each wait alone; behind an entry that can never start, a task can never start
   either, and what is to be decided is the first thing that failed or is gone.

   **Never does:** change a wait.
