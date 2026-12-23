A work item
===========

Two item types with distinct lifecycles.

.. mermaid::

   stateDiagram-v2
       direction LR
       state "idea" as I {
           [*] --> proposed
           proposed --> accepted
           proposed --> dropped
           accepted --> in_progress
           in_progress --> done
       }
       state "bug" as B {
           [*] --> filed
           filed --> reproduced: red test, or a ruling (red with the fix reverted)
           filed --> not_reproducible
           filed --> wont_fix
           reproduced --> fixed: item.bug_reproduced_before_fix
           reproduced --> not_reproducible
           reproduced --> wont_fix
           fixed --> verified
           fixed --> reproduced
           verified --> closed: item.residue_matches_status
           verified --> reproduced
           verified --> wont_fix
       }

The ``filed → reproduced`` edge is load-bearing: a bug may not enter ``fixed``
without having passed through ``reproduced``, because a fix for an unreproduced
defect proves nothing. The repro-proving agent owns that transition and is the
only actor allowed to make it.

An already-fixed bug closes through a ruling, not a new edge
------------------------------------------------------------

``bug-reproducer`` has a fourth verdict besides "red", "blind" and "device
only": ALREADY-FIXED — the test passes on the base branch, goes red with a
named commit reverted, and that commit is the fix. The only engine route from
``filed`` used to be ``not_reproducible``, which records "we tried and it did not
fire" about a defect that was real and is fixed, so a consuming project
hand-edited the status instead and kept no record of the ruling at all
(IDEA_019).

``invariant item transition <id> fixed --ruling "<who, date>" --evidence <commit>`` records it, and **the bug machine is unchanged**. Two shapes were
weighed:

+-------------------------------------+----------------------+--------------------------------+
|                                     | A ``filed → fixed``  | One ruled command recording    |
|                                     | edge, legal with a   | ``filed → reproduced → fixed`` |
|                                     | ruling               |                                |
+=====================================+======================+================================+
| The invariant above                 | Broken in its        | Kept: ``fixed`` is still       |
|                                     | literal form; the    | reached only through           |
|                                     | gate would have to   | ``reproduced``                 |
|                                     | learn an exception   |                                |
+-------------------------------------+----------------------+--------------------------------+
| ``item.bug_reproduced_before_fix``, | Both need a second   | Both read the history as they  |
| ``item.history_matches_status``     | accepted shape       | always have                    |
+-------------------------------------+----------------------+--------------------------------+
| What the reproduction row claims    | —                    | A reproduction on the pre-fix  |
|                                     |                      | tree, which is exactly what a  |
|                                     |                      | test red with the fix reverted |
|                                     |                      | is                             |
+-------------------------------------+----------------------+--------------------------------+

The second is chosen because the invariant's reason is satisfied rather than
waived: the reason "a fix for an unreproduced defect proves nothing" is about
evidence, and a test that goes red with the fix reverted IS that evidence. The
row does not pretend it was walked: it carries ``intermediate: true`` and
``item show`` prints "recorded on the ruling, not walked".

What the command does, in order:

1. ``--ruling`` needs ``--evidence``, and is refused alone, naming it. The
   evidence is resolved to a full hash through ``core/git.resolve_commit``, and
   a name that is no commit here is refused — a ruling resting on a string
   nothing can check is not provenance. ``--evidence`` alone is legal
   (IDEA_052, :need:`DEC_ADR_022_D1`): it records the commit a plain
   transition rests on, resolved the same way, and buys no route.
2. Where the machine has no direct edge, the route is the **one** state both
   edges reach (``_one_step_between``), read from the machine rather than named
   in code. None, or two, and the edge is refused as before — ``filed → verified`` is two unwalked states, and a ruling vouches for one. Without a
   ruling, a commit or not, the refusal names the ruled route instead of
   leaving ``--force`` as the only visible way past it.
3. Each step is gated as if it were walked — the exit gates of the state left
   and the entry gates of the state entered, with the item as the previous
   step left it — and **nothing is written unless every step passes**. Then
   one save writes both rows.
4. Every row the command writes carries ``ruling`` and ``evidence``; a ruling on
   an edge that does exist (``reproduced → fixed``) annotates that one row.
   So does a commit given alone, which is how an ordinary ``reproduced →
   fixed`` names the fix commit, checked to resolve, rather than leaving it
   in the body's prose only.

