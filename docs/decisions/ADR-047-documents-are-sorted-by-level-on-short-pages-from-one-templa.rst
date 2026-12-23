.. _adr-047:

ADR-047 — Documents are sorted by level on short pages, from one template every project shares
==============================================================================================

.. dec:: Documents are sorted by level on short pages, from one template every project shares
   :id: DEC_ADR_047
   :status: accepted
   :amends: DEC_ADR_016_D1, DEC_ADR_016_D9, DEC_ADR_018_D2, DEC_ADR_018_D3, DEC_ADR_018_D7, DEC_ADR_018_D11, DEC_ADR_018_D12, DEC_ADR_032_D5, DEC_ADR_036_D2, DEC_ADR_045_D13
   :affects: COMP_CORE_LEVELS, COMP_CORE_PAGES, COMP_CORE_PAGECHECK, COMP_CORE_PAGEMOVES, COMP_CORE_RECORDCUT, COMP_CORE_MOVEPROOF, COMP_CORE_ITEMS, COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CORE_MACHINES, COMP_CORE_MANIFEST, COMP_CORE_NEEDS, COMP_DOMAINS_DOCS, COMP_DOMAINS_DOCPAGES, COMP_DOMAINS_DOCTHEME, COMP_DOMAINS_WORKITEM, COMP_CMD_SETUP, COMP_DATA_SCAFFOLD, COMP_DATA_AGENTS, COMP_DATA_PROFILES

   - **Status:** Accepted (2026-12-23, :ref:`ruling 10 <adr-047-ruling-10>`). Rulings
     1 to 10 are the user's. The decisions fill in what they leave open: each is a
     *design reading* the user may overrule, except where it repeats a ruling.
   - **Backlog:** :need:`IDEA_101` (high, T1).
   - **Built** in the session that writes it (:ref:`ruling 8 <adr-047-ruling-8>`), before
     the rest of :need:`DEC_ADR_046`, which writes into the pages this moves.
   - **Related:** :need:`BUG_208` (drawings that do not parse): a drawing is moved as it is.
     :need:`BUG_120` (a page listed twice): the new writers look in every list.

Context
-------

The architecture documentation invariant has projects write is one page per topic
that only grows. Measured here on 2026-12-23: six architecture pages of 34,965 lines
together, one backlog page of 19,577, and 29 of 46 decision records over 500 lines,
the longest 5,770. The six pages and the backlog grew by half in five weeks. The
section "Layers" of the overview had become a diary of 2,458 lines, each step adding a
note on what it built. A new project starts the same way, and other projects show the same.

Placing every line of the six pages gave 260 pages, none over 500 lines. On a copy the
whole move, with backlog and records, made 542 pages; their strict build took 83 seconds of
processor time where today's 73 pages take 67.

Rulings
-------

All are the user's, of 2026-12-23. 1 to 4 answered a drawing of the page tree.

.. _adr-047-ruling-1:

**Ruling 1 — eight levels.** System, subsystem, component, domain, function, interface,
hardware and deployment, each with a folder of its own. A project may rename, leave out
or add levels in its settings.

.. _adr-047-ruling-2:

**Ruling 2 — only the system level is required.** Every other level appears with its
first page. There is never an empty page.

.. _adr-047-ruling-3:

**Ruling 3 — 500 lines** is the most one page may have.

.. _adr-047-ruling-4:

**Ruling 4 — over the limit stops the landing.** Pages that are too long today may get
shorter, never longer, until they are split.

.. _adr-047-ruling-5:

**Ruling 5 — one template, everywhere.** "Make sure you are using the new redesigned
work for Oracle and documentation template that we have created recently everywhere for
every project organized by invariant. This should be the unified template." The user
confirmed the reading: the levels, the look approved for documents in the new oracle,
and Archviz for the drawings, in every registered project.

.. _adr-047-ruling-6:

**Ruling 6 — the backlog in pages of several items,** in order, a new page whenever the
limit is reached. Not chosen: a page per item, which was recommended.

.. _adr-047-ruling-7:

**Ruling 7 — decisions packed the same way.** "If the decisions are longer than the
limit, then just puts one in one file. Only one decision. But if you can fit more in one
file, then do so."

