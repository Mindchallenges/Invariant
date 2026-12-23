ADR-045: Rulings
================

All thirty are the user's, of 2026-12-22 and 2026-12-23. Rulings 16 to 25 answer the user's
last ask of that day: an agent that can ask a question in its window can be set
to file it to the oracle, with everything needed to decide, so that the user is
never forced to go to the Mac or to look into the agent's window.

.. _adr-045-ruling-1:

**Ruling 1 — the style.** "Line map", chosen from three: each project is a
line and each task a stop on it. Not chosen: "Control room" (time is the
picture) and "Daily brief" (words first).

.. _adr-045-ruling-2:

**Ruling 2 — the line moves in time.** It opens at now, scrolls back through
finished work and forward through what is to come.

.. _adr-045-ruling-3:

**Ruling 3 — every setting.** Every setting can be changed from the page. A
critical one is locked behind the user's signature.

.. _adr-045-ruling-4:

**Ruling 4 — signatures are kept everywhere,** settings included. An unsigned
change to a locked setting is refused before work lands. This replaced an
earlier remark that a signature need not be stored. :ref:`Ruling 27
<adr-045-ruling-27>` says which changes it asks this of: those made from the
oracle.

.. _adr-045-ruling-5:

**Ruling 5 — when the passkey is asked.** Only when a setting gets looser: it
loosens a check, spends more, or lets more run unattended. Tightening is free.
Coding rules, commands the Mac runs, where the queue is kept, paired phones
and passkeys always ask.

.. _adr-045-ruling-6:

**Ruling 6 — who does what.** Next.js draws everything the user sees: queues,
settings, documents. invariant's Python engine stays the only part that reads
and changes projects, verifies passkeys and starts sessions. The rules exist
once.

.. _adr-045-ruling-7:

**Ruling 7 — diagrams.** Structure first: diagrams of parts and their links
become interactive Cytoscape.js ones, generated from the documents' own data in
the Archviz language. Sequence and state drawings stay Mermaid or PlantUML,
recoloured to match.

.. _adr-045-ruling-8:

**Ruling 8 — documents.** The Sphinx documents of every registered project are
readable in the oracle, in its style: read like a book, search all projects, go
from a task to its design and back, see what changed since the last look.

.. _adr-045-ruling-9:

**Ruling 9 — notes.** A note on a section becomes an item in that project's
backlog, with a link back, or goes to its running session.

.. _adr-045-ruling-10:

**Ruling 10 — light and dark** follow the device, on every screen.

.. _adr-045-ruling-11:

**Ruling 11 — landed and draft.** Documents show the landed version. A page
that a running session is changing says so and shows the draft with its changes
marked.

.. _adr-045-ruling-12:

**Ruling 12 — where it lives.** Inside invariant's repository. invariant's
checks must then cover TypeScript as well as Python, and the app follows all of
invariant's guidelines: four layers, SOLID, patterns, features as plug-ins,
documents before code.

.. _adr-045-ruling-13:

**Ruling 13 — the order.** Queues, settings, documents. The current page keeps
running until the new one can do everything it does; then it is removed.

.. _adr-045-ruling-14:

**Ruling 14 — one exception to two signed guidelines.**
``oracle.information-is-counted`` and ``oracle.only-exceptions-are-named`` get
one: a project's line may show its tasks one by one. Everything else stays
counted. The user signs the exact wording before the first building step; this
record proposes it (:need:`DEC_ADR_045_D4`).

.. _adr-045-ruling-15:

**Ruling 15 — the mockup is approved** as the design to build. Its boards are
described in full in :doc:`oracle-panel.rst </architecture/oracle-panel>`,
"The line map: the design of record (ADR-045)", because the canvas is not in
the repository.

.. _adr-045-ruling-16:

**Ruling 16 — where a question appears.** By default the whole question is in
the oracle and the window shows it in short. The first answer counts and closes
the other place. It is a setting of each project; the other values are the
oracle only, and the window first with the oracle after some minutes.

.. _adr-045-ruling-17:

**Ruling 17 — an incomplete question is refused** by the engine before the user
sees it, naming what is missing. Complete means: what it is about in plain
words, why it is asked now, what each choice leads to, which one the agent
recommends and why, and every picture, text or page it refers to attached.

.. _adr-045-ruling-18:

**Ruling 18 — while it waits** the agent does everything that does not depend on
the answer, then waits. The queue still holds: no second task starts in that
project.

.. _adr-045-ruling-19:

**Ruling 19 — what the user can do with it.** Tap a choice; write their own
answer, alone or added to a choice; ask back in the same place while the
question stays open; add a photo, or draw on a picture the agent sent; put it
off with a reminder.

.. _adr-045-ruling-20:

