The library: ``oracle/documents``
=================================

Every registered project's documents, read as data (:need:`DEC_ADR_045_D9`,
:need:`DEC_ADR_045_D10`, :need:`DEC_ADR_045_I20` to :need:`DEC_ADR_045_I23`): the engine's half
of the plug-in ``oracle-documents``. How a page gets from a commit to a phone is
:doc:`/architecture/functions/oracle-app/a-page-of-the-library`. The user's notes on a page and the
tasks behind it are parts of it too, on :doc:`a page of their own <notes>`.

.. comp:: ``oracle/documents``
   :id: COMP_ORACLE_DOCUMENTS
   :part_of: SUB_ORACLE
   :uses: COMP_DATA_DOCS_READER, COMP_DOMAINS_DOCS, COMP_CORE_NEEDVIEWS

   **Owns:** the family below. It imports ``core`` and ``domains/docs``, and of the oracle what
   every feature has: its contract, its routes and slots, the machine as ``oracle/reads`` says it, the oracle's
   own folder (``oracle/home``), how a failure is written down (``oracle/exchange``), and
   ``oracle/talk`` with ``oracle/talkreads`` for a note to an agent. It is told everything else: the projects, the tasks under
   way, how a program is run.

   **Never does:** build in the project's own folder; pass markup on.

.. comp:: ``documents/feature``
   :id: COMP_ORACLE_DOCUMENTS_FEATURE
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_ROUTES, COMP_ORACLE_DOCUMENTS_BUILDS, COMP_ORACLE_DOCUMENTS_RUNNING, COMP_ORACLE_DOCUMENTS_INDEX, COMP_ORACLE_DOCUMENTS_NOTEBOOK, COMP_ORACLE_DOCUMENTS_NOTES

   **Owns:** the plug-in's entry in the engine: the names the command line puts the Library
   together with, and no other module of the family is imported from outside it
   (:need:`DEC_ADR_045_I4B`).

   **Never does:** anything of its own.

Made from a build
-----------------

.. comp:: ``documents/sources``
   :id: COMP_ORACLE_DOCUMENTS_SOURCES
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_DOMAINS_DOCS, COMP_CORE_GIT, COMP_CORE_MANIFEST, COMP_CORE_NEEDS

   **Owns:** where a project's documents are, asked of the manifest and ``domains/docs``, and
   a copy of them to build from: the files of the main branch's commit out of git
   (``git archive``), those of a task's draft out of its worktree. It says whether anything
   under the documents differs between two commits, and what each of several tasks has changed: their
   worktrees are asked side by side, at each look, so what was saved a moment ago is in it
   (:need:`DEC_ADR_050_I3`).

   **Never does:** write in the project.

.. comp:: ``documents/running``
   :id: COMP_ORACLE_DOCUMENTS_RUNNING
   :part_of: COMP_ORACLE_DOCUMENTS

   **Owns:** ``Programs``, the port a build's programs run through (an Adapter's,
   ``patterns.rst#gof.adapter``), and ``LowPriority``, which
   the CLI fills it with: each program heads a group of its own at low priority, and the
   whole group is ended past its time or when the agent stops.

   **Never does:** end a group whose head it has already waited for.

.. comp:: ``documents/builds``
   :id: COMP_ORACLE_DOCUMENTS_BUILDS
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_SOURCES, COMP_ORACLE_DOCUMENTS_RUNNING, COMP_ORACLE_DOCUMENTS_KEPT, COMP_ORACLE_DOCUMENTS_INDEX, COMP_ORACLE_DOCUMENTS_LOOKED, COMP_DATA_DOCS_READER

   **Owns:** one queue of builds over all projects, worked through one at a time by a thread
   of the web agent. Once a minute it asks each project whether its main branch moved and
   something under its documents changed; a draft is built when somebody opens it. The steps
   of a build are three programs inside one limit of 30 minutes, then the page is shown, and
   then its words are indexed. A failure is not tried again for the same files.

   **Never does:** delete anything for a list of projects that is empty or cannot be read.

.. comp:: ``documents/making``
   :id: COMP_ORACLE_DOCUMENTS_MAKING
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_TREE, COMP_ORACLE_DOCUMENTS_ADDRESSES, COMP_ORACLE_DOCUMENTS_NEEDS, COMP_ORACLE_DOCUMENTS_PAGES

   **Owns:** what the driver wrote made into what is kept, as a program of its own, so that
   markup made to be slow runs inside the build's limit and never in the web agent.

   **Never does:** believe that a build is whole: a folder without its last file is none.

What is kept
------------