.. _adr-047-ruling-8:

**Ruling 8 — built at once.** "I want to develop everything for this idea at once and
then test everything at once. I think that's much faster than creating several sessions.
And do it right now."

.. _adr-047-ruling-9:

**Ruling 9 — the stop starts with a project's own split.** Until a project has its level
pages, its long pages are only named in its health check, so no session is stopped there.

.. _adr-047-ruling-10:

**Ruling 10 — the record is accepted,** with the design readings named to the user.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/SrMgyhXLr1hMHT5CCDk3PQ (seen before ruling 1).

Decisions
---------

.. dec:: Ruling 1: a level is a question, a folder and a kind of drawing, and the eight are data a project may replace
   :id: DEC_ADR_047_D1
   :status: accepted
   :part_of: DEC_ADR_047
   :amends: DEC_ADR_018_D2, DEC_ADR_016_D9
   :affects: COMP_CORE_LEVELS, COMP_CORE_MANIFEST, COMP_CORE_NEEDS

   .. list-table::
      :header-rows: 1
      :widths: 14 40 16 30

      * - Folder
        - The question its pages answer
        - Need type
        - Its drawing (Archviz view)
      * - ``system``
        - What is it, who uses it and what is around it?
        - ``sys``, ``SYS_``
        - context
      * - ``subsystems``
        - Which big parts is it made of, and who may call whom?
        - ``sub``, ``SUB_``
        - container
      * - ``components``
        - What does this one part own, and what does it never do?
        - ``comp``, ``COMP_``
        - component
      * - ``domains``
        - What does it keep track of, in which states, by which rules?
        - ``dom``, ``DOM_``
        - state
      * - ``functions``
        - What does it do, from start to end, across the parts?
        - ``func``, ``FUNC_``
        - flow or sequence
      * - ``interfaces``
        - Where does something outside meet it?
        - ``iface``, ``IF_``
        - interface
      * - ``hardware``
        - What does it run on, or talk to?
        - ``hw``, ``HW_``
        - hardware
      * - ``deployment``
        - Where does each part run, and how does it get there?
        - ``node``, ``NODE_``
        - deployment

   - **Where.** The folders lie under ``paths.docs``. A system has subsystems, a subsystem
     has components; the other five levels cut across them.
   - **The setting** is ``docs.levels``. Null means the eight. A list replaces them
     whole, as ``docs.needs.types`` does: each entry has an ``id`` and a ``folder``, and
     may give ``title``, ``question``, ``type``, ``drawing`` and ``required``; what it
     leaves out comes from the default level of that id. Refused at load: an id or a
     folder twice, a folder that is not one plain name, an empty list.
   - **Need types.** The seven new types all play the role ``element``, after ``comp``,
     which stays the role's first. A project that lists its own types keeps them; a
     level whose type it does not declare uses its first element type. No id changes: a
     command or a machine that is a ``comp`` today stays one on its new page.
   - **Groups.** A level's folder may hold folders (``functions/queue/``), each with an
     index of its own. How deep is the project's choice.

.. dec:: Rulings 3 and 4: a page is measured in lines, against its own length at the base
   :id: DEC_ADR_047_D2
   :status: accepted
   :part_of: DEC_ADR_047
   :affects: COMP_CORE_RULES, COMP_CORE_PAGES, COMP_CORE_PAGECHECK, COMP_CORE_MACHINES, COMP_CORE_MANIFEST, COMP_DATA_PROFILES

   - **The setting** is ``docs.pages.max_lines``, 500. Null turns the limit off.
   - **The rule** ``docs.page_size`` stands at the entry of every landing. It looks at
     each page of the docs project the change touches (the architecture pages where a
     project has no docs project) and passes a page that

     1. has at most that many lines, or
     2. is no longer than it was at the base of the change
        (:ref:`ruling 4 <adr-047-ruling-4>`), or
     3. holds one decision or one item and nothing else but its title and labels
        (:ref:`ruling 7 <adr-047-ruling-7>`), or
     4. is written by invariant itself.

     Anything else fails, naming the page, its length, the limit and the command that
     cuts it. A Markdown page is measured too and is cut by hand.
   - **No list of long pages is kept.** The base's own copy says how long a page was.
   - **The rule** ``docs.page_level`` stands beside it: a *new* architecture page lies in a
     level's folder. The index, a signpost (D6), a page invariant writes and a page that was
     there before are free.
   - **When they start** (:ref:`ruling 9 <adr-047-ruling-9>`): both, once each required level
     has a page (with none required, once any level has). Before that they stop nobody.
   - **How hard.** Both block in the standard and strict profiles and warn in loose. A
     project lowers one with a recorded ruling, as any built-in rule.
   - **Where the docs are in a store,** the change and the base are read there, as
     ``docs.updated`` reads them.

