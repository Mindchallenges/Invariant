``core/queue``
==============

.. comp:: ``core/queue``
   :id: COMP_CORE_QUEUE
   :part_of: SUB_ENGINE

   **Owns:** The queue record (:need:`ADR-027 <DEC_ADR_027>` D2,
   :need:`DEC_ADR_027_D10`): its JSON format, read in full or refused naming
   what is wrong, an unknown key kept on the document and on each entry
   (BUG_061); the pure edits (``add`` with an id minted from ``next`` and
   never reused, ``remove``, ``move``, positions counted from 1) and the
   questions (``head``, the first queued entry; ``holding``, the open entry
   for a ``ref``); where a project's queue is (``queue_path``: a store
   record's joined path, else the repository's main checkout at the
   project's place); the edit under the state root's ``locks/queue.lock``
   with an atomic replace (``editing``); since increment 2, an entry's
   ``mode`` (``propose``), ``triage_of`` and ``retry_of``, and ``mark``
   (:need:`DEC_ADR_027_D20`); since increment 5, an entry's ``serves`` and
   ``blind``, the document's ``mirrored``, ``serving``, ``BACKLOG``, the
   backlog's rank (``rank_key``, ``natural``) and the reproduction's outcome
   words (:need:`DEC_ADR_027_D46` to :need:`DEC_ADR_027_D48`,
   :need:`DEC_ADR_027_D51`); since ADR-032 increment 6 the plan page
   (:need:`DEC_ADR_032_I6`): the record's digest (``queue_digest``, canonical
   JSON), where the page lives (``plan_page``: ``plan.rst`` in the docs
   project read against the main checkout, or no page and why), the page's
   text (``render_page``: the managed marker through ``core/guidelines``, the
   queue's digest, the entries with each linked item a ``:need:`` reference
   or plain text, then the open sessions' plans through
   ``core/plan.render_lines`` as of a date it is handed; ``SessionPlan``),
   the digest a page names (``page_digest``), and how a page stands against
   the record (``page_standing``); since ADR-031 increment 3
   (:need:`DEC_ADR_031_I3`) an entry's ``rank`` (``{tier, priority}``) and
   ``placed`` (``rank`` or ``hand``), ``USER``, a free label's rank (``label_key``),
   ``LAST``, and ``ranks_after``, which compares two ranks, by priority and
   tier only where either side is a label

   Since ADR-031 increment 7 (BUG_172, :need:`DEC_ADR_031_D17`,
   :need:`DEC_ADR_031_D20`): an entry's ``increment`` (``<record id>#<inc>``,
   ``INCREMENT_RE``) and each increment it names (``increments_of``, a run
   included, :need:`DEC_ADR_031_D22`), ``serving_session`` (the started entry naming a session)
   and ``carrier_problems``, the one judgement of whether an entry or an open
   backlog item carries a remainder, which ``session brief`` and the gate both
   ask.

   Since ADR-027 increment 7 (ruling 22, :need:`DEC_ADR_027_D63` to
   :need:`DEC_ADR_027_D67`, :need:`DEC_ADR_027_D70`): an entry's
   ``waits_on``; the pure judgement of what an entry waits on, ``waits`` (a
   ``Wait`` value per dependency: ``met``, ``pending`` or ``never`` and why,
   following a failed entry to its retry and a partial landing to its
   carriers) and ``waiting`` (every queued entry's unmet ones), over the
   work items' standing it is handed; ``item_standings`` (``delivered``,
   ``open``, ``closed``, from each machine's ``delivered`` role or
   ``oracle.chain.delivered_states``); ``expand_waits`` (ranges such as
   ``Q215-Q219``), the cycle check and ``waiters``; ``carried_reason`` and
   ``carriers_of``, the one form of a done entry's carriers; and the plan
   page's "Waits on" cell.

   Since ADR-027 ruling 25 (BUG_194, :need:`DEC_ADR_027_D79`,
   :need:`DEC_ADR_027_D80`) and ADR-038 ruling 14 (BUG_195,
   :need:`DEC_ADR_038_D12`): the dependency graph as values, ``Link`` (a
   wait, a carried-by link or a retry) and ``Loop`` (one cycle's links, worded
   "Q1 → Q2 carried by Q3 → Q1"), a loop holding only with two or more waits
   in it; ``loop_through``, the loop a write would close through one entry
   (replacing ``cycle``), ``loops``, every loop standing now, ``held_by``, the
   loop an entry is in or waits into, and ``drop_command``, the ``queue
   wait-on`` that drops the suggested wait; ``needs_of``, the queued entries a
   waiting entry's unmet waits need that wait on nothing, and the outside
   work it met; ``carrier_problems`` refusing a carrier that would close a
   loop.

   Since ADR-027 increment 8 (ruling 23, BUG_162, :need:`DEC_ADR_027_D77`):
   ``live_retry``, the newest queued or started retry of a failed entry's
   work minted after it, the one answer ``queue remove --retry-of`` and
   ``queue add --retry-of`` ask, beside the retry a wait follows.

   Since ADR-035 increment 2 (:need:`DEC_ADR_035_I2`): whether the queue is
   in an in-repo project's data store (``in_data_store``) and whether it is
   on this machine (``unavailable``); ``queue_path`` refuses an unavailable
   queue (``QueueUnavailable``, exit 2, naming the link command) rather than
   fall back to the repository's ``paths.queue`` (:need:`DEC_ADR_035_D12`);
   ``editing`` takes a resolver and asks it once the lock is held
   (:need:`DEC_ADR_035_D7`); ``plan_page``'s data-store case, ``plan.rst``
   beside the queue file, no docs project asked (:need:`DEC_ADR_035_D8`).

   Since ADR-038 increment 1 (:need:`DEC_ADR_038_I1`): an entry's
   ``resumes``, the session a continuation entry resumes (D5); ``triage_of``
   and ``retry_of`` are read on old entries and no longer written by the
   chain.

   Since ADR-037 increment 7 (IDEA_087, :need:`DEC_ADR_037_D23` to
   :need:`DEC_ADR_037_D26`): an entry's ``model`` (one word, refused at
   read when it is no text) and ``signed`` (``{by, request, record}``, read
   as written); ``Queue.add`` takes both; ``session_entry``, the newest
   entry that started or continued a session; ``ENTRY_COMMANDS`` and
   ``signature_problem``, why an entry's record does not hold its model at
   the launch (unread, carried by another entry, for another project,
   command, ref, brief, model, entry or session, or not verifying through
   the ``verify`` it is handed), or ``None``; the plan page's status cell
   names the model and whether it is signed.

   Since BUG_196 (:need:`DEC_ADR_038_D16`): ``Queue.requeue`` (an entry
   ``queued`` again with no session, where it stands or at a position) and
   ``Queue.after_reproduce`` (a reproduce-first verdict's edit), pure as
   ``mark`` is, which ``domains/queue`` makes under the lock and the
   hand-over's projection makes in memory.

   Since ADR-046 increment 3 (:need:`DEC_ADR_046_D2`, :need:`DEC_ADR_046_I3`): an entry's
   ``parts``, what its work changes, and ``looked``, why nobody can say it; one of the two or
   neither (``Queue.declare``). An empty list in the file reads as nothing said. What a part
   is belongs to ``core/parts``.
   ``entry_named`` (:need:`DEC_ADR_046_I7`): the entry a session's name names, by its id at the
   end or by its ref, among those in one state; ``session start``'s warning and the batch ask it.
   ``taken_up``: the started entry a session runs, by the chain's mark or, before that, by its name; asked for the open ones, also a
   queued entry a session by hand took up.
   ``joined`` (:need:`DEC_ADR_046_I8`): the entries whose work an entry's session does too, each with its reference and
   brief; ``core/joining`` writes it.

   ``unwait`` drops one wait of an entry or all; ``retry_place`` says where a
   retry goes, before the first entry that waits on the failed one;
   ``expect_unchanged`` refuses an edit asked about another state of the queue,
   by its digest (:need:`DEC_ADR_045_I7`)

   The rank (``rank_key``, ``label_key``, ``LAST``) since :need:`DEC_ADR_045_I24B`: the priority, then the tier, a bug after the
   ideas of its priority, then the number; "T2" is the tier 2 and ``critical`` the priority ``high``. ``placed`` is ``rank`` or
   ``hand``, an entry the user moved up, which nothing new is put before. ``SORTING`` is what the task that sorts a project's notes is
   called, for who adds it and who knows it on the line.

   An entry's ``effort`` (:need:`DEC_ADR_045_I18B`), one of the host's levels as text; ``signature_problem`` holds an entry to
   the effort its record names, none where it names none, and to the entries joined into it where it names those

   An entry's ``methodology``, ``words`` and ``confirmed`` (:need:`DEC_ADR_045_I26C`): its own route, whether its brief is what the user typed, and a yes typed at the
   Mac, ``{by}`` or ``{by, of}``. ``signature_problem`` holds an entry to the route its record names, none where it names none; ``route_problem`` is why a yes to a route does not hold

   The document's ``dismissed`` (:need:`DEC_ADR_045_B287`): the items whose suggestion the user dismissed; ``add`` takes an item out again.
   An entry's ``put_off``: the day a suggestion is put off until, or ``NO_DAY``. It is held to its shape at
   the read, cleared when the entry leaves ``queued``, and in the plan page's status cell. What it means on a day is ``core/suggestions``'

   **Never does:** Decide which ``ref`` may go on it or vet a ``brief``
   (``domains/queue`` does); write a clock time; decide what runs next;
   write the plan page, read the docs project's needs or a session
   (``domains/queue`` does); commit anything
