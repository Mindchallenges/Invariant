The build, lint and removal gates
=================================

**Built (ADR-033 increment 4;** :need:`DEC_ADR_033_I4`\ **).** A plug-in is
proven removable by runs of the project's own removal test, recorded like any
other run, so the gate reads evidence and runs nothing:

- **Per change.** ``plugins.removal_proven`` rides the landing entry in
  ``GUIDELINES_GATES``, beside ``guidelines.blocking_verdicts``, and is N/A
  where the ruleset has no plugins map naming a plug-in or the block is
  paused. It asks ``core/guidelines.removal_owed`` which runs the change owes
  (the touched plug-ins and their transitive dependants, through
  ``requires`` and ``extends`` (:need:`DEC_ADR_033_D28`), ``absent`` and
  ``locked``, and ``resolved`` for each of them another plug-in requires,
  unless it is essential; ``empty`` for touched host code, SDK surface or composition
  root; each edited build profile, mode ``profile``) and answers each from
  the latest run of its filled selector over the final tree
  (``core/findings.fitness_answer``): a red one or none fails, naming the
  ``invariant pipeline test --selector`` line that records it. A run no
  selector fills is not owed; ``plugins.<id>.removal-test`` holds that
  finding. It blocks in ``standard`` and ``strict`` and warns in ``loose``.
- **Daily.** ``invariant sweep run`` runs the whole matrix the map names and
  records it in the sweep record's ``removal`` (Domain: sweep, below). No
  change owes the matrix.

.. mermaid::

   graph LR
       CH["the changed set"] --> OWED["core/guidelines.removal_owed"]
       MAP["the plugins map"] --> OWED
       BASE["the base's build profiles"] --> OWED
       OWED --> RUNS["owed runs: absent, locked, resolved, empty, profile"]
       RUNS --> FA["core/findings.fitness_answer over test_runs"]
       FA --> V{"each run"}
       V -- "passed over the final tree" --> OK["clean"]
       V -- "red, or none recorded" --> FAIL["fail: invariant pipeline test --selector <filled>"]

**Built (:need:`ADR-041 <DEC_ADR_041>` D1, increment 1;**
:need:`DEC_ADR_041_I1`\ **).** A change in a lane that lands code owes a
build of each ecosystem whose ``commands.build`` the project's configuration
sets (manifest.rst, "The build gate"). The gate reads evidence and runs
nothing:

- **The record.** ``invariant pipeline build`` (``PipelineDomain.run_builds``)
  runs each armed build through the run-and-read seam (``run_command``, a
  fresh result bundle as ``{result_bundle}``, ``methodology.gates.
  build_timeout`` as its timeout) and appends one entry per ecosystem to
  ``evidence["build_runs"]``, in its own save under the record's lock as each
  run ends. ``core/builds.build_record`` writes the shape and
  ``core/builds.build_answer`` reads it, so the writer and the reader share it:

  .. code:: json

     {
       "ecosystem": "python",
       "command": "uv build",
       "passed": false,
       "exit_code": null,
       "timed_out": true,
       "hazards": [],
       "note": "stopped after 600 s, past methodology.gates.build_timeout",
       "tree": {"root": "...", "commit": "...", "before": "...",
                "commit_after": "...", "after": "..."}
     }

  ``passed`` is the exit status, 0, within the bound. ``tree`` is the tree
  signed before and after the run (ADR-026 D1's shape, as on ``test_runs``).
  ``hazards`` are the adapter's output hazards the run's output matched,
  then the hazards its reading of the resolved command found
  (``Adapter.command_reading``, ADR-041 D6, :need:`DEC_ADR_041_I6`), whose
  notes join ``note``. A ``test_runs`` entry and the ``coverage_run`` take the
  same reading of their command into their ``hazards`` and ``note``, so a
  command hazard fails ``test.all_pass`` as an output hazard does.
  ``exit_code`` is null for a run stopped at the bound or one that could not
  be started, whose reason is the note. A red run's note is the last line it
  printed. The key is additive under the round-trip contract: a record older
  than it has none, and none is migrated.
- **The gate, entering the landing.** ``build.passes`` is injected into the
  landing state's entry of every lane that lands code
  (``core/machines.lands_code``: the landing carries ``test.all_pass`` and
  the lane has a work state, one with none of the ``design``, ``review``,
  ``landing`` and ``abandon`` roles), so ``tdd``, ``bugfix``, ``chore`` and
  ``spec-first`` carry it and ``docs``, ``docs-project`` and ``none`` do
  not. No machine file names it. It is N/A, saying why, when no build is
  armed, and when every touched file lies outside the project's code (the
  paths the manifest's record keys hold, and the docs project). An
  unestablished changed set fails, as for ``docs.updated``. Otherwise each
  armed ecosystem is answered from its latest build over the tree in hand:
  passed with no hazard is clean; red, timed out or carrying a hazard fails;
  none, or one only before the last edit, fails as missing with the fix
  ``invariant pipeline build``. It blocks in ``standard`` and ``strict`` and
  warns in ``loose``. It is not schedulable yet (ADR-041 increment 3).

.. mermaid::

   graph LR
       CMD["invariant pipeline build"] --> ARM["core/builds.arming: commands.build set at user, store or repo level"]
       ARM -- "nothing armed" --> NONE["runs nothing, says why"]
       ARM --> RUN["run_command per armed ecosystem, timeout build_timeout"]
       RUN --> REC["evidence.build_runs: ecosystem, command, passed, exit_code, timed_out, hazards, note, tree"]
       LAND["landing entry of a lane that lands code"] --> GATE["build.passes"]
       GATE --> A{"armed?"}
       A -- "no" --> NA1["N/A, naming why"]
       A -- "yes" --> CODE{"a touched file is code?"}
       CODE -- "no" --> NA2["N/A: docs, records, stores only"]
       CODE -- "yes" --> ANS["core/builds.build_answer per ecosystem over the tree in hand"]
       REC --> ANS
       ANS -- "passed, no hazard" --> OK["clean"]
       ANS -- "red, timed out, hazard" --> RED["fail"]
       ANS -- "none over this tree" --> MISS["fail: invariant pipeline build"]

**Built (:need:`ADR-041 <DEC_ADR_041>` D5, increment 2;**
:need:`DEC_ADR_041_I2`\ **).** A change in a lane that lands code owes a lint
run of each ecosystem whose ``commands.lint`` the project's configuration sets
(manifest.rst, "The lint gate"). The gate reads evidence and runs nothing:

- **The record.** ``invariant pipeline lint`` (``PipelineDomain.run_lints``)
  runs each armed lint through the run-and-read seam (``run_command``, a fresh
  result bundle as ``{result_bundle}``, no timeout), asks the ecosystem's
  adapter for the findings it printed (``lint_findings``) and appends one
  entry per ecosystem to ``evidence["lint_runs"]``, in its own save under the
  record's lock (``_record_lint_run``) as each run ends.
  ``core/lints.lint_record`` writes the shape and ``core/lints.lint_answer``
  reads it:

  .. code:: json

     {
       "ecosystem": "python",
       "command": "uv run ruff check .",
       "exit_code": 1,
       "findings": [{"path": "src/app.py", "line": 3, "code": "F401",
                     "message": "`os` imported but unused"}],
       "tree": {"root": "...", "commit": "...", "before": "...",
                "commit_after": "...", "after": "..."},
       "note": "Found 1 error.",
       "hazards": []
     }

  ``findings`` is null where they could not be read: an adapter with no
  reader, output its reader cannot account for, or an empty list from a run
  that exited non-zero or could not start. ``exit_code`` is null for a run
  that could not be started, whose reason is the note; a run that exited
  non-zero notes its last line. ``tree`` is the tree signed before and after
  the run, as on ``build_runs``. The key is additive under the round-trip
  contract. ``hazards`` (:need:`DEC_ADR_041_I6`) holds the hazards the
  adapter's reading of the resolved command found, whose notes join
  ``note``; a lint's output is not read for hazards. It is additive too: a
  record older than it reads as none.
- **The gate, entering the landing.** ``lint.clean`` is injected beside
  ``build.passes`` (``core/machines.LINT_GATES``, the lanes
  ``lands_code`` names), and takes its N/A by the same code: nothing armed,
  a change touching nothing, or only paths outside the code. Each armed
  ecosystem is answered from its latest lint run over the tree in hand. With
  findings read, each finding whose path is a file the change touches fails,
  named by path, line and code, and the rest are reported in the verdict's
  detail. With findings null, exit 0 is clean and anything else fails. A run
  carrying a hazard fails, as a build does. None,
  or one only before the last edit, fails as missing with the fix
  ``invariant pipeline lint``. It blocks in ``standard`` and ``strict`` and
  warns in ``loose``.

.. mermaid::

   graph LR
       CMD["invariant pipeline lint"] --> ARM["core/builds.arming: commands.lint set at user, store or repo level"]
       ARM -- "nothing armed" --> NONE["runs nothing, says why"]
       ARM --> RUN["run_command per armed ecosystem"]
       RUN --> READ["adapter.lint_findings: path, line, code, message; or None"]
       READ --> REC["evidence.lint_runs: ecosystem, command, exit_code, findings, tree, note, hazards"]
       LAND["landing entry of a lane that lands code"] --> GATE["lint.clean"]
       GATE --> A{"armed, and a touched file is code?"}
       A -- "no" --> NA["N/A, naming why"]
       A -- "yes" --> ANS["core/lints.lint_answer per ecosystem over the tree in hand"]
       REC --> ANS
       ANS -- "findings read, none in a touched file" --> OK["clean, the rest reported"]
       ANS -- "a finding in a touched file" --> RED["fail: path, line, code"]
       ANS -- "a hazard on its command" --> RED
       ANS -- "findings null" --> EXIT{"exit 0?"}
       EXIT -- "yes" --> OK
       EXIT -- "no" --> RED2["fail: the exit status"]
       ANS -- "none over this tree" --> MISS["fail: invariant pipeline lint"]