.. dec:: The assessment names every long page and every page on no level
   :id: DEC_ADR_047_D3
   :status: accepted
   :part_of: DEC_ADR_047
   :amends: DEC_ADR_016_D1, DEC_ADR_016_D9
   :affects: COMP_DOMAINS_DOCS, COMP_CMD_SETUP, COMP_CORE_PAGECHECK

   ``docs.assess.checks`` gains two checks, on by default, read-only like the others:

   - ``size``: each page of the docs project that D2 would not pass by its length or what
     it holds, the longest first.
   - ``levels``: a required level with no page, an architecture page on no level, a
     level folder with no index. A project with no level folder gets one line saying
     that the template is not in use yet.

   ``invariant docs assess`` lists them all; the health check's row names three of each
   and counts the rest. It is all a project hears before its split.

.. dec:: Ruling 5: the template is what invariant ships, and one command adds a page to it
   :id: DEC_ADR_047_D4
   :status: accepted
   :part_of: DEC_ADR_047
   :amends: DEC_ADR_018_D11
   :affects: COMP_DATA_SCAFFOLD, COMP_DOMAINS_DOCS, COMP_DOMAINS_DOCPAGES, COMP_CMD_SETUP

   - **A new project** gets ``architecture/index``, ``system/index`` and, for the source
     areas found, ``components/index`` with a page each. No ``overview`` page any more.
     The three headings the assessment asks for keep their names: "Layers" and
     "Compliance checklist" on the system page, "Component responsibilities" on the
     components' index. Its backlog is a folder from the start (D7).
   - **``invariant docs page new <level> "<title>" [--in <group>]``** writes a page from
     its level's pattern (the question, one element need, what to say, the kind of
     drawing) and lists it, creating the level's index with its first page. It refuses a
     level the project does not have and a page that is there. It is to pages what
     ``docs decision new`` is to records.
   - **A page says what is.** It describes its one subject as it stands; what was built
     when is the decision record's and git's (D10). Moved text keeps its words, and is put
     right by whoever next changes that page.

.. dec:: Ruling 5: the look comes from two token files and is written into each project as managed files
   :id: DEC_ADR_047_D5
   :status: accepted
   :part_of: DEC_ADR_047
   :amends: DEC_ADR_045_D13
   :affects: COMP_DOMAINS_DOCTHEME, COMP_DATA_SCAFFOLD, COMP_CMD_SETUP

   This is :need:`DEC_ADR_045_D13` and its increment 25, built now instead of after the
   app, so that a project is changed once.

   - **The tokens.** ``design/oracle/tokens.json`` holds the line map's colours, type and
     spacing as data, taken from the page that recorded them; the app reads the same file
     when it is built. ``design/archviz/tokens.json`` holds the drawings' roles. A test
     holds the shipped style sheet to both.
   - **The theme** ``_theme/invariant/``: one template, one style sheet, the Overpass font
     with its licence. Light and dark follow the device. At the left the chapters, which
     are the levels; in the middle the page, at most 720 pixels wide; at the right what is
     on it. On a phone they stand under one another. It loads nothing from another origin.
   - **``invariant docs theme [--check]``** writes it and names the lines ``conf.py``
     needs, which it never edits. It keeps a list of what it wrote, with digests: a file a
     project changed is not overwritten without ``--force``, and ``--check`` and the health
     check say absent, current, older or changed.
   - **Colour says the level,** as Archviz has it: the role each level's layer names, on
     need boxes, in the chapters and in Mermaid drawings, all from the style sheet, so light
     and dark both fit. Shapes and lines from the needs' own links stay the oracle's
     (:need:`DEC_ADR_045_D11`).
   - **Amended:** a project no longer takes the look only when its owner runs a command;
     every registered project gets it with the levels (D9).