Who may rule is recorded, not enforced. The ruling text names the person and
the date, and ``bug-reproducer`` still never runs the command itself: it reports
ALREADY-FIXED with the commit and names this command, and the user runs it. A
verdict without the revert-red check — the test passed, the commit was found
by ``git log`` — is not a reproduction, and its route stays ``not_reproducible``.

**Body text.** A transition writes status and history and never rewrites the
body, on every backend — pinned by a round-trip test per backend on this
path, including the ``sphinx_needs`` fixture BUG_065 was fixed against. On
``sphinx_needs`` the rows, ruling and evidence included, are kept in the
entry's ``.. invariant-history:`` comment block, which is not body (BUG_073;
manifest.md, "The ``sphinx_needs`` round trip").

**Retirement is deferred.** Moving a closed entry into a backend-declared
closed store in the same transition is the other half of IDEA_019. Its
manifest key now exists: ``items.closed_path``, unset by default so the markdown
backend grows no archive, landed with BUG_074 (c), and today it is READ — id
minting and ``item new``'s explicit-id check both count the ids retired there
(manifest.md, "The ids a store has spent, and the closed store"). No
transition writes it; ``item migrate --closed-path`` (ADR-018 D14) fills a new
one, once, with the items in a terminal state, reading each item's machine
for which states those are. Retiring on close stays deferred because none of what would make it
safe exists yet: a move touches two files, so it is not one atomic outcome
without a recovery story for a write that lands in one and not the other; the
closed file has its own layout, and placing an entry there is the placement
question BUG_074 (b) answered for the open store only.

A separate field records *residue* — what remains owed after the status says
done, such as a device soak that has not been run. Status and residue are
distinct on purpose: a status of ``fixed`` with an unfulfilled residue is a
normal, honest state, and collapsing the two produces documents that claim
more than was proven. ``item.residue_matches_status`` guards the closing state
on **entry** in both machines — ``bug.closed`` and ``idea.done``. Entry rather
than exit because both are terminal: nothing ever leaves them, so an exit gate
there is never evaluated and an entry could close owing three legs with the
gate named to prevent exactly that staying silent.

A field changes outside the machine, in the history beside it
-------------------------------------------------------------

An item's fields — ``affects``, ``severity``, ``priority``, ``batch``,
``decided_by`` and the rest — are not states, and no machine edge moves them.
``invariant item set`` changes them (IDEA_051, :need:`DEC_ADR_023`), and records
each change in the same history the transitions are recorded in, as a row of
another kind:

.. code:: yaml

   - from: filed
     to: reproduced
     reason: red test committed
     forced: false
   - field: affects
     was: COMP_CORE_ITEMS
     now: COMP_CORE_ITEMS, COMP_CORE_RULES
     reason: the rule check turned out to be the owner
     date: '2026-11-16'

**A field row names no ``from`` and no ``to``**, and that is the whole of how it
stays out of the status walk (:need:`DEC_ADR_023_D2`). ``item.history_matches_status``
walks only rows that name a ``to``, and ``item.bug_reproduced_before_fix``
looks for ``to: reproduced``; neither rule changes, and a project whose history
interleaves field rows with transitions reads exactly as it would without
them. ``was`` and ``now`` are the field's whole value either side of the change,
null where it was or became absent, so a row reads on its own.

.. mermaid::

   graph TD
       S["item set id --field / --add / --remove / --unset<br/>--reason [--evidence]"] --> K{"every key a field the<br/>backend can hold, one<br/>operation per key?"}
       K -- no --> R1["refused, nothing written<br/>(status: item transition)"]
       K -- yes --> V{"values well-formed; --remove and<br/>--unset name what is there;<br/>the commit resolves?"}
       V -- no --> R1
       V -- yes --> C{"any field changes?"}
       C -- no --> N["nothing changed: nothing written, exit 0"]
       C -- yes --> L{"items.decisions_linked<br/>on the added text"}
       L -- blocks --> R2["refused, exit 1, nothing written"]
       L -- clean or warns --> W["one save: the fields, and one<br/>field row per field changed"]

