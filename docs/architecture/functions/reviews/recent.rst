Recent reviews
==============

**Replaced by ADR-043 increment 3** (:need:`DEC_ADR_043_I3`): the section,
its tile, its "New" chip and the browser's store below are gone, and the
landings are on the Reviews screen ("As built in ADR-043 increment 3"
below). What follows records the feed as it was built. Its opened card and
its verdicts' insets went too, with ADR-043 increment 4, which gives a
landing its own screen ("As built in ADR-043 increment 4" below).

The Recent reviews feed (ADR-040 ruling 7, :need:`DEC_ADR_040_D8`,
:need:`DEC_ADR_040_I3`), drawn from this page's tokens and components with
no mockup round, reusing the verdict card's inset (ADR-037 D18). Read-only:
it offers no action, and nothing a person does here is sent to the Mac.
Increment 4 adds its one action, Overturn… ("As built for ADR-040
increment 4" below).

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | The overview, after Projects and before Signatures: a |
|                                  | section label "Recent reviews" (anchor ``reviews``)   |
|                                  | and one card per landing, newest first. Each          |
|                                  | project's Chain screen: the same cards for that       |
|                                  | project, after its Queue                              |
+----------------------------------+-------------------------------------------------------+
| A card, closed                   | A card that is a disclosure (``<details>``): the      |
|                                  | project as the kicker with the landing's age on the   |
|                                  | right, as a full card's meta row; the session's name  |
|                                  | as the title; a "New" chip (working tone) while this  |
|                                  | browser has not opened it; a note line, "Commit       |
|                                  | <12 characters> · <n> verdicts · <k> fail", or        |
|                                  | "Commit not recorded" for a landing made before the   |
|                                  | commit was recorded, and "No verdicts recorded" for   |
|                                  | a landing with none                                   |
+----------------------------------+-------------------------------------------------------+
| A card, opened                   | Reads ``GET /api/review?id=<landing>`` ("Reading…"    |
|                                  | until it answers) and draws one inset per verdict:    |
|                                  | "<rule> · <status>" as its head, the evidence lines   |
|                                  | (citations as ``path first-last``, tests, the N/A     |
|                                  | condition) in monospace, the note, "Read: …" when the |
|                                  | verdict says what was read, and "Judged by <agent>    |
|                                  | on <model>" from the host's stamp ("Judged by         |
|                                  | <agent>", or "Not stamped"). The verdict card's own   |
|                                  | inset (``verdictInset``), with no Reject…: every word |
|                                  | set with ``textContent``. An opened card stays open   |
|                                  | across a refresh, as a disclosure does                |
+----------------------------------+-------------------------------------------------------+
| The unseen count                 | The Reviews tile: the cards whose landing this        |
|                                  | browser has not opened, counted from the card ids the |
|                                  | view gives the tile (``unseen``). Opening a card      |
|                                  | marks it, in the browser's own storage (at most 500   |
|                                  | landings), and the count and its chip clear at once.  |
|                                  | No acknowledgement, nothing written on the Mac,       |
|                                  | nothing held; a browser without storage counts for    |
|                                  | the page's life only                                  |
+----------------------------------+-------------------------------------------------------+
| The window                       | Each project's ``oracle.reviews.days`` (14 by         |
|                                  | default). An empty section says "No landings in the   |
|                                  | last {days} days." with the longest window read       |
+----------------------------------+-------------------------------------------------------+
| A failed read                    | The reader raising: the section says "The reviews     |
|                                  | cannot be read: …" and the rest of the page draws.    |
|                                  | One project unreadable: a line naming it and why,     |
|                                  | above the other projects' cards. A verdict read that  |
|                                  | fails: a problem inset (``role=alert``) in the card,  |
|                                  | "Could not read the verdicts: …", and the next        |
|                                  | opening reads again                                   |
+----------------------------------+-------------------------------------------------------+

The labels join ``panel.WORDS``: "Reviews", "Recent reviews", "New",
"Commit {commit}", "Commit not recorded", "{n} verdicts", "{n} fail", "No
verdicts recorded", "No landings in the last {days} days.", "The reviews
cannot be read: {error}", "Read: {what}", "Reading…", "Could not read the
verdicts: {error}", "Judged by {agent} on {model}", "Judged by {agent}",
"Not stamped". Which landings this browser opened is kept under the storage
key ``invariant-oracle-reviews-seen``.

As built in ADR-043 increment 3
-------------------------------