.. dec:: What exists is moved by a command that proves nothing was lost
   :id: DEC_ADR_047_D6
   :status: accepted
   :part_of: DEC_ADR_047
   :affects: COMP_DOMAINS_DOCPAGES, COMP_CORE_PAGEMOVES, COMP_CORE_MOVEPROOF, COMP_CORE_PAGES, COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_CMD_SETUP

   .. mermaid::

      flowchart LR
          P["A plan: which piece goes to which page"] --> C["Cut the old pages into pieces"]
          O["The old pages"] --> C
          C --> A{"Every line placed, once?"}
          A -- "no" --> R["Nothing is written; the lines are named"]
          A -- "yes" --> B["Build the new pages in memory"]
          B --> V{"Same text, ids, labels and links?"}
          V -- "no" --> R
          V -- "yes" --> W["Write pages, indexes and signposts"]
          W --> S["The strict build has the last word"]

   - **``invariant docs move <plan.yaml> [--dry-run]``.** A plan names pieces and pages. A
     piece is a section (alone or with what is under it), a need by its id or a pattern of
     ids, or a run of paragraphs by its first words. The plan is a judgement, written for
     each project; the rest is mechanical. In a store, the session holds the docs lock.
   - **The proof.** Every line of a source page belongs to exactly one piece. The new
     pages, read back, hold the same lines in each piece, the same needs with the same
     options, the same labels. Only three things may differ, and each is checked: a
     heading's underline, a link written relative to the old folder, and the words the
     command adds. A page over the limit is refused too.
   - **Signposts.** An old page stays at its address as a short list: each of its headings,
     still an anchor, and the page its text is on now. So nothing that names an old page
     breaks: other records, code comments, the guide, bookmarks. A signpost is no part of
     the chapters and describes nothing: reading one is not reading the architecture
     (``docs.read_architecture``), changing one is not updating it (``docs.updated``). An
     old page the plan names among the new ones stays a page, and lists what left it.
   - **Rules that watch a page.** Where the project's ruleset names an old page, the plan
     says what is watched from now on, and the command adds it beside the old name. For a
     rule that applies to the old page, a plan that misses a page with text from it is
     refused. Adding is widening, which needs no ruling (:need:`DEC_ADR_032_D7`).

.. dec:: Rulings 6 and 7: items and decisions are packed in order, as many as fit, and one that is too long stands alone
   :id: DEC_ADR_047_D7
   :status: accepted
   :part_of: DEC_ADR_047
   :amends: DEC_ADR_018_D3, DEC_ADR_018_D7, DEC_ADR_036_D2
   :affects: COMP_CORE_PAGES, COMP_CORE_RECORDCUT, COMP_CORE_ITEMS, COMP_CORE_RULES, COMP_DOMAINS_WORKITEM, COMP_DOMAINS_LEFTPAGE, COMP_DOMAINS_SWEEP, COMP_DOMAINS_DOCPAGES, COMP_CMD_ITEMS

   One packing serves both, in ``core/pages``: go through the pieces in order, start a new
   page when the next one does not fit, and give a piece longer than the limit a page to
   itself. **A page is named after its first piece,** so its name never changes when more
   is added, and a reader finds BUG_108 on the page with the highest first number that is
   not above it.

   **The backlog.** ``items.path`` may name a folder: ``backlog/index`` and pages such as
   ``backlog/BUG_101``, ideas and bugs apart, each in order of number (of letters, where
   ids are words).

   - An item goes where its id belongs, a new one on the last page of its kind. An id
     before every page starts its own, so no page is ever renamed, and ``--section`` and
     ``--after`` are refused. When a change makes a page too long, the command that wrote it
     moves the last items on to a new page in the same step.
   - Sphinx makes the index's list from the folder. ``conf.py`` reads every page's fields.
   - A file works as before. ``invariant item migrate --to sphinx_needs --path <folder>``
     moves one into the other with the read-back it has today. An old page in the same docs
     project becomes a signpost, since an id may not stand twice in one build, and a rule
     that watches it gets the folder too (D6).

   **A decision record** over the limit becomes its page and a folder beside it.

   - ``invariant docs decision split <ADR-nnn>... | --all`` does it. The record's page
     keeps its address, the record's need, the list of its decisions and the table of
     increments. The decisions go to ``decisions/ADR-nnn/``, packed. What still does not
     fit follows them: the notes first, then the context and the rest, the rulings last.
     The proof is D6's.
   - A record is still one record: its number, ids and labels stay, and every check that
     reads its increments finds them where they were.
   - Two short records do not share a page. *Design reading* of ruling 7: it speaks of the
     decisions, and a record's address is its number.

