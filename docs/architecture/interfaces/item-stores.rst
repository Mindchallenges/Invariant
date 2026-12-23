Where work items are stored
===========================

The item model is fixed; storage is pluggable, so a project keeps whatever
format it already uses.

+------------------+------------------+-----------------+----------------+
| Backend          | Stores as        | Body written in | Notes          |
+==================+==================+=================+================+
| ``markdown``     | One file per     | Markdown        | Default;       |
|                  | item,            |                 | git-native, no |
|                  | frontmatter      |                 | tooling        |
|                  | fields           |                 |                |
+------------------+------------------+-----------------+----------------+
| ``sphinx_needs`` | Directives in a  | rST             | For projects   |
|                  | reStructuredText |                 | already        |
|                  | file             |                 | rendering a    |
|                  |                  |                 | needs graph    |
+------------------+------------------+-----------------+----------------+
| ``json``         | One JSON         | Markdown        | For machine    |
|                  | document         |                 | consumption    |
+------------------+------------------+-----------------+----------------+
| ``none``         | Nothing          | —               | Work-item      |
|                  |                  |                 | domain         |
|                  |                  |                 | disabled       |
+------------------+------------------+-----------------+----------------+

The body format is the backend's own (``body_format``, ADR-018 ruling 20).
``item migrate`` compares the two: the same format moves a body as written,
Markdown to rST converts it through the docs environment's pandoc, and rST
to Markdown is refused for any item carrying a body (cli.md, "Work items").

A backend implements read, write, list, transition-persist, ``add`` (a new item,
with an optional placement it honours or refuses), ``taken_ids`` (every id it
has spent, closed store included) and ``field_refusal`` (why it cannot hold a
field name, if it cannot; ``item set`` asks before it writes,
:need:`DEC_ADR_023_D1`). ``markdown`` and ``json`` hold any plain name;
``sphinx_needs`` refuses the options the need directive itself owns (``tags``,
``links``, ``hide``, ``delete`` and the rest the docs project's ``conf.py`` never
declares as fields), because written there they would act on the need. The lifecycle FSM, and the rules for what
``item new`` may set, live above it in ``domains/workitem``, so switching backends
does not change item semantics. The id scheme (``items.id_strategy``) is shared
by every backend in ``core/items``, and reads ``taken_ids``.

**A transition never drops or rewrites body text**, on any backend: it writes
the status and the history rows and nothing else the item holds. Each backend
carries a round-trip test on the ruled closure path that proves it — the
markdown body byte for byte, the JSON ``body`` value, and on ``sphinx_needs`` a
diff in which the status line is the only line that changes and the only
lines added are the transition's history rows (IDEA_019, BUG_073). A ruling's
``ruling`` and ``evidence`` keys travel in the history rows, so they are kept
wherever history is: in the markdown frontmatter, the JSON document, and the
``sphinx_needs`` entry's history block (below).

**A field change is a row of its own kind** (IDEA_051,
:need:`DEC_ADR_023_D2`). ``item set`` writes the changed fields and one row
per field — ``field``, ``was``, ``now``, ``reason``, ``date`` and, when given,
``evidence`` — and, like a transition, nothing else the item holds: not the
status, the residue, the title or the body. The row has no ``from`` and
``to``, and every backend stores it as it stores any row. On ``sphinx_needs``
the save is the same patch: the changed option's lines, a removed option's
lines or one inserted option line, plus the history block, and every other
byte of the file is unchanged.

The ids a store has spent, and the closed store
-----------------------------------------------

``items.closed_path`` declares a **closed store**: where a project keeps the
entries it has retired out of the open backlog, in the backend's own format —
a reStructuredText file for ``sphinx_needs``, a JSON document for ``json``, a
directory of item files for ``markdown`` — read by the same backend class. It is
unset by default, so a project that keeps one store grows no archive. Agreed
once for both of its readers, BUG_074 (c) and IDEA_019's retirement.

