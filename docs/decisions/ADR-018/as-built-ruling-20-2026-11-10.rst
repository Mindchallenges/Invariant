ADR-018: As built: ruling 20 (2026-11-10) to Open questions
===========================================================

As built: ruling 20 (2026-11-10)
--------------------------------

``item migrate`` converts item bodies, as the architecture docs describe it
(cli.md, "Work items"; manifest.md, "Backends for work items"; overview.md,
``core/items``, ``core/mdconvert``, ``domains/docs`` and ``domains/workitem``).
Where the build settles what the ruling left open:

- **A body format is the backend's.** ``markdown`` and ``json`` hold Markdown,
  ``sphinx_needs`` rST (``core/items``' ``body_format``). JSON's bodies are the
  text ``item new --body`` is given, as the markdown backend's are, so a move
  between those two stays byte for byte, as increment 6 proved it.
- **Only Markdown to rST converts.** The same format on both sides moves as
  written, byte for byte, and pandoc is never run. An empty body is never
  converted.
- **rST to Markdown is refused** (``sphinx_needs`` to ``markdown`` or ``json``)
  when any item carries a body, naming the items, and nothing is written.
  The converter is one way, ruling 20 names that way only, and a body moved
  as written would put rST in a Markdown store, the mislabelling ruling 20
  rejected in the other direction; a later Markdown-to-rST move would then
  convert rST as Markdown. Items with no body move. This is the
  conservative choice, and the first to be reopened if a project needs to
  move back.
- **The converter is ``docs migrate``'s.** ``domains/docs.item_body_converter``
  resolves the docs project, its pandoc (refused before anything is
  written, naming ``pypandoc_binary==1.17`` and ``invariant docs venv``, as
  ``docs migrate`` refuses; with no docs project, naming that) and the
  decision prefix, and converts each body through
  ``core/mdconvert.convert_prose``. A link is mapped by ``docs migrate``'s
  rules, read against the directory the item's store sits in, plus one:
  a link to an item's own file in a markdown store (``<id>.md``) becomes
  ``:need:`` to that item, as a link to a record becomes its record need.
  About two hundred of this repository's item links are of that kind. ``item migrate --from <reader>`` names pandoc's reader, as ``docs migrate`` does.
- **A body is converted as nested text** (``convert_prose(..., nested=True)``):
  it stands inside a directive, where a section and a transition cannot
  open. A heading becomes a rubric, as a deeper heading inside a decision
  need already does. A horizontal rule has no form there and is left
  ``invariant-unconverted``; the same holds now inside a record's decision
  needs.
- **The read-back** compares every item with its body as converted, newlines
  at either end dropped, as the backend stores it. A body pandoc writes
  with a leading indent (a block quote first) would read back differently
  and refuse the move by name; none of this repository's does.
- **Each construct left unconverted is named** by item, target store, line
  and reason (``Migration.unconverted``; ``--json``'s ``unconverted``), read from
  the staged store before anything is written, including one inside a list
  item. The converter's notes (an anchor dropped) are named by item.

The proof, behind ``INVARIANT_TEST_SPHINX_BUILD`` (the starter's pins,
sphinx-needs 9.2.0, ``pypandoc_binary`` 1.17): a copy of this repository's
backlog (163 items) migrated into a migrating toy project's starter, with
``DEC_ADR_001`` to ``DEC_ADR_019`` minted first as increment 7 converts the
records first, converted with the real pandoc, read back, and built
strictly. The build fails with 51 diagnostics, every one an
``invariant-unconverted`` construct, and they are exactly the 51 the migration
named, in 33 items: 38 links to architecture pages the toy project has not
converted (``oracle.md`` 12, ``cli.md`` 9, ``state_model.md`` 7, ``manifest.md`` 6,
``oracle-panel.md`` 2; ``overview.md``, which the starter has, converted), 3
links to ``guide/oracle-web.md``, 7 horizontal rules (all in BUG_016), and 5
raw HTML constructs (``<id>`` in BUG_003, ``<message>`` and ``<abs>`` in BUG_067,
``<record>``/``<line>``/``<col>`` and ``<head prefix>`` in BUG_090), placeholders
written without backticks that a Markdown reader takes as tags. In this
repository the 41 links name files under ``docs/``, so they convert to ``:doc:``
references once those pages are pages of the docs project, which increment
7 makes them before it moves the items; the twelve others are rewritten by
hand.
With the stand-in pandoc: a same-format move running no pandoc, ``json``
bodies converted, rST to Markdown refused by item and an item with no body
moving, an unconverted construct named by line, and a missing pandoc and a
missing docs project each refused with nothing written.

Alternatives rejected
---------------------

+----------------------------------+----------------------------------+
| Alternative                      | Why not                          |
+==================================+==================================+
| Fixed prefixes for every         | Ruled out (11): Heap's 1,291     |
| baseline type                    | needs keep their ids under       |
|                                  | roles.                           |
+----------------------------------+----------------------------------+
| Generate ``conf.py`` from the    | The two sphinx-needs majors take |
| manifest                         | different keys (run), and        |
|                                  | ``conf.py`` holds a project's    |
|                                  | theme, extensions and its own    |
|                                  | fields. The engine checks the    |
|                                  | build output instead (D6).       |
+----------------------------------+----------------------------------+
| Derive ``docs.needs`` from a     | ``conf.py`` names no roles, its  |
| hand-built project's ``conf.py`` | status list is every type's, and |
| at adoption (BUG_128)            | a link rule fitted to the needs  |
|                                  | as they stand hides the ones it  |
|                                  | should name. The settings are    |
|                                  | named instead (B128).            |
+----------------------------------+----------------------------------+
| ``init --force`` keeps the whole | It would copy settings the user  |
| ``docs`` block of a migrating    | never meant to keep through a    |
| manifest (BUG_147)               | rewrite, against what ``--force``|
|                                  | is for. The description is what  |
|                                  | a wrong value misreads (B147).   |
+----------------------------------+----------------------------------+
| Refuse a requirements file that  | D4 accepts ranges (dang's file), |
| is not fully pinned (BUG_124)    | and a pinned file can still miss |
|                                  | a dependency, so the refusal     |
|                                  | alone proves nothing runs. Such  |
|                                  | a file is resolved instead, and  |
|                                  | every environment is checked     |
|                                  | (B124).                          |
+----------------------------------+----------------------------------+
| ``uv pip install -r`` for a      | It keeps whatever an earlier     |
| ranges file (BUG_124)            | sync left, so two environments   |
|                                  | from one file can differ. A      |
|                                  | resolved lock synced exactly     |
|                                  | does not (B124).                 |
+----------------------------------+----------------------------------+
| Parse rST for the gates          | ``needs.json`` is what           |
|                                  | sphinx-needs itself resolved, so |
|                                  | the gate cannot disagree with    |
|                                  | the build.                       |
+----------------------------------+----------------------------------+
| ADR-015 D1's ``linkcheck`` and   | A needflow directive warns under |
| ``needs`` builders as this gate  | every non-HTML builder (run,     |
|                                  | dang). The network check of      |
|                                  | linkcheck also does not belong   |
|                                  | in a per-change design gate.     |
+----------------------------------+----------------------------------+
| Rules authored as needs, with    | ADR-012 D3 makes the YAML the    |
| the ruleset generated from them  | one source that the evaluators,  |
|                                  | the baseline and the verdicts    |
|                                  | read. Rendering keeps one owner. |
+----------------------------------+----------------------------------+
| A mechanical check for design    | Prose cannot be classified       |
| prose in items or reports        | deterministically. Ruling 12     |
|                                  | asks for a judgement rule plus   |
|                                  | the link check.                  |
+----------------------------------+----------------------------------+
| Moving the strict build to a     | Ruling 3: every change that      |
| sweep above a budget             | touches the docs.                |
+----------------------------------+----------------------------------+
| A converter that invents element | What is an element is a design   |
| needs                            | judgement, so the converter      |
|                                  | leaves it to a deliverable       |
|                                  | (D14).                           |
+----------------------------------+----------------------------------+
| ``sphinx-build`` from ``PATH``   | An unpinned tool moves the       |
|                                  | warning baseline without a       |
|                                  | change in the docs, and an       |
|                                  | absent one reads as a pass       |
|                                  | (manifest.md, "Adapters").       |
+----------------------------------+----------------------------------+

Consequences
------------

- Every decision in every managed project gets a stable id, links to what
  it shapes, and a build that refuses a dangling reference.
- Every managed project needs uv and a docs environment, and every change
  that touches the docs pays one full strict HTML build (once per tree
  digest). For a docs project of Heap's size that is minutes.
  Items are needs in the docs project, so an ``invariant item`` status change
  is a docs change and owes that build too.
- Design work gains one step: decisions are needs before the session
  merges, and the design agents declare them.
- ``docs/adr/*.md`` stops being writable in an enforced project. invariant
  becomes enforced at increment 7, and this record is converted then.
- Heap goes from a build that has never failed to one that fails on 153
  warnings it already has. Its migration starts from that list.
- Until increment 7, invariant's own work is frozen (ruling 15). Increments
  1 to 7 are the only work that may start.

Open questions
--------------

None. Every input was ruled (rulings 1 to 20). The one question the design
surfaced, the level floor, was ruled as ruling 19, and the one increment 6
raised, item bodies, as ruling 20 (option (a) of the three it set out;
"As built: ruling 20"). Every other default is marked *recommended*.
Increment 8's questions were ruled on 2026-11-23 as rulings 21 to 24. Its
plan ("Planned: increment 8") was approved on 2026-12-05 (ruling 25).
