``domains/queue``
=================

.. comp:: ``domains/queue``
   :id: COMP_DOMAINS_QUEUE
   :part_of: SUB_USE_CASES

   the queue's operations (:need:`ADR-027 <DEC_ADR_027>` D2,
   :need:`DEC_ADR_027_D10`). Not an FSM. A ``ref`` and a ``brief`` are vetted
   by the handoff note's own check (``domains/session.vet_line``); a ``ref``
   shaped like one of the project's work-item ids must name an item
   ``domains/workitem`` finds in no terminal state; a ``ref`` an open entry
   already holds is refused. Each edit goes through ``core/queue.editing``.
   The CLI writes through it; the oracle reads the record and never this.
   Increment 2 adds an entry's ``propose`` mode and the chain's writes the
   CLI makes for the watcher: ``begin``, ``mark`` and ``fail``, which marks a
   failed start and queues ruling 9's triage and one retry at the head in one
   locked edit (:need:`DEC_ADR_027_D18`, :need:`DEC_ADR_027_D20`).
   Increment 5 adds the backlog mirror (``mirror``: one idempotent
   reconcile over the main checkout's backlog, by rank), ``link`` and
   ``add --serves``, and ``after_reproduce``, which routes a reproduce-first
   session's verdict (:need:`DEC_ADR_027_D44` to :need:`DEC_ADR_027_D51`).
   ADR-027 increment 7 (ruling 22, :need:`DEC_ADR_027_D65` to
   :need:`DEC_ADR_027_D68`) adds waits: ``add`` with ``waits_on`` and
   ``wait_on``, each dependency checked before the lock is taken and again
   under it (an unknown entry, a work item that names no item, a label, the
   entry itself, a cycle and a dependency that can never finish are refused;
   an entry whose ref is a work item is stored as that item; a finished one
   is said in ``notes``); ``remove`` refusing an entry a queued entry waits
   on, naming the waiters; the mirror keeping such an entry; ``fail``'s retry
   carrying the failed entry's waits; and ``strand``, the chain's write that
   marks an entry whose wait can never finish failed with its reason
   (:need:`DEC_ADR_027_D78`). Since ADR-027 ruling 25 (BUG_194,
   :need:`DEC_ADR_027_D80`) ``wait_on`` and ``add`` (its ``waits_on`` and
   its ``retry_of``) refuse a write that closes a loop through
   ``core/queue.loop_through``, naming the loop and the wait to drop, and
   ``carrier_problems`` passes the queue's own loop judgement through.
   ADR-032 increment 6 adds the plan page's write (``render``,
   ``PageRendered``, :need:`DEC_ADR_032_I6`): under the queue's lock it
   reads the record, the need ids the docs project declares
   (``core/docformat.rst_directives`` over its ``.rst`` files, the types
   from ``core/needs``) and the live sessions' plans (through an inert
   store, as the mirror reads them), asks ``core/queue.render_page``,
   scans the text for privacy, and writes ``plan.rst`` unless a file
   without the marker is there. Every write above renders the page again in
   the same lock, after the record; a refusal never fails the edit and is
   kept in ``notes`` for the CLI to print. ADR-031 increment 3 places a
   session's ``add`` (``added_by`` a session, no ``at``) by rank among the
   queued ranked entries (the mirror's and those placed by rank), each
   ranked by its item in the main checkout's backlog, else by the ``rank``
   it carries, else last; it refuses a session's free label with no
   priority, and a user's ``priority`` or ``tier``. The mirror ranks its
   inserts against the same entries (:need:`DEC_ADR_031_D10`,
   :need:`DEC_ADR_031_I3`).
   ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D73` to
   :need:`DEC_ADR_027_D77`): ``requeue`` takes a position (``None`` keeps the
   entry where it stands; a user's Retry names 1, a yield the user's or none);
   ``done``, a queued or started entry closed by the user's ruling, refused
   for one already done or failed; ``add`` with ``retry_of``, checked under
   the lock against ``core/queue.live_retry`` (a failed entry of the same ref
   with no live retry), stored as the work's first entry and taking the
   failed entry's brief, waits and mode when none are given; the removal of
   a failed entry's live retry by that entry (``remove_retry``); and
   ``fail``'s triage brief filled with ``{entry}``, ``{ref}`` and
   ``{reason}`` only, never the retry's id.
   ADR-038 increment 1 (ruling 5, :need:`DEC_ADR_038_D3`,
   :need:`DEC_ADR_038_I1`): ``fail`` only marks the entry failed with its
   reason, queuing no triage and no retry; ``prune_triage`` removes every
   entry with ``triage_of`` (``queue prune --triage``), keeping and naming
   one a queued entry waits on; ``add_continuation`` puts a session's
   continuation at the head, ``resumes`` naming it (:need:`DEC_ADR_038_D5`).
   ADR-043 increment 5 (:need:`DEC_ADR_043_D9`, :need:`DEC_ADR_043_I5`):
   ``accept`` turns a queued entry of the ``propose`` mode into an ordinary
   one where it stands, its mode cleared and nothing else changed, under the
   lock and with ``expect_at`` checked as ``move`` and ``remove`` check it;
   an entry that is not queued or not a proposal is refused, writing nothing.
   ADR-035 increment 2 (:need:`DEC_ADR_035_D6`, :need:`DEC_ADR_035_D7`,
   :need:`DEC_ADR_035_I2`): the ``RecordCommitter`` protocol (one
   operation, ``commit(paths, message)``, answering a note when it could not
   commit; a Strategy) and ``NoCommit``, its Null Object, the default, both
   in ``domains/recordcommit`` since ADR-036 (:need:`DEC_ADR_036_D2`). After
   each write and its page render, and after ``render``'s own write, still
   under the queue's lock, the domain hands the queue file and the page to
   the committer injected by the CLI with ``Queue: <verb> <entry id>[,
   <id>...]``, the ids the edit changed; a note is kept in ``notes`` and
   never fails the edit. The queue's path is resolved under the lock. A page
   in a data store is rendered with no needs, every linked item plain text
   (:need:`DEC_ADR_035_D8`). It never imports ``core/stores``. ADR-035
   increment 4 (:need:`DEC_ADR_035_D7`, :need:`DEC_ADR_035_I4`): the
   ``QueueHome`` factory the CLI injects (an Abstract Factory: the
   manifest and the committer of one home, as the project stands now) is
   asked once the lock is held, by every edit, ``mirror`` and ``render``,
   and its pair replaces the domain's, so a writer that waited out a queue
   move's landing writes and commits in the new home; with none injected
   the domain keeps what it was built with.
   ADR-037 increment 7 (IDEA_087, :need:`DEC_ADR_037_D22` to
   :need:`DEC_ADR_037_D28`): the gate on an entry's model. ``EntryModels``,
   the port it owns (``line``, ``forbidden``, ``project``, ``sign``,
   ``verify``), injected by the CLI; ``add`` takes ``model`` (a retry's taken
   from its failed entry) and ``by``, refuses a model of the wrong shape or
   one the forbidden list holds, and, where ``core/modelline.ModelLine``
   says the model needs a signature, runs every check that writes nothing,
   asks ``sign`` with the add's planned confirmation outside the lock, and
   writes the entry with ``model`` and ``signed`` in the locked add;
   ``set_model``, a queued entry's switch (ruling 20); ``add_continuation``
   taking the model of the entry that started or continued the session, its
   own signature asked the same way (ruling 23); ``launch_model``, the model
   a window launched for an entry runs on (``LaunchModel``): the entry's
   below the line, else the entry's when ``core/queue.signature_problem``
   finds nothing, else none, with a note. With no port injected an entry
   naming a model is refused and the launch answers none: the gate fails
   closed. ADR-037 increment 8 (IDEA_084, :need:`DEC_ADR_037_D32`):
   ``add_continuation`` catches ``core/signing.SigningDeclined`` and queues
   the continuation with no model, its reason and a ``told`` line saying the
   model was declined; ``add`` and ``set_model`` let the decline through,
   writing nothing. BUG_196 (:need:`DEC_ADR_038_D16`): ``requeue`` and
   ``after_reproduce`` make ``core/queue``'s edits of those names under the
   lock, rendered and committed as before. ADR-046 increment 3
   (:need:`DEC_ADR_046_D2`, :need:`DEC_ADR_046_I3`): ``add`` takes ``parts`` or
   ``unknown`` (the reason nobody can say them), and ``declare`` replaces both on a
   queued entry; each is vetted by ``domains/parts`` before the lock is taken, so a
   refusal writes nothing. A retry added by hand has the failed entry's unless it names
   its own. Which files are common it asks of the function the CLI injects. ADR-046 increment 7
   (:need:`DEC_ADR_046_D22`, :need:`DEC_ADR_046_I7`): ``say_started``, the parts of an entry that has
   started, said by its own session. Under the queue's lock it hands the entry and a function that
   writes it to ``domains/looks``, which decides under the next lock whether to call it. ADR-046 increment 8
   (:need:`DEC_ADR_046_D23`, :need:`DEC_ADR_046_I8`): ``offers``, the entries that could be one session, and ``join``, which makes
   them one under the lock; ``core/joining`` judges both.
   :need:`DEC_ADR_045_I7`: ``unwait`` drops one wait of entries or all of them,
   all or none; ``retry`` queues a failed entry's work again, as ``add`` with
   ``retry_of`` would, where the first entry that waits on it stands, a model
   that needs the user's signature signed again outside the lock, and the entries
   joined into it with it (:need:`DEC_ADR_046_I8`);
   ``remove_all`` takes several off in one edit; and each of these, with
   ``done``, takes ``unchanged``, the queue's digest as it was when the edit was
   asked about.
   :need:`DEC_ADR_045_I18B`: ``add`` and ``set_model`` take an ``effort``, held to the host's levels the port
   ``EntryModels`` gives (``efforts``), and ``sign``, which has both signed though the model line would not
   ask; ``set_model`` takes ``unchanged`` and leaves what is not named as it is. What is signed names the entry as it would then
   be, with the entries joined into it. ``launch_model`` answers the effort beside the model: an entry that carries a signature is
   held to it whatever the line says, and where it does not hold both are the project's, with the reason in plain words and once more
   with its ids. A retry and a continuation keep the effort.
   :need:`DEC_ADR_045_I24B`: ``sort_notes`` answers the open entry "Sort your notes" (``core/queue.SORTING``) or adds it, under the lock, before the first
   queued entry, as the oracle's, with its first prompt filled with its own id and ``thing:notes`` as what it changes; ``move`` marks an
   entry that goes up as placed by hand, and the place of a new item is looked for behind the last such one; one that goes down loses the mark.
   :need:`DEC_ADR_045_I26C`: ``add`` takes the user's own ``words``, vetted by ``domains/session.vet_text``, and makes the label from them (``called``, which the plan of the app asks too); a place in words (``next_up``, ``after``), found under the lock; and a route
   (``methodology``). One with fewer checkpoints than the project's own, which ``core/settings`` judges over ``OwnRoute``, is written only with a signature, which then covers all that is asked, or with a yes that the CLI asked for at a terminal (``confirmed``).
   ``launch_model`` answers the route beside the model and the effort. ``lane_for`` is the route a session's pipeline runs on: the entry's, or another with no fewer checkpoints; one with fewer is refused. A retry and a continuation keep the route and name the entry whose yes it is.
   :need:`DEC_ADR_045_B287`: ``put_off`` puts a suggestion off until a day or with none, or brings it back, and ``dismiss`` takes several off in one edit,
   lets go of what waits for them (``core/suggestions``) and keeps the items they name as ``dismissed``. ``mirror`` passes over a dismissed item, and forgets it once it is open no more. Each takes ``unchanged`` and refuses an entry that is no suggestion: one of the ``propose`` mode, or one the
   project's own chain setting offers. ``accept`` clears ``put_off``.