**A terminal state does not freeze the fields** (:need:`DEC_ADR_023_D3`). The
machine guards the status, and the status is out of the command's reach in
every state; a field is how the item is linked and filed. The changes that
reach a closed item are traceability ones — a ``decided_by`` naming a decision
written after the close, an ``affects`` following a renamed element that the
strict build requires of closed entries too — and refusing them would send
exactly those writes back to the hand edit. Nothing proven is lost: the row
keeps the old value beside the new.

The store the gates cannot sit in front of
------------------------------------------

Work items are data, and ``items.exempt`` holds them out of session isolation —
deliberately: every session touches the backlog, and routing it through a
branch produces conflicts with no review value. The cost is that the FSM's
invariants bind only callers who go through the CLI. Writing the file directly
never asks the machine, so it is never refused, and nothing records that
anything was skipped. Seven bugs in this library's own backlog reached ``fixed``
with an empty history exactly that way.

``item.history_matches_status`` covers the gap from the other side. It is bound
to the ``stop`` event rather than to any transition — there is no transition to
attach it to — and at turn end it re-derives each item's status by walking its
recorded history through that type's machine, reporting the ones that
disagree: a status no history explains, a history that ends somewhere else, an
edge the machine does not have. A ``forced`` entry is not drift; an override
went through the machine, was refused, and recorded a written reason, so
flagging it would report the audit trail working. A field row is not walked
at all: it names no ``to`` (above). A status whose history holds field rows
and no transition is reported as having no recorded transition, the same
finding as an empty history, rather than as a history ending at the initial
state.

This is the same shape as the memory domain's index check below — not "you may
not do this", but "this store no longer says what it means".

**Built (:need:`ADR-036 <DEC_ADR_036>` increment 1, :need:`DEC_ADR_036_D1`
to :need:`DEC_ADR_036_D5`).** The exemption has a second cost: an item write
made in the main checkout stays there as a working change until someone
commits it, and ``sweep run`` refuses a main checkout with any tracked
change. With ``items.commit_on_write`` on, the work-item domain commits each
of its writes where it is made: after the save, under ``locks/items.lock``,
the items store's changed paths alone, ``Backlog: <verb> <id>``. The commit
is after the machine, not instead of it; nothing about what a status means
changes, and a refused commit never undoes or fails the write.

.. mermaid::

   sequenceDiagram
       participant CLI as item command (main checkout)
       participant W as domains/workitem
       participant B as core/items backend
       participant G as core/git
       CLI->>W: transition / new / set / residue
       W->>W: link check, gates (no lock held)
       W->>W: take locks/items.lock
       W->>B: save(item)
       W->>G: commit_changed(store_paths, "Backlog: <verb> <id>")
       G-->>W: None, or why not
       W->>W: release the lock; a reason kept on notes
       W-->>CLI: the item; notes printed on stderr

A write in a session worktree, the sweep's filings (committed by the sweep
with its record) and ``item migrate`` commit nothing through the domain.

.. comp:: The idea machine
   :id: COMP_MACHINE_IDEA
   :part_of: COMP_DOMAINS_WORKITEM

   ``data/machines/idea.yaml``: an idea's statuses and the transitions between
   them. ``proposed`` and ``accepted`` carry the ``ready`` role, which the
   oracle's backlog fallback reads (:need:`DEC_ADR_027_D12`); they and
   ``in_progress`` carry the ``mirror`` role, the states the backlog mirror
   puts on the queue (:need:`DEC_ADR_027_D45`). ``done`` carries the
   ``delivered`` role: a queue entry waiting on the idea is met there
   (:need:`DEC_ADR_027_D66`).

.. comp:: The bug machine
   :id: COMP_MACHINE_BUG
   :part_of: COMP_DOMAINS_WORKITEM

   ``data/machines/bug.yaml``: a bug's statuses, ``filed`` to ``reproduced`` to
   ``fixed`` and the ruled transitions, with ``filed → reproduced`` kept for
   ``bug-reproducer``. ``reproduced`` carries the ``ready`` role
   (:need:`DEC_ADR_027_D12`); ``filed`` and ``reproduced`` the ``mirror`` role
   (:need:`DEC_ADR_027_D45`), and ``filed`` the ``reproduce`` role, so its
   entry starts a reproduction first (:need:`DEC_ADR_027_D50`). ``fixed``,
   ``verified`` and ``closed`` carry the ``delivered`` role: a queue entry
   waiting on the bug is met there (:need:`DEC_ADR_027_D66`).
