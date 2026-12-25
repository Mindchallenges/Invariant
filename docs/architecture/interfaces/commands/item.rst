invariant item
==============

::

   invariant item new <type> --title <t> [--field k=v]... [--body <text>]
                      [--section "<title>" | --after <id>]
       Files the item in its machine's initial state. Every --field is honoured
       or refused, never dropped: `id=X` replaces the minted id, and is refused
       if X is malformed or already spent in any store the backend reads
       (items.closed_path included), naming the clash; `status`, `type`,
       `title`, `residue` and `history` are refused, each naming the surface
       that sets it (a status is reached with `item transition`). A pair
       without `=` and a key given twice are refused. --section files at the
       end of the named section's own content and --after directly after the
       named entry; either naming nothing is an error, never a fallback, and
       the markdown and json backends refuse both. With neither, a
       sphinx_needs entry lands after the last entry of its type (BUG_006).
       A number is taken from the counter all worktrees share, so two
       sessions never get one number; a filing that fails after that leaves a
       gap. A counter that cannot be read is refused and nothing is filed
       (ADR-046 D11; components, core/numbers).
       manifest.md, "What item new writes".
   invariant item list [--type <t>] [--status <s>] [--open]
   invariant item show <id>
   invariant item transition <id> <status> [--reason <text>] [--force]
                             [--evidence <commit> [--ruling "<who, date>"]]
       --evidence is the commit the transition rests on, given alone or with
       a ruling (DEC_ADR_022_D1). It must resolve to a commit, or nothing is
       written, and every history row the command writes carries its full
       hash. --ruling needs --evidence, and is refused alone; the ruling is
       recorded on every row beside the commit. Only a ruling walks a missing
       edge: where the machine has no direct edge but exactly one state lies
       between, that state is recorded too, on the ruling — how an
       ALREADY-FIXED bug goes filed -> reproduced -> fixed in one command and
       one write (state_model.md, "An already-fixed bug closes through a
       ruling"). A commit alone buys no route: filed -> fixed with
       --evidence and no --ruling is refused, naming the ruled route.
   invariant item set <id> [--field k=v]... [--add k=v]... [--remove k=v]...
                           [--unset k]... --reason <text> [--evidence <commit>]
       Changes an existing item's fields (DEC_ADR_023_D1): --field replaces
       a value, --add and --remove edit it as a comma-separated list (a field
       --remove empties is dropped), --unset drops it. Every change is
       checked before anything is written, then one save; each field that
       changed gets one history row. Refused, writing nothing: no change or
       no --reason; id, status (naming `item transition`), type, title,
       residue (naming `item residue`) and history; a key that is not a
       plain name or that the backend cannot hold as a field; a key under
       two operations; a value with a line break; an empty --field value;
       --remove of a value not held and --unset of an absent field; a commit
       that does not resolve. Any state, terminal included (DEC_ADR_023_D3).
   invariant item residue <id> [--add <text> | --clear <text>]
   invariant item migrate --to markdown|json|sphinx_needs [--path <p>]
                          [--closed-path <p>] [--from <reader>] [--id <session>] [--dry-run]

**Built (ADR-018 increment 1).** On ``sphinx_needs``, ``transition`` persists
its history rows in an ``.. invariant-history:`` comment block, so ``show`` reads
them back on that backend too (BUG_073).

**Built (ADR-018 D14, increment 6).** ``item migrate`` moves every item, from
the configured store and its closed store (``items.closed_path``), into the
named backend, with its id, fields, residue, body and history. ``--path`` is
the target store, which for ``sphinx_needs`` defaults to the docs project's
folder ``backlog``. With ``--closed-path``, an item in a terminal state of its
machine goes there instead; a closed store no item goes to is not written.
The move is made on a staged copy of the target and read back by a fresh
backend. Every item must read back exactly (``core/items.differences``), or
nothing is written and each difference is named by item and field. Items
the target already holds are kept, and an id it holds is refused. The manifest
is left alone, and so is the source store, but for a page that becomes a
signpost ("A folder of pages", below). The output names the switch
(``items.backend``, ``items.path``, ``items.closed_path``), which the migration
session makes, deleting the source in the same session. ``--json`` carries
``backend``, ``path``, ``closed_path``, ``open``, ``closed``, ``kept``, ``settings``,
``dry_run``, ``converted``, ``unconverted`` and ``notes``.

**Built (ADR-018 ruling 20).** A body moves as written, byte for byte and
without pandoc, when both backends hold the same markup (``markdown`` and
``json`` hold Markdown, ``sphinx_needs`` rST). From Markdown to rST each body is
converted by ``docs migrate``'s converter, with the docs environment's pandoc
(refused before anything is written, naming ``pypandoc_binary==1.17`` and
``invariant docs venv``, or naming the missing docs project) and ``--from``'s
reader (``gfm`` by default), as text standing inside a directive: a heading
becomes a rubric, and a horizontal rule is left unconverted. Links follow
``docs migrate``'s rules, read against the store's directory, and a link to
an item's own file in a markdown store becomes ``:need:`` to that item. The
read-back compares the body as converted. Each construct left as ``.. invariant-unconverted::`` is named by target store, line, item and reason
(``unconverted``: ``id``, ``path``, ``line``, ``reason``), and each note by item. rST
to Markdown has no converter: a move that would need one, any item carrying
a body, is refused, naming the items, and writes nothing.

**Built (ADR-018 D8, increment 5).** ``item new`` (its title, body and
fields), ``item transition`` (its reason and ruling) and ``item residue --add``
are refused, writing nothing and exiting 1 with the verdict, when the text
names a decision, requirement, ui or rule need id (``DEC_``, ``REQ_``, ``UI_`` or
``RULE_`` by default) that the recorded build of the tree, or else the last
build recorded, does not hold, or when no build is recorded at all:
``items.decisions_linked``. While the project migrates the write goes through
and the verdict is printed on stderr as a warning. ``item transition --force --reason`` passes it, the recorded route.

An item command a gate refuses prints the ways past it after the verdict, as ``pipeline advance``
does, and with ``--json`` answers ``{advanced: false, gates}`` with ``choices`` on each
(:need:`DEC_ADR_044_I2`).

``item show`` prints the history, one row per line, with its reason, ``forced``,
the ruling and the evidence commit (on a row that names a commit with no
ruling too, IDEA_052), and marks a row recorded on a ruling
rather than walked — which is what tells a ruled close apart from a
``not_reproducible`` one. A field row (``item set``) prints as ``<field>: <was>
-> <now>``, an absent value as ``(unset)``, with its reason, date and commit.

**Built (:need:`ADR-036 <DEC_ADR_036>` increment 1, :need:`DEC_ADR_036_D4`).**
With ``items.commit_on_write`` on, ``item new``, ``transition``, ``set`` and
``residue`` run in the main checkout commit the items store's changed paths
alone as they write, ``Backlog: <verb> <id>``, under ``locks/items.lock``. A
commit that is refused is printed on stderr as ``backlog not committed:
<reason>`` and the command exits as the write did; the next write's commit
takes the paths again. In a session worktree they commit nothing.

**Built (IDEA_051, :need:`DEC_ADR_023`).** ``item set`` changes the fields an
item was filed with, which before it only a hand edit of the store could:
``affects``, ``severity``, ``priority``, ``batch`` and the rest. Its shape and
refusals are in the synopsis above. The text it adds, the new values and the
reason, is asked of ``items.decisions_linked`` as ``item new``'s fields are,
and a blocking verdict refuses the write with exit 1; there is no ``--force``.
``--evidence`` is resolved as ``item transition``'s is (:need:`DEC_ADR_022_D1`)
and recorded on every row; ``--ruling`` is not offered, since a field change
has no route to buy. A ``--field`` to the value already held and an ``--add``
of a value already listed change nothing; a command that changes nothing
writes nothing, prints ``nothing changed`` and exits 0. The command writes the
items store alone, through the backend, so ``items.exempt`` covers it as it
covers ``new`` and ``transition``. ``--json`` carries the item and
``changed``, the rows written. Each row is ``field``, ``was``, ``now``,
``reason``, ``date`` and, when given, ``evidence``, with no ``from`` and ``to``
(:need:`DEC_ADR_023_D2`; state_model.md, "Domain: work item").

.. comp:: The work items commands
   :id: COMP_CMD_ITEMS
   :part_of: COMP_CLI_MAIN

   The command group for ``invariant item``: new, list, show, transition,
   set, residue and migrate; each command's contract is in this section.

A folder of pages
-----------------

``item migrate --path`` names the target. For ``sphinx_needs`` it is one page (``<name>.rst``) or a folder of
pages (any other path, or a folder that is there), by default the docs project's ``backlog`` folder;
``--closed-path`` may be either too. A folder takes the items in the order of their ids, as many on a page
as ``docs.pages.max_lines`` allows. From a page into a folder of the same docs project the page becomes a
signpost, since an id may not stand twice in one build; a line that would be on no page refuses the move.
Each guideline that covers the page and not the folder gets the folder (``guidelines render`` is owed). In
every other move the source is left alone. Item commands refuse the old page from then on, so
``items.path`` is switched in the same session. ``--json`` adds ``signposts`` and ``widened``; ``--dry-run``
writes nothing. On a folder, ``item new`` refuses ``--section`` and ``--after``: an item goes where its id
belongs (:need:`DEC_ADR_047_D7`).
