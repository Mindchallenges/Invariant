``core/commonfiles``
====================

.. comp:: ``core/commonfiles``
   :id: COMP_CORE_COMMONFILES
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_046_D3, DEC_ADR_046_I3
   :uses: COMP_CORE_PARTS, COMP_CORE_MANIFEST, COMP_CORE_RULES, COMP_CORE_NEEDS, COMP_CORE_PAGECHECK, COMP_CORE_QUEUE, COMP_CORE_SIGNINGSTORE

   **Owns:** which files of a project two tasks may both change without waiting for each other,
   in one function: ``common_files``.

   **Never does:** compare parts (``core/parts``); know where a host keeps its agents or its
   instructions: whoever builds the answer hands those in.

``common_files(manifest, instruction_files, agent_files)`` answers with a ``Common``, read from
the configuration there is:

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Common in every project
     - Read from
   * - the backlog
     - ``items.path``, ``items.closed_path``
   * - the architecture pages, the decision records
     - ``paths.docs``, the documents' source folder
   * - what invariant writes: the checklist, the rules and patterns pages with their parts, the
       instruction files
     - ``core/rules.generated_files``
   * - the plan page
     - the documents' source folder
   * - the rendered agents
     - handed in by the command line, from the host
   * - the log of signed rulings, the sweeps' records
     - beside ``guidelines.ruleset``; ``paths.sweeps``
   * - what the project adds
     - ``oracle.chain.common_files``

**Never common,** also where a common folder holds it: the configuration, the ruleset, its
baseline and the other files that say how work is judged (``Manifest.policy_files``). What a
project keeps in a store is no file of its repository and is left out.
