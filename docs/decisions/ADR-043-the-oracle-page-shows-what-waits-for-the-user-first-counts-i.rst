.. _adr-043:

ADR-043 — The oracle page shows what waits for the user first, counts information, and is held to design guidelines the user owns
=================================================================================================================================

.. dec:: The oracle page shows what waits for the user first, counts information, and is held to design guidelines the user owns
   :id: DEC_ADR_043
   :status: accepted
   :amends: DEC_ADR_009_D2, DEC_ADR_040_D8, DEC_ADR_037_D9, DEC_ADR_037_D15, DEC_ADR_037_D30, DEC_ADR_027_D34, DEC_ADR_027_D35, DEC_ADR_027_D42, DEC_ADR_029_D55, DEC_ADR_038_I2
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_REVIEWS, COMP_ORACLE_SIGNING, COMP_ORACLE_CHAINVIEW, COMP_CORE_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CMD_QUEUE, COMP_DOMAINS_QUEUE

   - **Status:** Accepted (2026-12-09, :ref:`ruling 10 <adr-043-ruling-10>`);
     increments 1 to 6 built (:need:`DEC_ADR_043_I1`,
     :need:`DEC_ADR_043_I2`, :need:`DEC_ADR_043_I3`,
     :need:`DEC_ADR_043_I4`, :need:`DEC_ADR_043_I5`,
     :need:`DEC_ADR_043_I6`). Rulings 1 to 11 are the user's, given on 2026-12-09 in
     session bbb56437 (queue entry Q296, IDEA_095): the ask, then two
     interview rounds, each answer picked from concrete options with the
     mockup open, then the record's acceptance and the rules' severity.
     Rulings 12 to 15 are the user's, given on 2026-12-15 in session
     cb5aa615 (queue entry Q302), answering increment 6's audit.
     Decisions marked *design reading* fill in what the rulings left open;
     the user may overrule any of them. Nothing is built by the session
     that writes this record: its six increments are queued, each a
     session of its own.
   - **Date:** 2026-12-09
   - **Backlog:** IDEA_095 (high, T2). It takes in BUG_171 and the first
     half of BUG_160 (a proposal card with no action), and supersedes
     IDEA_066 (:need:`DEC_ADR_043_D9`).
   - **Amends:** :need:`DEC_ADR_009_D2`: Needs you also holds a signing
     request and a proposal, each with its action, the strip loses the
     Reviews tile, and information gets its own section
     (:need:`DEC_ADR_043_D1`, :need:`DEC_ADR_043_D4`,
     :need:`DEC_ADR_043_D5`). :need:`DEC_ADR_040_D8`: the Recent reviews
     feed leaves the overview and the Chain screen for a Reviews screen
     that names only the exceptions, with no unseen count
     (:need:`DEC_ADR_043_D5`, :need:`DEC_ADR_043_D6`).
     :need:`DEC_ADR_037_D9`, :need:`DEC_ADR_037_D15` and
     :need:`DEC_ADR_037_D30`: a request's card is a Needs you card and has
     a screen of its own, and the passkey's rows move to a Settings screen
     (:need:`DEC_ADR_043_D4`). :need:`DEC_ADR_027_D42` and
     :need:`DEC_ADR_029_D55`: the Notifications row and the Phone rules
     row leave the overview for that Settings screen
     (:need:`DEC_ADR_043_D4`). :need:`DEC_ADR_027_D34`: a proposal's card
     offers three actions wherever it is drawn (:need:`DEC_ADR_043_D9`).
     :need:`DEC_ADR_027_D35`: the weekly usage over its cap is no card
     (:ref:`ruling 14 <adr-043-ruling-14>`). :need:`DEC_ADR_038_I2`: a
     session that reported it is stuck is one card, its own, under Needs
     you with Reply… (:ref:`ruling 12 <adr-043-ruling-12>`). The amendment
     notes on those decisions are written with this record.
   - **Related:** ADR-009 (the panel; its increment 7, IDEA_017's clean-up
     actions, stays its own), ADR-029 (talking to sessions, unchanged but
     for where its Phone rules row is drawn), ADR-037 (signed rulings),
     ADR-040 (oversight after the fact).

Context
-------