**Ruling 20 — the agent never decides on its own.** The user can ask its
opinion, it replies, and the user still decides. There is no "you decide" and no
default after a time.

.. _adr-045-ruling-21:

**Ruling 21 — voice in two steps.** First, talking in the oracle: an alert opens
the question, the oracle reads it aloud, the user answers by speaking. No phone
company is involved. Later, as an extra that is off until it is switched on, a
real ringing call through a German internet-phone provider. What becomes
of the call is :ref:`ruling 25 <adr-045-ruling-25>`.

.. _adr-045-ruling-22:

**Ruling 22 — when it asks aloud.** Only when everything stands still. A normal
alert comes first. Voice comes only when the agent has nothing left to do
without the answer, 15 minutes have passed unanswered, and it is inside the
hours the user set. All three are settings.

.. _adr-045-ruling-23:

**Ruling 23 — a spoken answer is read back** and counts only after the user's
yes. The written text is in the oracle and can be corrected. Nothing that needs a
signature is ever settled by voice.

.. _adr-045-ruling-24:

**Ruling 24 — the question boards are approved** (2026-12-23): boards 14 to 18, as
drawn. The screens for agents' questions are built together with the queues.

.. _adr-045-ruling-25:

**Ruling 25 — phone calls come later, as ideas of their own** (2026-12-23). The
ringing call to the user is a later step with its own backlog idea: it would slow
the first version, since the queue runs one entry at a time and the call needs
the question channel first. Calling other people is a separate idea, also for
later, with every call approved by the user before it is made. Neither has an
increment here; this record gives only the port a call would use.

.. _adr-045-ruling-26:

**Ruling 26 — two more locks** (2026-12-23). "Hours it may start work" and "Reopen
a lost window" ask for the passkey when they get looser, though the board drew them
without a lock.

*Note of 2026-12-23: the second name was wrong, and the mistake was the board's, not
the user's.* The board drew "Reopen a lost window: Once" over
``oracle.chain.failover``. That key says something else: how many further entries are
tried after one does not start. The page now calls it "When a task does not start,
try others". The user ruled on the wrong name, so its lock rests on
:ref:`ruling 5 <adr-045-ruling-5>`: more tries let more run unattended. A lost window
is reopened up to three times (:need:`DEC_ADR_038_D19`); those three are fixed in the
code and are no setting today. The boards were corrected the same day, and show
the lock on "Hours it may start work" too.

.. _adr-045-ruling-27:

**Ruling 27 — the passkey is for the oracle** (2026-12-23). It is asked only for
changes made from the oracle. At the Mac's keyboard the typed confirmation works
as today. The user was told that agents type on that Mac too, and chose this. It
withdraws a design reading of the proposed record, by which the terminal asked for
the passkey as well.

.. _adr-045-ruling-28:

**Ruling 28 — ADR-044's two screens** (2026-12-23) are drawn once, in the new app.
The engine half of its increments 4 and 5 is built as queued.

.. _adr-045-ruling-29:

**Ruling 29 — acceptance** (2026-12-23). The record is accepted and all 27
increments are queued.

.. _adr-045-ruling-30:

**Ruling 30 — a parallel mode comes first** (2026-12-23), as an idea
(:need:`IDEA_098`) and a record of its own (:need:`DEC_ADR_046`, which holds the
user's rulings on it), before this work starts. One task at a time stays the normal
way; the user can switch a project to parallel, and the orchestrator decides which
entries can run together. This record only says which of its increments could
(:ref:`below <adr-045-parallel>`) and leaves room on the line for several running
tasks (:need:`DEC_ADR_045_D3`).

.. _adr-045-ruling-31:

**Ruling 31 — 13 sessions, not 27** (2026-12-23). Asked "Should I regroup the new
Oracle's 27 queued steps into these 13 sessions, in both the queue and the design
record?", the user answered "start the redesign work as you planned with 13
sessions". Every session reads the documents, is judged and lands on its own, and
27 times that cost too much. One giant session was rejected: nothing would be
usable until its end. The increments keep their numbers, their order and their
acceptance.

.. _adr-045-sessions:

.. list-table:: The sessions
   :header-rows: 1
   :widths: 28 5 5 5 5 5 5 5 7 7 7 7 7 7

   * - Session
     - 1
     - 2
     - 3
     - 4
     - 5
     - 6
     - 7
     - 8
     - 9
     - 10
     - 11
     - 12
     - 13
   * - Increments
     - 1
     - 2-3
     - 4
     - 5-7
     - 8-9
     - 10-11
     - 12
     - 13-15
     - 16-17
     - 18-19
     - 20-22
     - 23-24
     - 25-27

A session that turns out too big lands what is finished and continues in a new window.

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/A77jp7GKt8FjrhXQ4CwZS7 (the canvas
"Oracle redesign: styles", page "The design").