.. dec:: The pages invariant writes keep to the limit by themselves
   :id: DEC_ADR_047_D8
   :status: accepted
   :part_of: DEC_ADR_047
   :amends: DEC_ADR_018_D12, DEC_ADR_032_D5
   :affects: COMP_CORE_GUIDELINES, COMP_CORE_RULES, COMP_DOMAINS_GUIDELINES

   ``guidelines render`` writes ``rules``, ``checklist`` and ``patterns``. Where one would
   pass the limit it becomes an index with a page per section in a folder of its name
   (``rules/layers``), every page managed and checked as the one page was; a page whose
   section is gone goes too. A section still too long is packed like a record's decisions.
   A pattern's anchor stays its id, and the index links to each. The plan page stays one
   page: it is a list that changes with every queue edit.

.. dec:: Every registered project takes the template in its own line
   :id: DEC_ADR_047_D9
   :status: accepted
   :part_of: DEC_ADR_047
   :affects: COMP_DOMAINS_DOCS, COMP_CMD_SETUP

   After this lands, each other registered project gets one entry on its own queue, so
   they run beside each other and beside this project's work. A session there writes the
   plan for its own pages, runs ``docs move``, ``docs decision split``, ``item migrate``
   and ``docs theme``, adds the types, the backlog's folder and the theme to its
   ``conf.py``, and lands on its own strict build. Its ids, types and words stay its own.
   What it finds is filed there.

.. dec:: The agents are told where a thing goes
   :id: DEC_ADR_047_D10
   :status: accepted
   :part_of: DEC_ADR_047
   :affects: COMP_DATA_AGENTS

   - ``feature-architect`` reads the index and the pages of the levels it touches, not
     everything, and writes on the page of the level: a new part gets a component page, a
     new behaviour a function page, a new command an interface page, through
     ``docs page new``. It cuts a page before it passes the limit.
   - It writes a page as the thing is, never as a diary (D4).
   - ``guideline-judge`` and ``compliance-reviewer`` look for text on the wrong level and
     name it. The curator and the reproducer name the pages, not "the overview".