.. comp:: ``documents/tree``
   :id: COMP_ORACLE_DOCUMENTS_TREE
   :part_of: COMP_ORACLE_DOCUMENTS

   **Owns:** a page's HTML as a tree of known kinds: ``KINDS`` are all there are and ``HAS``
   all a kind may have. An element that may run, load or take input goes with all it holds
   and is counted; one nobody knows keeps its text. Nesting is bounded, so no page can break
   it. A Composite (``patterns.rst#gof.composite``) made by a Builder
   (``patterns.rst#gof.builder``). ``Links``, what an address leads to, names no pattern: it
   is the one question the tree asks of the whole build, and ``PageLinks`` answers it.

   **Never does:** pass on a handler, a style, a class or a script.

.. comp:: ``documents/addresses``
   :id: COMP_ORACLE_DOCUMENTS_ADDRESSES
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_TREE

   **Owns:** where a link leads (a page, a need, outside, nowhere) and which picture an
   address means, looked up among what the build holds. A picture is one only by its first
   bytes, is named by their fingerprint and kept once.

   **Never does:** follow an address; take one that is not ``https``, ``http`` or ``mailto``.

.. comp:: ``documents/needs``
   :id: COMP_ORACLE_DOCUMENTS_NEEDS
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_CORE_NEEDS

   **Owns:** what is kept of ``needs.json``, still in its own shape so that ``core/needs``
   reads it, and what a page says of a need above its text (``NeedHead``).

   **Never does:** know a type by name.

.. comp:: ``documents/pages``
   :id: COMP_ORACLE_DOCUMENTS_PAGES
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_TREE, COMP_ORACLE_DOCUMENTS_NEEDS

   **Owns:** a page as blocks in reading order, in parts of some 64 kB, so that a page of
   megabytes opens with its first part. A block's mark is a fingerprint of its words and the
   kinds in it; the marks go inward into needs, lists and their points.

   **Never does:** count a moved picture or address as a change of words.

.. comp:: ``documents/kept``
   :id: COMP_ORACLE_DOCUMENTS_KEPT
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_PAGES, COMP_ORACLE_DOCUMENTS_NEEDS, COMP_ORACLE_HOME, COMP_CORE_STORE

   **Owns:** ``Shelf``, the kept builds of one project, a Repository
   (``patterns.rst#enterprise.repository``): one ``Edition`` landed and the drafts in use, each
   a folder that is whole or not there, and ``state.json``, what is shown and what failed
   last. Whoever reads while a build lands reads the old one or the new one. A page's number in it is
   looked up in the build's table of contents, once for however many pages are asked for together.

   **Never does:** let anybody else know where an edition lies.

Looked for, compared, answered
------------------------------

.. comp:: ``documents/index``, ``search`` and ``words``
   :id: COMP_ORACLE_DOCUMENTS_INDEX
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_KEPT, COMP_ORACLE_DOCUMENTS_PAGES, COMP_ORACLE_DOCUMENTS_TREE, COMP_ORACLE_HOME

   **Owns:** the words of every project's landed documents in one SQLite file, filled by a
   program of its own after a build (``index``); what a typed query means, the order of what
   is found and the words shown around it (``search``), which are read for the rows an answer shows and
   no others, since a common word stands on hundreds of pages; and what a word is to both, "ü", "ue"
   and "u" alike (``words``). A query is made of our own words around letters and digits, so
   nothing typed reaches SQLite as its language.

   **Never does:** search a draft; raise for a file that cannot be read: it is made again.

.. comp:: ``documents/compare`` and ``looked``
   :id: COMP_ORACLE_DOCUMENTS_LOOKED
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_PAGES, COMP_ORACLE_DOCUMENTS_KEPT, COMP_ORACLE_HOME

   **Owns:** what changed between two builds of a page, from their marks alone
   (``compare``), what is left without a pair matched by the sketch of its words that a
   mark keeps; and when the user last looked at a page and what is new since (``looked``),
   one record a user in ``<oracle home>/web/looked/``. A project met for the first time is
   noted as seen, so nothing old is called new. ``Looked`` is one for each project for as long as the
   page is served. It reads the record once a look, and compares a page again only where the look at it, the text of its marks or
   how a need on it stands is another than when it was compared last (:need:`DEC_ADR_050_I3`).

   **Never does:** read a page's words to compare them; keep an answer by its age.

.. comp:: ``documents/routes``, ``reading``, ``said`` and ``why``
   :id: COMP_ORACLE_DOCUMENTS_ROUTES
   :part_of: COMP_ORACLE_DOCUMENTS
   :uses: COMP_ORACLE_DOCUMENTS_BUILDS, COMP_ORACLE_DOCUMENTS_KEPT, COMP_ORACLE_DOCUMENTS_INDEX, COMP_ORACLE_DOCUMENTS_LOOKED, COMP_CORE_NEEDVIEWS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS, COMP_ORACLE_READS, COMP_ORACLE_DOCUMENTS_NOTES, COMP_ORACLE_DOCUMENTS_NOTEBOOK, COMP_ORACLE_DOCUMENTS_TASKS, COMP_ORACLE_TALK, COMP_CORE_GIT

   **Owns:** eight routes under ``/documents``, and the feature's one group with those of the notes
   and of the tasks in it, with ``Together``, several backgrounds begun and ended as one, a Composite
   (``patterns.rst#gof.composite``): the builds and the notebook have a thread each. ``Library``, a Facade
   (``patterns.rst#gof.facade``), answers from what is kept and asks for a build of the draft
   somebody opens; ``Reading`` turns an edition into the contract's values
   (``patterns.rst#gof.adapter``); ``said`` and ``why`` hold its sentences; how a
   note stands, what becomes of one and how a task stands are said in the tables of ``notes`` and ``tasks``. What is new in a project is kept
   until its last looks or its build are others, and which tasks change a page is asked at each look. What is not ready
   says why, and what there is, is shown.

   **Never does:** make a path of anything asked for; keep the reader from an older page
   because the newest failed.