On 2026-12-09 the user signed an override on the oracle page and then said
that the page holds many rows for commits "not recorded" with some verdict,
which they can neither sign nor act on and do not understand: "they look
like spam". They asked that the guidelines governing the oracle's design be
revisited and the whole flow redesigned, with a mockup approved before any
build.

What the rows are, read that day through the feed's own reader
(``oracle/reviews.ReviewReader``) and the page's own view
(``oracle/panel.view``) over the four registered projects:

- The Recent reviews feed of :need:`DEC_ADR_040_D8` draws one card per
  landing of the last 14 days on the overview: 162 cards. The strip's
  Reviews tile counts the cards this browser has not opened, so it read
  162, beside "Need you 5".
- 145 of the cards read "Commit not recorded": they landed before
  2026-12-08, when ``session merge`` began stamping the landed commit
  (:need:`DEC_ADR_040_I3`). 26 read "No verdicts recorded".
- No card can be signed, and none is meant to be: a verdict needs no
  signature (ADR-037 ruling 15). The one action, Overturn…, sits inside an
  opened card, on a passing verdict. Nothing dismisses a card; the count
  falls only as cards are opened, one by one, in each browser.
- The Signatures section, with the request the user had come to sign, is
  drawn after the feed, under all 162 cards.
- Three "Proposed" cards had sat under Needs you for four days with no
  button (BUG_160, BUG_171).
- A card's "1 fail" counts every fail ever recorded in the session: 7 of
  the 11 fails shown had been re-judged as passes before the landing. The
  newest card's fail had landed under the override the user had just
  signed, and the card did not say so.
- 527 of the 1 576 verdicts read "Not stamped": their records carry no
  acting agent. That is a defect of the stamp, not of the page, and is
  filed on its own (BUG_193).

Why it happened. Nothing states what the page may put in front of the
user. The ruleset's only rules on the oracle are its two import
boundaries. :need:`DEC_ADR_009_D2` says the first screen answers "what
needs me" before "what exists", and :need:`DEC_ADR_009_D3` that the surface
speaks plain words, but those are decisions of one record, judged by
nobody. Seven later additions (the chain, web push, the Signatures section,
Approve…, Decline…, the feed, Overturn…) were each built "from this page's
tokens and components with no mockup round". Each was reasonable alone;
together they put a log above the one thing that waited for the user.

Rulings
-------

.. _adr-043-ruling-1:

**Ruling 1 — the direction** (the user, 2026-12-09, IDEA_095): revisit the
guidelines for the oracle's design, redesign the whole oracle flow with a
design the user approves as a mockup before any build, then plan the
increments as a decision record.

.. _adr-043-ruling-2:

**Ruling 2 — where reviews live** (round 1, question 1): one row and a
screen of its own. The first screen shows a single line under "Nothing here
needs you"; it opens a Reviews screen that names only the exceptions and
counts the rest by day. No tile, no alert. Not chosen: showing exceptions
only and nothing else on the page; keeping the feed on the first screen
folded to one line per day.

.. _adr-043-ruling-3:

**Ruling 3 — what is worth a look** (round 1, question 2, three of four
picked): a landing is named when it landed with a fail, when it landed
under a ruling the user signed, and when the user overturned one of its
verdicts. Not chosen: naming a landing for a verdict with no judge stamp,
which would name about a third of all landings; that gap is filed as a
defect instead.

.. _adr-043-ruling-4:

**Ruling 4 — the old rows** (round 1, question 3): count them and say why.
A landing made before the commit was kept, and a landing with no verdicts,
is counted in its day's row and says in plain words, when opened, why it
reads as it does. Not chosen: leaving such landings out; a chore that
backfills the commits from history.

.. _adr-043-ruling-5:

**Ruling 5 — where a signature is asked** (round 1, question 4): a card
under Needs you, first on the page, with Sign… and Decline… on it, opening
a screen that says what it does, who asks, and what happens if the user
signs, declines or does nothing. Registering a passkey moves to a Settings
screen. Not chosen: a tile and section of its own; the Signatures section
as built, moved up.

.. _adr-043-ruling-6:

**Ruling 6 — a proposal** (round 2, question 1): three actions on its
card: Add to queue…, Start now… and Dismiss…; more than three proposals
fold into one row. Not chosen: taking proposals off the page; IDEA_066's
accept, defer and send to the bottom of the backlog.

.. _adr-043-ruling-7:

