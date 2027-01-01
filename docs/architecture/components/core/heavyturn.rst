``core/heavyturn``
==================

.. comp:: ``core/heavyturn``
   :id: COMP_CORE_HEAVYTURN
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D18, DEC_ADR_046_I5, DEC_ADR_051_D8
   :uses: COMP_CORE_ERRORS

   **Owns:** whose turn it is for a heavy run on this machine, for all projects: the lock file
   and what is written in it, who waits and since when, how long somebody waits, that a run waits for what
   the machine lacks before it stands in the turn, the mark that
   tells a run inside a run, and the words for all of it.

   **Never does:** start, watch or end a program (``domains/heavyrun`` does); decide what is a
   heavy run (whoever takes the turn does, and ``core/heavycommands`` for one that is typed);
   know a project, a session or a host (each run brings its own words); say what the machine lacks (``core/space``
   does, and the command line hands the question in); print (what is said goes
   to a function it is handed).

   **Uses:** nothing of invariant but its error, ``TurnNotReached``. ``core/home`` says where the
   folder is, and the command line hands it in.

- **A turn is handed in** (``patterns.rst#enterprise.dependency-injection``). ``HeavyTurn`` is the
  real one. ``NoTurn`` is the *Null Object* (``patterns.rst#domain.null-object``): it never waits
  and writes nothing, and it is what a domain has that was given none, as in a project's tests.
  Both keep the protocol ``Turn``, one operation: ``taken(run)``, answering a ``Holding``. The domains
  are typed by it, and nobody asks which one it holds. It stands here, beside its *Null Object*, as
  ``RecordCommitter`` stands beside its own, since two domains take it.
- **A runner handed in beside a real turn** takes the ``Holding`` as ``held``, as ``run_command`` of
  ``domains/pipeline`` does. One that takes only a command and a folder goes with ``NoTurn``.
- **Values** (``patterns.rst#domain.value-object``): ``Run`` (what it is, of what, for which
  session and project), ``Holding`` (the mark its programs carry, and the open lock file),
  ``Standing`` (a run and since when) and ``State`` (who has the turn, who waits).
- **The folder,** ``heavy-turn/`` in invariant's own folder:

  .. list-table::
     :header-rows: 1
     :widths: 24 76

     * - File
       - What it is
     * - ``turn``
       - The lock. Whoever holds it (``flock``) has the turn. In it: which run, since when, and
         the holding's own random word, the mark.
     * - ``door``
       - A second lock, held for one look at ``turn`` or one line written to it, never longer.
         With it nobody reads the word of a holder who is already gone as that of the one who has
         just come.
     * - ``waiting/<word>``
       - One for each who waits, locked by the waiter for as long as it lives. A file nobody
         holds is nobody waiting: it is not counted, and the next reader removes it.

- **The mark** is that random word, in ``INVARIANT_HEAVY_RUN`` in the environment of what the
  holder starts. It counts only while the lock is held *and* its file has the same word. A
  program that outlived its run carries an old word, and waits like everyone else. A run inside a
  run writes nothing and takes nothing.
- **Waiting** looks twice a second. It says at once what it waits for, and again every 30
  seconds. After 9 minutes ``TurnNotReached`` ends the command (exit 75). A sweep's turn has no
  such end.
- **What the machine lacks** is a question the turn is handed (``lacking``), answered by a ``Lack``, the words for the wait and
  for its end, or by nothing. It is asked before a run stands in the turn and again once it has it; where something is lacking by then the turn is given
  back. A run inside a run is not asked. The patience is one for both waits. A turn without an end, a sweep's, waits for this nine minutes all the same. Without the question nothing is lacking.
- **A lock that cannot be made** (no home folder, a disk that is read-only, a system without the
  call) lets the run go ahead, and says so. The turn spares the machine; it protects no data, and
  a refusal would stop all work of all projects over a full disk.

How it goes, step by step: :doc:`/architecture/functions/heavy-runs`.