The "Nothing here needs you" list, screen 12 and the Chain screen's Reviews
row (:need:`DEC_ADR_043_I3`), drawn from this page's tokens and components
and the approved mockup's boards 1 and 3. Where the build decided what the
design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| The standing verdict             | The last verdict on each rule in the session. A       |
|                                  | landing counts its rules judged and their standing    |
|                                  | pass, fail and n/a; a superseded verdict is marked    |
|                                  | and counted nowhere, and reads as judged again        |
|                                  | (increment 4 below)                                   |
+----------------------------------+-------------------------------------------------------+
| Why a landing is named           | ``ReviewReader`` gives ``why``, in order:             |
|                                  | overturned, fail, ruling. The chip is the first; the  |
|                                  | note is the ruling's sentence where there is one,     |
|                                  | else the first reason's                               |
+----------------------------------+-------------------------------------------------------+
| The user's ruling                | Read from the session's own records: an ``excepted``  |
|                                  | mechanical finding (exception), a ``spent`` or        |
|                                  | ``one_shot`` grant, a forced advance (override). The  |
|                                  | signed rulings' log is not read: it names no session  |
+----------------------------------+-------------------------------------------------------+
| An overturn's follow-up          | The project's queue entry whose brief begins with the |
|                                  | follow-up's title; named until the entry is ``done``  |
+----------------------------------+-------------------------------------------------------+
| The commit not kept              | ``COMMIT_KEPT_SINCE`` (2026-12-08) beside the reader; |
|                                  | before it, "Landed before 8 December 2026, when       |
|                                  | invariant began keeping the landed commit"; on or     |
|                                  | after it, "The landed commit could not be kept"       |
+----------------------------------+-------------------------------------------------------+
| The list                         | After Projects: "Nothing here needs you" over a quiet |
|                                  | list of 64 px rows with a chevron, each opening the   |
|                                  | screen it names (``opens``). Reviews while the        |
|                                  | reviews are read; Leftovers while there are any. No   |
|                                  | row, no list                                          |
+----------------------------------+-------------------------------------------------------+
| The Reviews row's line           | "<n> landings in <days> days · <k> worth a look"; the |
|                                  | second part absent at none; "No landings in the last  |
|                                  | <days> days." at none; "The reviews cannot be read:   |
|                                  | …" when the read fails                                |
+----------------------------------+-------------------------------------------------------+
| The screen's first lines         | "What the agents judged on work that has already      |
|                                  | landed. Nothing here waits for you, and you sign none |
|                                  | of it. If a judgement looks wrong, overturn it and    |
|                                  | the work reopens." The middle sentence, which board 3 |
|                                  | does not draw, is the user's ruling of 2026-12-11     |
|                                  | (guideline 6), and screen 12 above now says it        |
+----------------------------------+-------------------------------------------------------+
| Worth a look                     | Newest first; three cards, then "<n> more", which     |
|                                  | shows the rest in place                               |
+----------------------------------+-------------------------------------------------------+
| All clear's periods              | The Mac's local days: "Today", "Yesterday", "Earlier  |
|                                  | this week" (from Monday), "Last week", then "Week of  |
|                                  | <d Month>". A row's line: "<n> landings · every one a |
|                                  | pass", or "· <m> with no rule to judge". A row opens  |
|                                  | in place to its landings                              |
+----------------------------------+-------------------------------------------------------+
| A landing                        | A disclosure here; since increment 4 a card or a list |
|                                  | row opening the landing's own screen. Its commit, its |
|                                  | session's id and each rule's id stay under Technical  |
|                                  | details, which no line shows                          |
+----------------------------------+-------------------------------------------------------+
| A landing's title                | The user's ruling of 2026-12-11: the session's name   |
|                                  | without its id; with no name, its last pipeline's     |
|                                  | task, else "Unnamed session", as a session's card     |
|                                  | (``panel.session_title``, the one function both       |
|                                  | call); never the session's id                         |
+----------------------------------+-------------------------------------------------------+
| A rule's title                   | The user's ruling of 2026-12-11, bringing             |
|                                  | :need:`DEC_ADR_043_D8`'s last point forward:          |
|                                  | ``project_settings`` loads the project's ruleset      |
|                                  | (``core/guidelines.load``, its store's under          |
|                                  | ``records.guidelines: store``) with each read, and    |
|                                  | ``ReviewReader.verdicts`` gives each verdict          |
|                                  | ``title``, the rule's where the ruleset holds it,     |
|                                  | else its id (retired). No ruleset named: no failure,  |
|                                  | every title is the id. A named ruleset that does not  |
|                                  | load is the project's failed read, as its queue's is: |
|                                  | ``ruleset_error`` on the settings, an ``errors``      |
|                                  | entry with ``part`` ``ruleset``, and the screen's     |
|                                  | line "<project>: the rules' titles cannot be read, so |
|                                  | each rule goes by its id: <why>"; the last titles are |
|                                  | not kept. A verdict goes by its rule's title and      |
|                                  | "Pass", "Fail" or "Not applicable"; each rule's id is |
|                                  | a Technical line, "<title>: rule <id>"; Overturn…'s   |
|                                  | confirm asks                                          |
|                                  | "Overturn the verdict on <title>?"                    |
+----------------------------------+-------------------------------------------------------+
| The quiet card                   | Under All clear, while any: "<n> landings had no rule |
|                                  | to judge.", "<n> landed before 8 December 2026, when  |
|                                  | invariant began keeping the landed commit.", "<n>     |
|                                  | landed without their commit kept."                    |
+----------------------------------+-------------------------------------------------------+
| A failed read                    | The row's line and the screen say it; one project's,  |
|                                  | its queue's and its ruleset's included, is a line     |
|                                  | above the groups                                      |
+----------------------------------+-------------------------------------------------------+
| What went                        | The Recent reviews section, the Reviews tile and the  |
|                                  | strip's five-tile layout, the "New" chip, the         |
|                                  | browser's ``invariant-oracle-reviews-seen`` store and |
|                                  | the tiles' ``unseen``; the Leftovers card. No alert   |
|                                  | or push is sent for a landing or a verdict            |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: "Nothing here needs you", "Reviews"
(the screen and its row), the screen's sentence, "{n} landings in {days}
days", "{k} worth a look", "Worth a look · {k}", "All clear · {n}", "{n}
more", the periods, "{n} landings · every one a pass", "{m} with no rule to
judge", the three chips and their notes, the ruling's sentence and its
three parts, the quiet card's three sentences, "Landings are kept here for
{days} days.", "{n} rules judged", "judged again", "No rule applied to this
change", "Session {session}", the two commit sentences, the status words
"Pass", "Fail" and "Not applicable", and a rule id's Technical lines "Rule
{rule}" and "{title}: rule {rule}"; "Commit {commit}" now names the whole
commit, under Technical details, and Overturn…'s confirm names the rule by
its title. They left it: the Reviews tile's
"Reviews", "Recent reviews", "New", "Commit not recorded", "No verdicts
recorded", "{n} verdicts" and the Leftovers card's "N leftovers to tidy".
Built here of :need:`DEC_ADR_043_D8` (screen 13), by the user's ruling of
2026-12-11: each rule by its title, read by the ``Reviews`` port's reader,
and rule ids only under Technical details. Increment 4 built the rest ("As
built in ADR-043 increment 4" below).

Owed on a phone: the list, the Reviews screen with a named landing and a
period opened, and an overturn from it.

12 · Reviews (built, increment 3)
---------------------------------

Top to bottom: the back link; the kicker "Nothing here needs you"; the
title "Reviews"; the sentence "What the agents judged on work that has
already landed. Nothing here waits for you, and you sign none of it. If a
judgement looks wrong, overturn it and the work reopens." (its middle
sentence, which board 3 does not draw, is the user's ruling of 2026-12-11:
it says nothing is asked, so nothing follows doing nothing); the group **Worth a look · <k>** (heading in
``accent-problem``), one full card per named landing: the project and age,
the landing's title with a chevron, one chip in the problem tone saying why
("Landed with 1 fail", "Landed under your ruling", "You overturned 1
verdict") and one note line; past three, a row "<n> more"; the group **All
clear · <n>**, a list of 64 px rows, "Today", "Yesterday", "Earlier this
week", "Last week", then by week, each over "<n> landings · every one a
pass" and opening to that period's landings as list rows; a quiet card
saying how many counted landings had no rule to judge and how many landed
before the commit was kept, while there are any; a last line, "Landings
are kept here for <days> days." A group with nothing in it is not drawn;
with no landing at all the screen says "No landings in the last <days>
days."

.. ui:: Panel screen: Reviews
   :id: UI_PANEL_REVIEWS
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for what agents judged on landed work: the
   landings worth a look by name, the rest counted by day.
   ``oracle/panel`` words it from the ``Reviews`` port's read and
   ``oracle/webpage`` draws it (:need:`DEC_ADR_043_D5`,
   :need:`DEC_ADR_043_D6`, :need:`DEC_ADR_043_D7`).