.. dec:: Where it lives: small modules inside, two use cases, thin commands
   :id: DEC_ADR_047_D11
   :status: accepted
   :part_of: DEC_ADR_047
   :affects: COMP_CORE_LEVELS, COMP_CORE_PAGES, COMP_CORE_PAGECHECK, COMP_CORE_PAGEMOVES, COMP_CORE_RECORDCUT, COMP_CORE_MOVEPROOF, COMP_DOMAINS_DOCPAGES, COMP_DOMAINS_DOCTHEME, COMP_CMD_SETUP, COMP_CORE_ITEMS

   .. mermaid::

      flowchart TD
          CMD["cli/commands/docs: page new, move, decision split, theme"] --> DP["domains/docpages"]
          CMD --> DT["domains/doctheme"]
          DOCS["domains/docs: assess, starter"] --> LV["core/levels"]
          DOCS --> PG["core/pages: length, sections, packing, signposts"]
          DP --> LV
          DP --> PG
          DP --> RC["core/recordcut: the plan of a long record"] --> PM
          DP --> PF["core/moveproof: nothing was lost"] --> PM
          DP --> PM["core/pagemoves: the plan, the pieces, the new pages"] --> PG
          DP --> DOCS
          DOCS --> PC["core/pagecheck: which pages the limit and the levels look at"]
          RU --> PC
          DP --> PC
          DP --> GL["core/guidelines: widen what a rule watches"] --> PG
          IT["core/items: a folder of pages"] --> PG
          LP["domains/leftpage: the page the items left"] --> GL
          RU["core/rules: page_size, page_level"] --> LV
          RU --> PG
          MF["core/manifest: docs.levels, docs.pages"] -. "checks at load" .-> LV
          DOCS --> DT --> SC["data/scaffold/sphinx"]

   - **Layers.** The ``core`` modules are Entities, ``domains/docpages`` and
     ``domains/doctheme`` Use Cases. The commands live in the docs plug-in's own home
     (:need:`DEC_ADR_033`), and the composition root hands them what they run.
   - **One job each:** what a level is, how a page is read, how text is moved, how a record
     is cut, and the proof, which sees none of what the move worked out.
   - **Patterns.** A level, a piece and a plan are each a ``domain.value-object``. The folder
     of item pages is a ``gof.composite`` behind the ``Backend`` protocol that is there.
     Each command is handed what it runs, the theme's as the port ``Theme``: ``enterprise.dependency-injection``.

This project's own pages
------------------------

.. list-table::
   :header-rows: 1
   :widths: 22 78

   * - Page
     - Goes to
   * - ``overview``
     - system (what it is, layers, flows, what is kept where), subsystems (the one drawing
       cut into one per subsystem, with the notes on each), components (a page each)
   * - ``state_model``
     - domains (session, pipeline, work item, queue, memory, stats, sweep, steps), system,
       functions
   * - ``manifest``
     - interfaces (the settings file, adapters, item stores), functions (privacy, stores)
   * - ``cli``
     - interfaces (a page per command or group, the hooks)
   * - ``oracle``
     - functions (the queue, windows, conversations, signing), components, deployment
       (what runs on the Mac, the page's address and certificate, paired phones)
   * - ``oracle-panel``
     - interfaces (the page's screens, look and words; the new app's), functions

invariant has no page on hardware, so that level is left out.

Increments
----------

By :ref:`ruling 8 <adr-047-ruling-8>` these are parts of one session's work.

.. list-table::
   :header-rows: 1
   :widths: 6 40 54

   * - Inc
     - What
     - Accepted when
   * - 1
     - Levels, limit, assessment (D1 to D3). **Built.**
     - each way past the limit and each way to fail it, in the repository and in a store;
       nobody is stopped before the split; a bad setting is refused by name
   * - 2
     - Template, look, agents (D4, D5, D10). **Built.**
     - a new project builds strictly with levels and theme, light and dark, no other origin;
       ``docs page new`` for each level; a changed theme file is not overwritten
   * - 3
     - Move, signposts, records (D6, D7). **Built.**
     - a line, need or label left out, doubled or changed is refused and nothing is written;
       old links and anchors still resolve in a strict build
   * - 4
     - The backlog in pages (D7). **Built.**
     - every item reads back the same; filing and growing never leave a page too long; two
       items on two pages change two files
   * - 5
     - Generated pages (D8). **Built.**
     - a page per section, each hand edit caught; a small project keeps one page
   * - 6
     - This project's pages, backlog and records. **Built.**
     - no page over the limit but single decisions; the same needs before and after; the
       strict build green

Consequences
------------

- A reader starts at the index and is three steps from any part.
- Two tasks meet less often in one page (:need:`DEC_ADR_046`).
- The strict build takes about a quarter longer.
- **Limit.** Many pages still read like notes until somebody changes them (D4), and whether
  one says what its level asks is a judgement, not a check.
- **Limit.** A drawing's library is loaded as ``conf.py`` says, by default from the network.

Alternatives rejected
---------------------

- **A folder per subsystem.** A function that crosses subsystems would have no home.
- **Splitting by size alone,** page 1, page 2, is just as hard to read.
- **Removing the old pages.** Hundreds of places name them.
- **A list of long pages** in the repository. The base branch already knows (D2).
- **Rewriting while moving.** Nobody could show that nothing was lost.