Set, the backend's ``taken_ids()`` is the union of the ids in both stores, and
both questions that need "has this id been spent" ask it: numeric and slug
minting (``next_id``; a number is then taken past the other worktrees' too, below), and the uniqueness check on an explicit id given to ``item new`` (below). A retired id is therefore never minted again and never accepted
again. A declared closed store that does not exist is an **error**, not an
empty store: read as empty, a mistyped path would let minting hand out a retired
id with nothing to say the scan saw nothing.

**A number is given once, whichever worktree asks** (:need:`DEC_ADR_046_D11`). Where ids are
numbers, ``item new`` takes the number from a counter all worktrees of the repository share
(:doc:`/architecture/components/core/numbers`): one past the highest of the counter, this
checkout's two stores and the main checkout's. A filing that fails after that leaves a gap in
the numbers. An id made from a title (``items.id_strategy: slug``) and one given by hand take
none.

No transition writes the closed store. The one writer is ``item migrate --closed-path`` (ADR-018 D14, increment 6), which fills a new closed store,
in any backend, with the items in a terminal state, and reads the source's
closed store as well as its open one. Their bodies are converted as the
open store's are (ruling 20). Otherwise reading it is the whole of
what the key does; ``item list``, ``show`` and ``transition`` still read the open
store alone, and the store is not one of the declared writable stores above.
Retiring an entry into it on a closing transition is still deferred — see the
state model, "Retirement is deferred" — and when it lands the key joins
``items.path`` as a declared store.

What ``item new`` writes
------------------------

``item new`` files an item in its machine's initial state, and every ``--field``
it is given is either honoured or refused — never dropped, never written twice
(BUG_074 (a)):

.. mermaid::

   graph TD
       F["item new --field k=v ..."] --> P{"each pair key=value,<br/>no key given twice?"}
       P -- no --> R1["refused, nothing filed"]
       P -- yes --> K{"key is status / type /<br/>title / residue / history?"}
       K -- yes --> R2["refused, naming the surface that sets it<br/>(status: item transition)"]
       K -- no --> I{"key is id?"}
       I -- no --> M["minted id: a number no worktree has been given,<br/>or the title's words, unspent in taken_ids()"]
       I -- yes --> U{"well-formed, and unspent in<br/>taken_ids(), case-insensitively?"}
       U -- no --> R3["refused, naming the clash<br/>and the store holding it"]
       U -- yes --> X["explicit id replaces the minted one"]
       M --> A["backend.add(item, section, after)"]
       X --> A
       A --> S{"placement named?"}
       S -- "no" --> D["sphinx_needs: after the last entry of its type (BUG_006);<br/>markdown, json: saved as before"]
       S -- "yes, sphinx_needs" --> N{"names exactly one<br/>section / entry?"}
       N -- yes --> W["written at the end of that section's own content,<br/>or directly after that entry"]
       N -- no --> R4["refused, nothing filed"]
       S -- "yes, markdown / json" --> R5["refused: no sections to place in"]

``status`` is refused rather than honoured because a status is reached through a
transition and its gates — ``filed → reproduced`` needs evidence a new item does
not carry — and ``item new`` choosing one would be a route around them. The
others name keys the item model already has its own surface for. The explicit
id's case-insensitive comparison is for the markdown backend, which names a
file after the id: on a case-insensitive filesystem ``bug_001`` and ``BUG_001`` are
one file, and the second save would overwrite the first.

The ``sphinx_needs`` round trip
-------------------------------

A reStructuredText backlog is usually written by hand, so the backend's
guarantee is about bytes, not just fields: **a save rewrites only the lines
holding a value that changed.** A transition replaces the ``:status:`` line (or
inserts one after ``:id:`` if there was none), adds its rows to the entry's
history block (below), and does nothing else — a wrapped
option, its continuation indentation, inline roles, trailing whitespace, the
blank lines around the entry, neighbouring entries and the file's line endings
survive byte for byte. A changed field rewrites that option's lines, a removed
one deletes them, a new one is inserted after the last option; a changed body
replaces the body and keeps the separation from whatever follows. Re-rendering
an entry from its parsed fields is what reflowed wrapped values and dropped the
blank line before the next heading (BUG_065).

**A save never removes or rewrites a line outside the spans it means to
change.** The lines an edit replaces are exactly the lines the read assigned
to that option, the title or the body; a line the read cannot classify belongs
to none of them and is never touched. Before writing, the backend re-reads its
own result: if the entry is not found again, the entry count moved, or the
title, status or a field would read back differently from the item being
saved, or a field the item no longer holds would still read back (an
``item set --unset``, :need:`DEC_ADR_023_D2`), it refuses with an error and
the file is unchanged — a stray line is worse than no write. An item without an id is refused outright. A value or
title holding a line break is written on one line, joined the way a re-read
joins a wrapped value.

Reading follows indentation rather than leading characters. The option block
ends at the first blank line (BUG_007). Inside it, each line is one of three
things:

- **An option** — ``:name:`` at the option column, followed by the value. The
  space after the marker is optional (``:area:value`` reads as ``area`` =
  ``value``, as this backend always has), with one exception: a backtick right
  after the closing colon makes the line an inline role (:literal:`:doc:\`x\``,
  :literal:`:ref:\`y\``, :literal:`:py:func:\`z\``), never an option.
- **A continuation** — any line indented deeper than the option column. It
  continues the line above it whatever it opens with, so a wrapped value
  whose next line begins with an inline role stays in that value.
- **Unclassified** — any other line at the option column (an inline role,
  stray prose). It joins no value and is preserved verbatim by every save,
  and so is a deeper line continuing it.

**Residue is one option, and lossless** (ADR-018 increment 6). Its entries
are joined by ``;``, and an entry's own ``;`` is written ``\;`` and its ``\`` as
``\\``, so an entry holding a semicolon reads back as one entry. Those two are
the only escapes, and any other backslash reads as written, so a residue
written before the escape existed reads as it always has.

Lines are split on CRLF, a lone CR and LF, and each keeps its own terminator
on write, so a CR-only file stays CR-only and a file with mixed endings keeps
them line by line. A form feed, ``\x85`` and the Unicode line and paragraph
separators are not line breaks here: ``str.splitlines`` would split a title on
them and write it back joined by a newline that was never in the file.

A new entry lands after the last entry of its own type, separated from what
precedes and follows it by a blank line (BUG_006); with no entry of that type
it is appended to the end. That is the rule when the caller names no
placement, and it does not parse the document's structure.

A caller can name one (BUG_074 (b)): ``--section "<title>"`` puts the entry at
the end of the section with that title, of any level, and ``--after <id>``
directly after that entry. A **title** is a line at column 0 underlined — and
optionally overlined with the same line — by one punctuation character repeated
at least as long as the title, docutils' own condition for a title it accepts
without complaint; an indented line never is, which keeps directive bodies out.
"The end of the section" is the end of its **own** content — after its last
non-blank line, before the next title of any level — because in
reStructuredText everything after a subsection's title belongs to that
subsection, and the wider reading would file the entry under whichever
subsection came last. A title or id that names nothing, a title two sections
share, and both options at once are refused with the file unchanged; none of
them falls back to the default, because an entry filed in the wrong section is
the commit-shaped repair job the option exists to remove. The markdown and
json backends have no sections and refuse either option.

**History is a comment at the end of the directive body** (BUG_073; the
user-approved option B of 2026-10-21). The rows are the same ones the other
backends store — ``from``, ``to``, ``reason``, ``forced``, and on a ruled transition
``ruling``, ``evidence`` and ``intermediate``; a field row's ``field``, ``was``,
``now``, ``reason``, ``date`` and ``evidence`` — written as YAML, indented one step
under a marker line at the directive's own option column, after a blank line:

.. code:: rst

   .. bug:: A defect
      :id: BUG_001
      :status: fixed

      The body.

      .. invariant-history:
         - from: filed
           to: reproduced
           reason: null
           forced: false
           ruling: maintainer, 2026-11-09
           evidence: 0123456789abcdef0123456789abcdef01234567
           intermediate: true
         - from: reproduced
           to: fixed
           ...

The marker carries **one** colon, and must: ``name::`` is directive syntax,
and an unknown directive is an error a strict Sphinx build fails on, while
``.. invariant-history:`` is a reStructuredText comment. A comment renders
nothing and needs no ``conf.py`` registration (checked against Sphinx 9.1.0,
docutils 0.22.4 and sphinx-needs 8.1.1: the double-colon spelling the option
was first sketched with fails ``-W`` as ``Unknown directive type``).

Reading, the first marker line in the body opens the block, and it runs over
every following line that is blank or indented deeper than the marker; none
of those lines is body, so the body round-trips. Body text a person wrote
after the block is still body and stays where it is. A block that is not
YAML, or not a list of rows, is an **error** naming the entry and the line,
never an empty history: read as empty, the next save would write the item's
empty history over the audit trail.

.. mermaid::

   graph TD
       T["save(item)"] --> B{"body changed?"}
       B -- yes --> R["replace the body span:<br/>new body, then the block"]
       B -- no --> H{"history changed?"}
       H -- no --> N["no history edit"]
       H -- yes --> E{"block present?"}
       E -- no --> I["insert blank line + block<br/>after the entry's last line"]
       E -- yes --> F{"rows left?"}
       F -- yes --> W["rewrite the block's own span"]
       F -- no --> D["remove the block and<br/>the blank line before it"]
       R --> C["re-read: title, status, fields,<br/>history as saved?"]
       N --> C
       I --> C
       W --> C
       D --> C
       C -- no --> X["refused, file unchanged"]
       C -- yes --> O["written"]

Writing, a transition with no block inserts one, blank line first, after the
entry's last non-blank line; with a block, it rewrites the block's own span.
Rows are dumped unsorted and unwrapped, so a re-dump of unchanged rows is the
same bytes and the diff of a transition is its status line plus the rows it
added. A changed body is written with the block put back after it; an
emptied history removes the block and the blank line before it. The re-read
before writing compares history as well, so a row YAML would read back
differently (a tuple becomes a list) is refused with the file unchanged, as
is a row YAML cannot write at all. ``item.history_matches_status`` therefore
reads a ``sphinx_needs`` project's statuses against their recorded history the
way it reads every other backend's.

**Built (:need:`ADR-018 <DEC_ADR_018>` increment 1; D3, D10)** — the history block above.
**Accepted, not yet built (increment 3).** In an enforced project
``sphinx_needs`` is the only items backend,
``items.path`` and ``items.closed_path`` lie under the docs project's source
directory, and ``records.backlog`` equals ``records.docs`` (increment 3).

.. comp:: The ``markdown`` items backend
   :id: COMP_ITEMS_MARKDOWN
   :part_of: COMP_CORE_ITEMS

   One Markdown file per item under ``items.path``, with YAML front matter.

.. comp:: The ``json`` items backend
   :id: COMP_ITEMS_JSON
   :part_of: COMP_CORE_ITEMS

   One JSON store of every item.

.. comp:: The ``sphinx_needs`` items backend
   :id: COMP_ITEMS_SPHINX_NEEDS
   :part_of: COMP_CORE_ITEMS

   Items as ``idea`` and ``bug`` needs on an rST page of the docs project, with
   their history in an ``invariant-history`` comment; invariant's own backlog
   (``docs/backlog.rst``).
