A page of the library
=====================

.. func:: A page of the library
   :id: FUNC_APP_LIBRARY
   :uses: COMP_ORACLE_DOCUMENTS, COMP_DATA_DOCS_READER, COMP_CORE_NEEDVIEWS, COMP_APP_DOCUMENTS
   :decided_by: DEC_ADR_045_D9, DEC_ADR_045_D10, DEC_ADR_045_D11, DEC_ADR_045_I20, DEC_ADR_045_I21, DEC_ADR_045_I22, DEC_ADR_045_I23, DEC_ADR_050_I3

   Every registered project's documents, as they landed or as a task is changing them, are
   read, searched and compared on a phone, with no markup of theirs ever reaching the page.

.. mermaid::

   flowchart TD
       LOOK["once a minute: has the main branch moved, and something under its documents?"] --> Q["one queue, one build at a time"]
       OPEN["somebody opens a task's draft"] --> Q
       Q --> GIT["the files of that commit, out of git, or a copy of the worktree"]
       GIT --> DRV["docs_reader/driver.py, run by the project's own Python and Sphinx"]
       DRV --> MAKE["making: a tree of known kinds, blocks, parts, marks"]
       MAKE --> KEPT["kept beside the old one, then shown in its place"]
       KEPT --> IDX["its words into the index, a landed build alone"]
       KEPT --> READ["GET /documents/page: the head and one part"]
       IDX --> FIND["GET /documents/search"]
       LOOKED["when the user last looked"] --> NEW["what's new"]
       KEPT --> NEW

How a page is built
-------------------

The web agent asks each project once a minute. A build is due where the main branch is on
another commit **and** something under the documents changed; else the page that is shown is
said to be of the new commit. A draft is built when somebody opens it, and by nothing else.
Everything runs at low priority, one build at a time over all projects, thirty minutes at
most, in a folder of ours that is emptied before and after. The project is only read.

The driver builds with the project's own ``conf.py`` and environment, the way its landing
already proves. It writes each page as data; PlantUML is drawn twice, light and dark, at most
two hundred drawings a build. Then a program of invariant's own makes the result into what is
kept: an element becomes a node only where there is a word for it, what may run goes with all
it holds, and each block has a mark, a fingerprint of its words. So another project's text is
shown on the origin that can sign, and nothing of its markup is.

How it is read
--------------

A long page is kept in parts of some 64 kB. The first answer has the title, the contents and
one part, the one the address asks for; the app asks for the next as the reader nears it. A
build that lands meanwhile is noticed by its edition, and the page offers the newest. A
**structure drawing** is a view asked of the needs: what a decision changes, or what shaped a
part. Its boxes are placed by arithmetic of our own and drawn by Cytoscape.js, with the same
parts as a list under it. A Mermaid drawing runs in a frame of its own file, with no network.

How it is searched
------------------

One index holds every project's landed pages. Words apart must stand in one place, else on
one page; words in quotation marks are one phrase, and so is code, ``oracle.chain.hours`` or an
id. "Prüfung", "Pruefung" and "Prufung" find each other. What was typed as a name comes first;
then the places that fit best, a title counting more than a heading and a heading more than
the text. A book with more than three hits is one row that opens in place.

What is new, and a draft
------------------------

After a page has been in front for five seconds the app says so, and its marks are kept as the
last look, one for all of the user's devices. "What's new" compares marks and never words:
"new page", "new decision", "decision accepted", "2 points added", "changed". A **draft** is
compared with the landed page the same way: only what changed is marked, down to one point of
a long decision, and what the draft takes away stands struck through.

Why it opens at once
--------------------

What a build holds never changes, and neither does what a commit changed. So the Library asks again only for what can be another
(:need:`DEC_ADR_050_I3`):

- **Which pages are new to you.** The record of your last looks is read once for a project, and a page is compared again only where your look at it, its
  marks or how a need on it stands is another. A look noted from any device is so in the next answer, and so is a build that landed.
- **Which tasks change this page.** git is asked at each look, all tasks under way side by side. What a task saved or committed a moment ago counts.
- **Which tasks are behind it.** git is asked once about all landings it was not asked about before.
- **What a search found.** All pages with the words are counted and put in order, and only those that are shown are read for the words around.

When it goes wrong
------------------

A project says in one sentence why its documents are not there or not the newest: it has none,
the tools that build them are not set up, the build failed or took too long, or it is under
way. The last good page stays. A failure is not tried again until the files or the tools are
others. A Python whose SQLite cannot search says "Searching is not possible on this Mac.", and
``invariant doctor`` names it.

A note on a section and what becomes of it is :doc:`a-note-finds-its-way`. From a task to its design and back leads
``documents/tasks``: the pages its increment, its item or its landing names (:need:`DEC_ADR_045_I24B`).
