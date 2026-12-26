ADR-045: Rulings (from ruling 43)
=================================

The user's, as :doc:`the first 42 <rulings>` are. Each names the question it answers, as ``invariant ask``
keeps it.

.. _adr-045-ruling-43:

**Ruling 43 — a task's model and effort: one screen, as drawn** (2026-12-26). Asked "Shall this new
screen of the Oracle app be built as drawn?" (question 1819dadad69e), with a drawing of it in dark and in
light, the user chose "Build it as drawn": one screen with both lists and one button, and at most one
signature for both changes. Not chosen: two screens, one for each list; changing the drawing first. The
drawing is not in the repository, so
:ref:`the page of the screens <oracle-app-task-model>` describes it and is the design of record. It is
built by :need:`DEC_ADR_045_I18B`.

.. _adr-045-ruling-44:

**Ruling 44 — a house rule may be changed while a task is under way, with a warning** (2026-12-26).
Asked "May you change a house rule from the phone while a task is under way in that project?" (question
1692f156836b), the user chose "Yes, with a warning": the change works at any time, and the app says first
that the task under way may have to repeat its checks. Not chosen: not while a task is under way, which had
been recommended; mending the fault behind it first (:need:`BUG_220`). It belongs to
:need:`DEC_ADR_045_I19`, which builds the house rules.

.. _adr-045-ruling-45:

**Ruling 45 — a note is sorted by an agent and gets its place on the line** (2026-12-26). Asked
"Shall a note you leave in a document start work by itself?" (question 32d79a515514), the user took
none of the three choices and wrote: "A note should be handed to a backlog creator. And get
prioritized and placed in proper position in the line." It changes :need:`DEC_ADR_045_D12`, where a
plain command filed the note as an idea. Not chosen: like every other item, at the end of the line;
it stays in the backlog until the user puts it on the line; the user chooses for each note.

How it is read (*design readings*, for :need:`DEC_ADR_045_I24` to build):

- The notes of a project are sorted together, by one conversation of its own: the task "Sort your
  notes", first of what is to come and never beside a task where a line runs one at a time
  (:ref:`ADR-038 <adr-038-ruling-1>`).
- Its agent does what the backlog curator does: idea or bug, whether it is there already, how
  important. What a note leaves open is written into the item, and the task that builds it asks.
- The engine finds the place from that, as for every item of the backlog: before the first task from
  the backlog that is less important, else at the end. What the user placed or moved by hand keeps
  its order, and what they took off the line stays off.

.. _adr-045-ruling-46:

**Ruling 46 — on the line a bug and an idea are ordered by priority first, then by tier** (2026-12-26). Asked
"Where shall a bug stand among the ideas on the line?" (question 7e1b44f10198), the user chose "Priority first,
then tier": high before medium before low; where two are equal the tier decides, and a bug comes after the
ideas of the same priority. It holds for every project and for every item that is new; tasks already on the
line keep their places. It changes :ref:`ADR-027 ruling 18 <adr-027-ruling-18>`, which ordered them by the
backlog's rank, the tier first. Not chosen: bad bugs before everything; as it is, the tier first. It is
built with :need:`DEC_ADR_045_I24`, whose notes get their places by it.
