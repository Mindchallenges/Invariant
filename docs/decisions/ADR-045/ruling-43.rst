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

.. _adr-045-ruling-47:

**Ruling 47 — tasks that stay behind stand on the screen Leftovers** (2026-12-28). Asked "Where shall
you find a task whose conversation is closed, and one that has landed but left its folder behind?"
(question f00120d48d8c), with a drawing in light and in dark, the user chose "On the screen Leftovers, as
drawn": two lists above the conversations without a task, "Tasks whose conversation is closed" and "Tasks
that have landed", each task with how it stands and one button. Not chosen: on each project's own screen;
only at the Mac. The drawing is not in the repository, so :doc:`the page of that screen
</architecture/interfaces/oracle-app/leftovers>` describes it and is the design of record. The sentences
drawn are examples: each is said only where it is so. It belongs to :need:`DEC_ADR_045_I27B`.

.. _adr-045-ruling-48:

**Ruling 48 — eight small things of the old page go with it** (2026-12-28). Asked first "May seven small
things of the old page go with it?" (question 01e79bf24766), the user wrote "What are these small things?".
Each was then named with what the app has in its place, and asked "Which of these things on the old page
would you miss?" (question bdfad3ad1a16) the user chose "None of them". Not chosen: the Refresh button; the
list of what they tapped; one of the small counts, notes or links. What goes:

- the button "Refresh", since the app reads the Mac by itself every few seconds;
- "Recent" on a project, what was last tapped there with this device;
- how many tasks were started on a project today;
- that a conversation waits for work there;
- the card "Starting…" on the first screen, which the sheet a conversation is opened on says instead;
- how many of a project's tasks rest, which :ref:`ruling 47 <adr-045-ruling-47>` lists;
- the row on a project's screen that leads to its inspections, which are reached from the first screen;
- moving a suggestion before it is accepted, and a task that is held past one: it is accepted first.

It belongs to :need:`DEC_ADR_045_I27B`.

.. _adr-045-ruling-49:

**Ruling 49 — the app takes the front, and the old page stays behind a button** (2026-12-28). On their phone the
buttons "Look at it" and "Answer" on the app's first screen did nothing when tapped, so the user went to sign on the old page
and wrote: "Do the swap, but do not delete the old page and keep it beyond and bottom, similar to what we have for
loading the new design."

It is read as: behind a button, as the old page has had its button to the new app. So the app moves to ``/``, and the
old page keeps all it can do at an address of its own, one tap away in the app's header.

It changes the order of :ref:`ruling 38 <adr-045-ruling-38>`, whose yes was to a swap that deletes: the deletion is
a landing of its own, on a new word of the user, after the app's buttons are proven on their phone. What
:ref:`ruling 48 <adr-045-ruling-48>` lets go goes with it. It belongs to :need:`DEC_ADR_045_I27C`.

.. _adr-045-ruling-50:

**Ruling 50 — suggestions are one row a project, and each can be read and answered** (2026-12-30). Each suggestion
was a card of its own on the first screen, cut short, with one button. The user wrote: "why they are staying there
forever. What's the way out of them? ... I don't get enough information by the short description they have. Tapping on
them doesn't open and give more info, and I cannot remove them from there. I can only agree to put them on the line."
They ruled: one row a project with the count; a tap on it opens the list; each suggestion opens with its full text and can
be taken, started now, put off or dismissed; and a mockup is approved before anything is built. It belongs to
:need:`DEC_ADR_045_B287`.

.. _adr-045-ruling-51:

**Ruling 51 — the suggestions as drawn, putting off, and dismissing one that others wait for** (2026-12-31). Four
questions, answered together in the question dialog, with a mockup of six boards, numbered 32 to 37:

- *"Shall the suggestions be built as the mockup draws them?"* "Yes, build it like this": boards 32 to 36.
- *"What does putting a suggestion off do?"* "It goes out of the count and comes back quietly": until its day it is not
  counted on the first screen and stands folded at the end of the list; then it is counted again, without an alert. Not
  chosen: the same with an alert; only moving it to the end of the list.
- *"For how long can a suggestion be put off?"* "Tomorrow, a week, a month, or until I look for it": the last has no day, so
  it stays put off until it is brought back or taken. Not chosen: without the last; always one week.
- *"What stands in the place of Dismiss where other tasks wait for the suggestion?"* In the user's own words: "User should be
  able to either dismiss the suggestion or the suggestion and the ones that are waiting for it". So Dismiss is always there.
  Where others wait it names them and offers both: those left behind wait for it no longer, and a task that is on the line
  already is never dismissed with it, it only stops waiting. Not chosen: a sentence in its place (board 37); taking those
  that wait along without a choice.

The mockup is not in the repository, so :doc:`the page of the suggestions
</architecture/interfaces/oracle-app/suggestions>` describes it and is the design of record. It belongs to
:need:`DEC_ADR_045_B287`.