**Ruling 7 — the guidelines** (round 2, question 2): all seven, as
written (:need:`DEC_ADR_043_D2`). Not chosen: the first six without the
mockup rule; a revised list.

.. _adr-043-ruling-8:

**Ruling 8 — where they are recorded** (round 2, question 3): as rules of
the ruleset, signed: a family of judgement rules the user owns, so the
guideline judge checks every change to the page against them, added by
this record's first increment through a request the user signs with their
passkey on the oracle page. Never a hand edit of the ruleset. Not chosen:
this record and the design document only; the record now and the rules
after the rebuild.

.. _adr-043-ruling-9:

**Ruling 9 — the mockup** (round 2, question 4): approved as the basis of
this record. It redraws five screens: Overview, A signature, Reviews, One
landing and Settings. Session detail, the confirm and result sheets,
Leftovers, Chain, New session, Conversation and Phone rules stay as
approved before, and the Chain screen's review cards move to the Reviews
screen. Not chosen: more screens redrawn first; changes to the five.

.. _adr-043-ruling-10:

**Ruling 10 — acceptance** (the user, 2026-12-09, answering the record as
written): accepted, with all six increments queued, to run on their own in
the record's order. Not chosen: queueing increments 1 to 3 only; leaving
the record proposed.

.. _adr-043-ruling-11:

**Ruling 11 — the rules hold the landing** (the user, 2026-12-09): each of
the seven rules is a blocker. A change that fails one cannot land; a fail
the session cannot fix comes to the user as a question, and an exception
needs the user's signature. Not chosen: warn only; a blocker for the first
three and a warning for the rest.

.. _adr-043-ruling-12:

**Ruling 12 — a session that says it is stuck** (the user, 2026-12-15,
session cb5aa615, increment 6's audit, option 1 of 3): a session that
reported it is stuck, blocked or needs the user is one card, under Needs
you, with Reply… and Details. It has no second card under Problems, so the
counts no longer count it twice. Where its window cannot take a message
from the page, the card says to answer it on the Mac. Not chosen: one card
with a sentence pointing to its conversation and no Reply…; both cards
kept, with a sentence added to the first.

.. _adr-043-ruling-13:

**Ruling 13 — a session whose docs are free** (the user, 2026-12-15,
option 1 of 2): the "Its docs are free, go on" card offers Reply…, which
opens its conversation with the keyboard ready, and says "Tell Claude to go
on." Not chosen: no button, only a sentence saying where to tell it.

.. _adr-043-ruling-14:

**Ruling 14 — the weekly usage over its cap** (the user, 2026-12-15, option
1 of 2): it is no card, since nobody waits on the user. Each held project's
line under Projects says why it is held; the notice sent when the hold
begins stays; the card for a reading that cannot be read stays, with Go
ahead…. Not chosen: keeping the card with a sentence pointing to Start… on
a project's Chain screen.

.. _adr-043-ruling-15:

**Ruling 15 — folding the groups** (the user, 2026-12-15): Problems,
Working and Idle each show three cards, then "<n> more", opening the rest in
place; the tiles count every card. Guideline 4, which the user signed as a
blocker (ruling 11), is applied over :need:`DEC_ADR_043_D1`'s "Working and
Idle are unchanged", and the user confirmed it. Needs you is not folded
beyond what already folds there (proposals, loops): what holds an agent is
a card with its action (guideline 2).

Decisions
---------

- :need:`D1 <DEC_ADR_043_D1>`: Rulings 1 and 2: everything the page shows is sorted by one question: does it wait for the user, is it broken, or is it information
- :need:`D2 <DEC_ADR_043_D2>`: Ruling 7: the seven guidelines of the oracle page, as the user accepted them
- :need:`D3 <DEC_ADR_043_D3>`: Rulings 8 and 11: the guidelines are blocker rules of the ruleset the user owns, added through a ruling the user signs, never by hand
- :need:`D4 <DEC_ADR_043_D4>`: Ruling 5: a signing request is a Needs you card with Sign… and Decline… on it and a screen of its own; the passkey's rows move to Settings
- :need:`D5 <DEC_ADR_043_D5>`: Ruling 2: reviews are information: one counted row on the overview and a Reviews screen, with no tile, no unseen count and no alert
- :need:`D6 <DEC_ADR_043_D6>`: Ruling 3: a landing is worth a look when it landed with a fail, under the user's ruling, or with a verdict the user overturned
- :need:`D7 <DEC_ADR_043_D7>`: Ruling 4: a landing with no kept commit or no verdicts is counted, and says why in plain words when opened
- :need:`D8 <DEC_ADR_043_D8>`: A landing's screen names the work and each rule by its title, shows what did not pass first, and keeps Overturn… where it is read
- :need:`D9 <DEC_ADR_043_D9>`: Ruling 6: a proposal's card offers Add to queue…, Start now… and Dismiss…, and more than three fold into one row
- :need:`D10 <DEC_ADR_043_D10>`: Ruling 9: the approved mockup is the design of record once its values are in the panel's design document; the other screens stay as approved
- :need:`I1 <DEC_ADR_043_I1>`: ADR-043 increment 1: guidelines add records the user's ruling that adds rules of the project's own, and adds the seven oracle rules
- :need:`I2 <DEC_ADR_043_I2>`: ADR-043 increment 2: a signing request is the first Needs you card, with its screen, and the passkey, alert and phone rule rows move to a Settings screen
- :need:`I3 <DEC_ADR_043_I3>`: ADR-043 increment 3: reviews leave the overview for one counted row and a Reviews screen that names only the landings worth a look
- :need:`I4 <DEC_ADR_043_I4>`: ADR-043 increment 4: a landing has a screen of its own, which says nothing is asked, shows what did not pass first with the ruling it landed under, and lists what passed by title with Overturn… in an opened row
- :need:`I5 <DEC_ADR_043_I5>`: ADR-043 increment 5: a proposal offers Add to queue…, Start now… and Dismiss…, the queue gains accept, and past three a project's proposals fold into one row
- :need:`I6 <DEC_ADR_043_I6>`: ADR-043 increment 6: every remaining row and screen says what is asked and where to act, in plain words, folded past three

.. toctree::
   :maxdepth: 1

   ADR-043/D1
   ADR-043/I1
   ADR-043/I4

.. invariant: allow-privacy

Visual reference: https://claude.ai/artifact/M4U9hKYow32Decpaeefhrw.

Increments
----------

Each is a session of its own, docs first, with scoped tests.

.. list-table::
   :header-rows: 1

   * - Increment
     - Builds
   * - 1
     - The seven guidelines as signed rules of the ruleset: the ruling
       command that adds them, the user's signature, the checklist and
       the instruction block rendered again (D2, D3).
   * - 2
     - A signing request as a Needs you card, its screen, and the
       Settings screen that takes the passkey, notification and phone
       rule rows (D1, D4).
   * - 3
     - Reviews off the overview: the "Nothing here needs you" list with
       its Reviews and Leftovers rows, the Reviews screen, Worth a look
       and All clear, the standing-fail count, the old rows' words; the
       tile, the chip and the seen store removed (D1, D5, D6, D7).
   * - 4
     - A landing's screen in plain words, with the ruling it landed
       under and Overturn… in an opened pass (D6, D8).
   * - 5
     - A proposal's three actions, the queue's accept verb, and folding
       (D9).
   * - 6
     - Every remaining kind of row and screen read against the seven
       guidelines, each finding fixed or put to the user: a Needs you or
       Problems card with nothing to press, a screen that does not say
       what is asked, a raw name on the surface (D2).

Increment 1 comes first by ruling 8. Increments 2 and 3 remove what the
user reported; 4 follows 3; 5 and 6 depend on nothing but the rules of
increment 1. All six are queued, in this order, by ruling 10.

Alternatives rejected
---------------------

- **Fix the feed's words only.** "Commit not recorded" is the smallest of
  what was wrong: a log of 162 cards above the Sign button stays a log
  above the Sign button, however it is worded.
- **An acknowledgement per landing, or "Mark all seen".** It would make a
  duty of what ruling 15 of ADR-037 said the user cannot be asked to
  check, and ADR-040 ruling 7 already chose no acknowledgement.
- **Shorten the window.** Fewer days, fewer cards, the same defect on a
  busy day: sixteen landings in one day is a screen and a half.
- **Guidelines in this record only.** The user chose rules a judge holds a
  change to (ruling 8); ADR-009's D2 and D3 were decisions of a record
  and did not hold.
