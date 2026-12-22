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

.. dec:: Rulings 1 and 2: everything the page shows is sorted by one question: does it wait for the user, is it broken, or is it information
   :id: DEC_ADR_043_D1
   :status: accepted
   :part_of: DEC_ADR_043
   :amends: DEC_ADR_009_D2
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the order of the first screen changes and its tiles go
   (:need:`DEC_ADR_045_D3`).

   .. mermaid::

      flowchart LR
          E[Something happens: a session, a landing, a request] --> Q1{Is someone waiting for the user?}
          Q1 -- yes --> N[Needs you: a card with the action on it]
          Q1 -- no --> Q2{Is something broken?}
          Q2 -- yes --> P[Problems: what broke, and the step that fixes it]
          Q2 -- no --> I[Information: one counted row, opening its own screen]
          N -. nothing to press .-> X[not a card here: a problem, or information]
          I -. only the exceptions are named .-> S[its screen counts the rest]

   - **Needs you** is what a person, an agent or a command waits on the
     user for: a permission prompt, a question, input, a finished session,
     a signing request (:need:`DEC_ADR_043_D4`), a proposal
     (:need:`DEC_ADR_043_D9`). Every card carries its action.
   - **Problems** is what is broken and will not mend itself, as
     :need:`DEC_ADR_009_D2` has it.
   - **Working** and **Idle** are unchanged. *Amended by*
     :ref:`ruling 15 <adr-043-ruling-15>` (2026-12-15): past three cards,
     each folds into "<n> more", as Problems does.
   - **Information** is everything else the page knows: the reviews and
     the leftovers. Each is one row of a quiet list headed "Nothing here
     needs you", after Projects, saying its count and its exceptions and
     opening its own screen. Information is never a card per item on the
     overview and never a strip tile of its own. The Leftovers tile stays,
     as the mockup the user approved in 2026-10 drew it, and its summary
     card becomes that list's Leftovers row (*design reading*).
   - **The strip** is four tiles again: Need you, Problems, Working,
     Leftovers. The Reviews tile and its unseen count go.
   - **Settings** is not content: the header carries a button that opens
     the Settings screen (:need:`DEC_ADR_043_D4`). "New session…" leaves
     the header for the head of the Projects section, where the approved
     mockup draws it; the sheet it opens is unchanged, and a project's row
     keeps its own pill (:need:`DEC_ADR_027_D36`) (*design reading*).
   - The order of the overview: the header, the strip, Needs you,
     Problems, Working, Idle, Projects, "Nothing here needs you".

.. dec:: Ruling 7: the seven guidelines of the oracle page, as the user accepted them
   :id: DEC_ADR_043_D2
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CORE_GUIDELINES

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): guidelines 3 and 4 get one exception, a project's line, whose
   exact words the user signs first (:need:`DEC_ADR_045_D4`, :ref:`ruling
   14 <adr-045-ruling-14>`).

   1. **Every row acts or explains.** A card under Needs you or Problems
      carries an action the user can take there, or one sentence saying
      where to act; otherwise it is not drawn.
   2. **What holds an agent comes first.** A signature, an answer or a
      permission someone is waiting on is a Needs you card at the top,
      with its action on it.
   3. **Information is counted, not listed.** It gets one row and its own
      screen, never a card per item, a strip tile or an alert.
   4. **Only exceptions are named.** A list of like items names the ones
      that differ and counts the rest; more than three like cards fold
      into one row.
   5. **Plain words.** No session id, commit hash, rule id or state name
      outside Technical details; a landing and a rule go by their titles.
   6. **Each screen says what is asked.** Its first lines say whether
      anything is asked of the user, and what happens if they do nothing.
   7. **A new surface gets a mockup first.** A new section, screen or kind
      of row is shown to the user as a mockup before it is built, unless
      an approved pattern already covers that kind of row.

   Guideline 5 restates :need:`DEC_ADR_009_D3` as something a judge can
   hold a change to; a command the user signs or runs is still shown as it
   is, in its own block (:need:`DEC_ADR_009_D6`), which is neither a card's
   words nor a title (*design reading*). Guideline 3 takes the Reviews
   tile and leaves the Leftovers tile, which both approved mockups draw
   (:need:`DEC_ADR_043_D1`, *design reading*). Guideline 7 ends the "no mockup
   round" by which the feed was built: what counts as an approved pattern
   is a kind of row the panel's design document already draws with the
   user's approval recorded.

.. dec:: Rulings 8 and 11: the guidelines are blocker rules of the ruleset the user owns, added through a ruling the user signs, never by hand
   :id: DEC_ADR_043_D3
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_CORE_GUIDELINES, COMP_CMD_GUIDELINES

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): ``guidelines amend`` puts a change of a rule's words to the
   user's signature (:need:`DEC_ADR_045_D4`).

   - **The rules.** A section ``oracle``, "Oracle page", and seven rules,
     ``oracle.every-row-acts-or-explains``,
     ``oracle.what-waits-comes-first``,
     ``oracle.information-is-counted``,
     ``oracle.only-exceptions-are-named``, ``oracle.plain-words``,
     ``oracle.screen-says-what-is-asked`` and
     ``oracle.new-surface-gets-a-mockup``, each with the statement of
     :need:`DEC_ADR_043_D2` and this record as its rationale. Each is
     ``owner: user``, a judgement rule with a citation as evidence, over
     the diff, in the design and review phases, applying to the modules
     that decide and draw the page (``oracle/panel``, ``oracle/webpage``,
     ``oracle/web``) and to the panel's design document; not applicable
     where a change touches none of what the page shows (*design
     reading*, the ids, the phases and the scope).
   - **Severity** (:ref:`ruling 11 <adr-043-ruling-11>`): ``blocker``,
     every one. A fail goes the way of every fail on a rule the user owns,
     to the user as a question (ADR-040 ruling 4), and an exception is the
     user's to sign. Their fix kind is ``design`` (*design reading*): a
     finding is mended in the design document first.
   - **How they get there.** The ruleset has no command that adds a rule
     of a project's own: ``except``, ``loosen`` and ``retire`` change what
     is there, ``adopt`` copies in the default set, and
     ``guidelines.user_rules_ruled`` asks nothing of an added rule. The user ruled that this addition is theirs to sign, so
     the increment that adds the rules adds them through a ruling command
     on the signing route of :need:`DEC_ADR_040_D4`: the plan shows the
     rules in full, the user signs it on the oracle page, and the rules
     are written carrying the signed record, as every signed ruling is
     (ADR-037 ruling 4). Whether that command is a new verb of the
     guidelines group or an existing one widened is that increment's
     design (*design reading*); what is fixed here is that no agent writes
     the rules without the user's verified signature, and that no file of
     the ruleset is edited by hand. Increment 1 settles it as a new verb,
     ``guidelines add`` (:need:`DEC_ADR_043_I1`).
   - **Rendered.** The checklist and the instruction file's block are
     rendered again in the same increment, as after every ruleset change.
   - **This repository only.** The oracle page is invariant's own code, so
     the rules join invariant's ruleset and not the default set a managed
     project adopts.

.. dec:: Ruling 5: a signing request is a Needs you card with Sign… and Decline… on it and a screen of its own; the passkey's rows move to Settings
   :id: DEC_ADR_043_D4
   :status: accepted
   :part_of: DEC_ADR_043
   :amends: DEC_ADR_037_D9, DEC_ADR_037_D15, DEC_ADR_037_D30, DEC_ADR_027_D42, DEC_ADR_029_D55
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_SIGNING

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the signature's screen and the settings are drawn in the new app
   (:need:`DEC_ADR_045_D16`, :need:`DEC_ADR_045_D8`).

   *Amended 2026-12-22 by* :need:`DEC_ADR_044_D8` (ADR-044 rulings 4 and 7,
   the user's; its increment 4, not built): the request's screen also shows
   the other ways to settle it, after its buttons, to a mockup the user
   approved, and a ruling's title and "What it does" come from the route's
   description.

   .. mermaid::

      flowchart LR
          A[An agent needs the user's ruling] --> B[A request is filed; the phone is notified; the session shows as waiting]
          B --> C[A card under Needs you]
          C --> S[The user signs with the passkey: the ruling is written, the session carries on]
          C --> D[The user declines, with a note: nothing is written, the agent reads the note]
          C --> T[24 hours pass: the request ends, the session stays under Needs you]

   - **The card.** An open request is a full card of the Needs you group,
     ahead of every other card of the group (*design reading*: an agent
     and often a chain are held by it): the project as the kicker with the
     request's age, a title in plain words for what is asked, the chip
     "Waiting for your signature", one note line saying what cannot go on
     without it, and the buttons "Sign…" and "Decline…". It counts in the
     Need you tile and in the document title.
   - **How the panel gets it** (*design reading*). Today ``oracle/web``
     sets ``view.signing`` beside the view the panel returns, so the panel
     never sees a request and can neither place nor count one. Increment
     2 has ``oracle/web`` hand ``panel.view`` the signing read
     (``SigningPage.view``), as it hands it the chain's and the reviews'
     reads; the panel words what it is handed and reads nothing itself. No
     module arrow is added and none the layering rules forbid is needed:
     ``web → signing`` and ``signing → panel`` (its words) are there, and
     ``panel`` imports no ``signing``, which would close a cycle. No
     abstraction is added either: ``SigningPage`` stays the page's Facade
     (``patterns.rst#gof.facade``, ADR-037).
   - **Its screen.** A tap on the card, or on either button where the
     browser must open the screen first, opens the request: "What it
     does" in plain words; "Who asks, and why", with the agent's own note;
     "What you sign", the lines the signature covers, in monospace, as the
     card of :need:`DEC_ADR_037_D9` shows them today; "Sign with your
     passkey" and "Decline…"; then what happens if the user signs,
     declines or does neither, with the time the request has left; then
     Technical details.
   - **The passkey's sheet stays the confirm**, and the tap's first deed
     is still the credential call (:need:`DEC_ADR_037_B175`): the card's
     and the screen's Sign act as the Signatures card's Sign does, with
     the challenge already in the view. Decline… keeps its note field and
     its route (:need:`DEC_ADR_037_D30`).
   - **The words** come from the panel's table: the plain title and the
     "What it does" sentence are worded per ruling command from the
     request's plan; a command the table does not know is titled "Sign a
     ruling" and shows its lines, never a raw command as a title
     (guideline 5).
   - **Settings.** A screen opened from the header: Signing (this
     device's passkey and who it signs as, Register…, a pending
     registration's Approve… or its terminal line), Notifications (the
     row of ADR-027 increment 4), Permissions (the Phone rules row) and
     Reviews (how long landings are kept). The overview loses its
     Signatures, Notifications (:need:`DEC_ADR_027_D42`) and Phone rules
     (:need:`DEC_ADR_029_D55`) blocks; nothing else about them changes,
     but that the Notifications row's line says a review never alerts
     (:need:`DEC_ADR_043_D5`).
   - **Where signing cannot be offered** (plain HTTP, a browser without
     passkeys): the card still shows, says why in its note, and offers
     Decline… (guideline 1). *Design reading*, and over plain HTTP it is
     new: today the view lists no request there and the decline route
     answers only over HTTPS (:need:`DEC_ADR_037_D9`,
     :need:`DEC_ADR_037_D30`). Increment 2 lists the open requests and
     takes a decline over plain HTTP too, behind the device token and from
     the page's own origin, as every action of the page is; a decline
     takes no passkey. Signing, registering and approving stay HTTPS-only.

.. dec:: Ruling 2: reviews are information: one counted row on the overview and a Reviews screen, with no tile, no unseen count and no alert
   :id: DEC_ADR_043_D5
   :status: accepted
   :part_of: DEC_ADR_043
   :amends: DEC_ADR_040_D8
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_REVIEWS

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the Reviews row becomes one of the counts under the lines; the
   screen behind it stays (:need:`DEC_ADR_045_D3`).

   .. mermaid::

      flowchart LR
          J[A judge records its verdicts; the engine checks each one] --> L[The work lands; nothing waits for the user]
          L --> R[It joins Reviews: information, on its own screen]
          R --> W[Worth a look: named on the Reviews screen]
          R --> C[All clear: counted in its day's row]
          W --> O[The user overturns a verdict: a follow-up goes first on the project's queue]
          C --> O

   - **The row.** "Reviews" over one line, "<n> landings in <days> days ·
     <k> worth a look" (the second part absent at none), in the "Nothing
     here needs you" list. It opens the Reviews screen.
   - **The screen.** The kicker "Nothing here needs you", the title
     "Reviews", and a sentence: what the agents judged on work that has
     already landed; the user signs none of it; a judgement that looks
     wrong can be overturned, and the work reopens. Then **Worth a look**
     (:need:`DEC_ADR_043_D6`), one card per named landing, the newest
     first, folding past three (guideline 4); then **All clear**, one row
     per day ("Today", "Yesterday", then by week), each saying how many
     landings it holds and opening to their list; then what the count
     includes (:need:`DEC_ADR_043_D7`) and how long landings are kept.
   - **What goes.** The overview's Recent reviews section, the Reviews
     tile, the "New" chip and the browser's store of opened landings
     (``invariant-oracle-reviews-seen``): nothing is "unseen", because
     nothing here is owed a look. The Chain screen's review cards go too;
     that screen gains one row, "Reviews", opening the Reviews screen
     (*design reading*: the Reviews screen says each landing's project, so
     one screen serves every project).
   - **No alert.** A landing and a verdict send no notification and no web
     push. An overturn's follow-up is queue work and alerts as queue work
     does.
   - **The read keeps its port.** The ``Reviews`` port, its window
     (``oracle.reviews.days``) and its failed reads stay as
     :need:`DEC_ADR_040_I3` built them, and ``oracle/web`` still hands the
     read to the panel; a read that fails is said on the row and on the
     screen. What the read carries of a landing grows by
     :need:`DEC_ADR_043_D6`'s and :need:`DEC_ADR_043_D8`'s (*design
     reading*).

.. dec:: Ruling 3: a landing is worth a look when it landed with a fail, under the user's ruling, or with a verdict the user overturned
   :id: DEC_ADR_043_D6
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_REVIEWS, COMP_ORACLE_PANEL

   - **Landed with a fail.** A rule's standing verdict at the landing, the
     last recorded on that rule in the session, is a fail. An earlier fail
     a later verdict superseded is history: it is neither counted in the
     landing's line nor a reason to name it, and it reads as "judged
     again" where the landing's verdicts are listed.
   - **Landed under the user's ruling.** An exception, an override or a
     grant the user gave let the landing through. The card says which and
     when ("Under the exception you signed earlier today"). Where the
     ruling is read from (the pipeline's landing evidence, the signed
     rulings' log) is the increment's design (*design reading*).
   - **Overturned by the user.** A landing stays named from the user's
     overturn until the follow-up it queued has landed.
   - **Not a reason.** A verdict with no judge stamp (ruling 3). The
     landing's screen says "Not stamped" under Technical details, and the
     missing stamp is a defect filed on its own.
   - **How the read learns them** (*design reading*). All three reach the
     page through the ``Reviews`` port, whose read of a landing grows by
     why it is named; ``oracle/web`` hands that read to the panel, which
     words it and reads nothing itself, so there is still no ``panel →
     reviews`` arrow. ``ReviewReader`` finds each in the project's own
     records: the standing verdict among the verdicts it already reads
     (the latest on a rule, as Overturn…'s offer takes it); the ruling
     where the increment's design finds it; the overturn in the follow-up
     :need:`DEC_ADR_040_I4` files for it, open until its work lands. Those
     records are ``core/``'s and ``domains/``'s, so every arrow the reader
     gains points inward and none reaches ``hosts/``. No port and no other
     abstraction is added: ``Reviews`` stays the Repository it is
     (``patterns.rst#enterprise.repository``), still composed by the CLI.
   - The card: the project and the age, the landing's title, one chip
     saying why it is named ("Landed with 1 fail", "Landed under your
     ruling", "You overturned 1 verdict"), and one note line.

.. dec:: Ruling 4: a landing with no kept commit or no verdicts is counted, and says why in plain words when opened
   :id: DEC_ADR_043_D7
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_REVIEWS

   - Such a landing is counted in its day's row as any other.
   - Opened, it says "Landed before 8 December 2026, when invariant began
     keeping the landed commit" in place of "Commit not recorded" (the
     date is the day :need:`DEC_ADR_040_I3` landed, worded from a constant
     beside the reader), and "No rule applied to this change" in place of
     "No verdicts recorded".
   - The Reviews screen says once, under All clear, how many of the
     counted landings are of each kind, while there are any.
   - A landing made on or after that day with no kept commit (the stamp
     could not be written, which costs a merge nothing,
     :need:`DEC_ADR_040_I3`) is not worded as an old one: its sentence is
     the increment's (*design reading*).
   - No commit is backfilled, and no landing is left out.

.. dec:: A landing's screen names the work and each rule by its title, shows what did not pass first, and keeps Overturn… where it is read
   :id: DEC_ADR_043_D8
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_REVIEWS

   *Design reading* within rulings 2 and 9 and guideline 5; the screen is
   the mockup's fourth.

   - **The title** is the landing's work in plain words, as a session's
     card titles it (the session's name without its id), never the raw
     session name. The kicker is the project and the landing's age; a line
     gives the count of rules judged. The commit's short form, which this
     line first carried beside the count, is under Technical details with the
     full commit: guideline 5 (:need:`DEC_ADR_043_I4`).
   - **Did not pass** first: one card per standing fail, with the rule's
     title, the judge's note, the cited lines in monospace, the ruling it
     landed under where there is one, and the sentence "A fail cannot be
     overturned: it already stands against the work."
   - **Passed** (and not applicable): a list of the rules by title. A row
     opens in place to the judge's note, the cited lines, who judged it,
     and the field "Disagree? Say why, for the session" with "Overturn…",
     which is :need:`DEC_ADR_040_D9`'s action unchanged: the same key, the
     same confirm sheet, the same command.
   - A sentence says what an overturn does. Rule ids, the session id and
     the full commit sit under Technical details.
   - A rule's title is read from the project's ruleset where the rule is
     still there, else its id is shown as its title (a retired rule). The
     ``Reviews`` port's reader reads it and the read carries it: the panel
     opens no ruleset. Built by increment 3, with rule ids only under
     Technical details, by the user's ruling of 2026-12-11
     (:need:`DEC_ADR_043_I3`); the rest of this screen is built by
     increment 4 (:need:`DEC_ADR_043_I4`).

.. dec:: Ruling 6: a proposal's card offers Add to queue…, Start now… and Dismiss…, and more than three fold into one row
   :id: DEC_ADR_043_D9
   :status: accepted
   :part_of: DEC_ADR_043
   :amends: DEC_ADR_027_D34
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CMD_QUEUE, COMP_DOMAINS_QUEUE

   - **Add to queue…** turns the proposal into an ordinary queued entry
     where it stands, which the chain runs in its turn. The queue has no
     such verb today; the increment adds one, a confirmed step as every
     queue action is (*design reading*). It is a verb of ``invariant
     queue`` over ``domains/queue``, and the page runs it as the step
     ``oracle/chainview`` derives for an offered action, as it runs a
     move or a remove: the oracle writes nothing itself, and no module
     arrow is new.
   - **Start now…** is the Start of :need:`DEC_ADR_027_D34`. Where it
     cannot be offered (the project's chain follows a start), the card
     does not draw it and says so in its note; the other two remain, so no
     proposal card is ever without an action (guideline 1).
   - **Dismiss…** takes the entry off the queue, as Remove… does on the
     Chain screen; a backlog item it came from stays open. As Remove…, it
     is not offered on an entry another queued entry waits on
     (:need:`DEC_ADR_027_D70`); Add to queue… is offered on every
     proposal, so the card still has an action (*design reading*).
   - **A proposal with no entry.** A proposal may be a backlog item no
     queue entry names (:need:`DEC_ADR_027_D34`'s ``--item``): it has no
     entry to turn or to take off. What its Add to queue… and Dismiss…
     run is the increment's design (*design reading*).
   - **Folding.** A project's first three proposals are cards; the rest
     are one row, "<n> more proposals from sessions", opening the
     project's Chain screen (guideline 4).
   - **The words.** The chip reads "Proposed by a session" and the note
     "Not on the queue. It runs only if you take it." The Chain screen's
     Proposed rows offer the same three.
   - invariant writes no proposal of its own (:need:`DEC_ADR_027_D78`);
     this is for the proposals that exist and any the user's own
     ``--propose`` makes. It closes BUG_171 and the first half of BUG_160,
     and supersedes IDEA_066, whose defer and send-to-backlog the user did
     not choose.

.. dec:: Ruling 9: the approved mockup is the design of record once its values are in the panel's design document; the other screens stay as approved
   :id: DEC_ADR_043_D10
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE

   *Amended 2026-12-23 by* :need:`DEC_ADR_045` (IDEA_097, accepted, not
   built): the line map becomes the design of record as its increments land
   (:need:`DEC_ADR_045_D3`, :need:`DEC_ADR_045_D17`).

   - **The mockup** is a private claude.ai design canvas of nine boards:
     today's page with the live numbers, the five proposed screens, and
     three workflow diagrams. The files it was drawn from do not outlive
     the session that made them, so
     :doc:`oracle-panel.rst </architecture/oracle-panel>`, "The redesign
     of record (ADR-043)", copies what the build needs; where the two
     disagree, that page wins. The mockup introduces no token and no
     component: every value is the panel's own.
   - **Unchanged**: Session detail, the confirm, destructive and result
     sheets, Leftovers, Chain (but for :need:`DEC_ADR_043_D5` and
     :need:`DEC_ADR_043_D9`), New session, Conversation and Phone rules;
     the transport, pairing, confirm-first actions and auto-refresh of
     ADR-008 and ADR-009. The terminal dashboard and ``oracle list`` show
     neither reviews nor signing requests and are not changed here.
   - **Plug-ins.** None added. The page's modules are host code, as
     :need:`DEC_ADR_040_D11` found for the same modules, and a change to
     them owes the ``empty`` removal run. Increment 1's ruling command
     and increment 5's queue verb are commands of the map's ``guidelines``
     and ``queue`` plug-ins, whose groups still sit in the composition
     root (ADR-033 ruling 25): where each increment puts its command, and
     so which removal runs it owes, is that increment's design (*design
     reading*).
   - **Host-neutral.** Nothing here names a host: the page's words are the
     panel's, and what a host stamps or signs reaches it as data.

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

As built
--------

.. dec:: ADR-043 increment 1: guidelines add records the user's ruling that adds rules of the project's own, and adds the seven oracle rules
   :id: DEC_ADR_043_I1
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_CORE_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_CMD_GUIDELINES

   Designed before the code, as :need:`DEC_ADR_043_D3` leaves the
   command's shape to this increment. Each point is a *design reading* the
   user may overrule; the user sees the rules in full in the plan they sign.

   - **A new verb.** ``invariant guidelines add <file> (--by <who> | --to
     <signer>) --reason <why> [--dry-run]``. No existing verb is widened:
     ``except``, ``loosen`` and ``retire`` change a rule that is there, and
     ``adopt`` copies the default set with its origins and standings, none
     of which a project's own rule has. ``add`` reads a YAML file in the
     ruleset's own shape, ``rules`` and optionally ``sections``, and
     appends each new section to the ruleset's ``sections`` and each rule
     to its ``rules``, every rule given ``ruled: {by, date: today,
     reason}`` (and ``signed``, when signed) as its last key. The file's
     lines are copied as written; every other byte of the ruleset is kept,
     the result must read back as exactly the ruleset plus the additions,
     and it must validate against the rule registry, as every ruling edit
     (:need:`DEC_ADR_032_I2`).
   - **Why a file.** The plan the user signs carries the text written in
     full (the entry, the lines shown), so the signature covers exactly
     what lands; the file's own path is in no part of the plan, since it
     names nothing of the project and the record is committed. The same
     file over the same ruleset on the same day is the same plan and so
     the same digest: a run after a timeout finds its request again.
   - **Confirmed as every ruling is.** Through ``_write_ruling_edit`` and
     ``_confirmed``, unchanged: at a terminal with ``--by``, asking "Add
     these rules? [y/N]"; with no terminal or under ``--json``, signed on
     the oracle page through ``--to`` (:need:`DEC_ADR_040_D4`), waited for,
     verified, logged, and only then written. ``--json`` prints ``{file,
     entry, written, signed}``. ``--dry-run`` prints the plan anywhere,
     files no request and writes nothing.
   - **Refused, exit 2, nothing written**, each naming its fix: no ruleset,
     or one that does not load; a file that cannot be read, is not a YAML
     mapping, holds a key other than ``sections`` and ``rules``, or names
     no rule; an item with no id, or an id twice in the file; a rule id the
     ruleset holds (declared, paused or derived from a map) or retired; a
     section id it holds; a rule carrying ``ruled``, ``origin`` or
     ``exceptions`` (the ruling writes the first, a default's copy carries
     the second, a later ruling adds the third); a ``sections`` or
     ``rules`` list written inline; and a result that does not validate.
   - **At the landing.** Each added rule's ``ruled`` names the one signed
     record, so ``guidelines.user_rules_ruled`` re-verifies each as it
     re-verifies every signed ruling a change adds (:need:`DEC_ADR_037_I2`):
     the record in the log once, its signature, and the plan's entry
     holding that ``ruled``. The gate still asks nothing of a rule added
     without a ruling; what holds these seven is the signed ruling they
     carry, and ``config.rulings_by_user`` refusing an agent's edit that
     writes a ``ruled``.
   - **The seven rules.** The section ``oracle``, "Oracle page", and the
     seven ids of :need:`DEC_ADR_043_D3`. Each rule's title is
     :need:`DEC_ADR_043_D2`'s bold words without their full stop, and its
     statement is D2's sentences as written. ``severity: blocker``,
     ``owner: user``, ``phases: [design, review]``, ``fix: design``;
     ``applies_to``: ``src/invariant/oracle/panel.py``,
     ``src/invariant/oracle/webpage.py``, ``src/invariant/oracle/web.py``
     and ``docs/architecture/oracle-panel.rst``; a judgement check with
     ``evidence: citation`` and ``scope: diff``; the rationale names
     rulings 7, 8 and 11; the links are :need:`DEC_ADR_043_D2`,
     :need:`DEC_ADR_043_D3` and the panel's design document.
   - **Not applicable.** No submitted N/A answers an ``owner: user`` rule;
     only the engine's mechanical conditions do (P5, :need:`DEC_ADR_032_I2`).
     So D3's "touches none of what the page shows" is the ``applies_to``
     scope, the modules that decide and draw the page and its design
     document, together with the mechanical ``no_executable_change``: a
     change to them that alters no executable text. A change within that
     scope that alters nothing shown is a pass whose citation says so, and
     a change to the design document is always judged (no adapter reduces
     rST to executable text).
   - **Sequencing.** The oracle shows any ruling's request as it was filed
     (``SigningPage.view``: the command, the lines shown, the question) and
     verifies a signature against the request's own challenge, so it shows
     and signs a request this verb files before the verb reaches the main
     checkout. The write is the verb's own, run from the session's worktree
     with that worktree's source, after the signature verifies. The rules,
     their log line and the render then land with the command, in the
     session's one landing.
   - **Plug-in.** None added: ``add`` is a verb of the ``guidelines``
     group, whose code still sits in ``cli/main.py``, host and the
     composition root (ADR-033 ruling 25), as ``guidelines signer`` does
     (:need:`DEC_ADR_037_D10`). The change owes the ``empty`` removal run.
   - **Owners and arrows.** ``core/guidelines.add_rules`` makes the text
     edit (pure, reusing the chunk copy of ``merge_defaults``);
     ``domains/guidelines.plan_add`` plans it, refusing and validating, and
     returns the ``RulingEdit`` every ruling returns; ``cli/main`` reads
     the file and composes. No arrow is added.
   - **Patterns.** No new abstraction: a function over text and a planner
     returning an existing value object, so no catalogue pattern applies.

.. dec:: ADR-043 increment 2: a signing request is the first Needs you card, with its screen, and the passkey, alert and phone rule rows move to a Settings screen
   :id: DEC_ADR_043_I2
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_SIGNING

   Designed before the code, within :need:`DEC_ADR_043_D1` and
   :need:`DEC_ADR_043_D4` and the screens "11 · A signature" and "14 ·
   Settings" of :doc:`oracle-panel.rst </architecture/oracle-panel>`. Each
   point is a *design reading* the user may overrule.

   - **The hand-off.** ``oracle/web`` reads ``SigningPage.view`` and hands
     it to ``panel.view`` as ``signing``, beside the chain's and the
     reviews' reads, and no longer sets ``view.signing`` itself. The panel
     words the read and returns it as ``view.signing``, each request
     carrying its screen's words, and places one card per open request in
     Needs you. It reads nothing itself and imports no ``signing``.
   - **The card.** One per open request not yet signed, ranked ahead of
     every other card of the group, the oldest request first, and counted
     in the Need you tile and the document title. The kicker is the project's name, the last part of the
     identity the plan carries (the whole identity is under Technical
     details), with the request's age. The title comes from the panel's
     table of ruling commands, one entry per command that files a request
     (``guidelines except``, ``loosen``, ``retire``, ``add``, ``adopt``,
     ``plugins essential``, ``plugins approve``, ``override``, ``queue
     add``, ``queue model``, ``session next``), each a title and a "What it
     does" sentence; any other command is "Sign a ruling" with a sentence
     that sends the reader to the lines it shows. The note line says what
     cannot go on: the agent waits and nothing is written until the user
     answers. A request signed but not yet written by its command is no
     card at all: nothing is asked of the user any more, so a card for it
     would carry no action and no place to act (guideline 1). It is not
     placed in Needs you and not counted in the tile or the title, so a
     command that dies after the signature leaves no card behind until the
     request expires. It stays in ``view.signing``, so its screen, when
     open, still draws and says it is signed (amended after the guideline
     review of the build).
   - **Its buttons.** "Sign…" is the Signatures card's Sign, unchanged: the
     challenge is in the view and the tap's first deed is
     ``navigator.credentials.get`` (:need:`DEC_ADR_037_B175`). "Decline…"
     opens the request's screen with its note field already open: the
     field and its "Decline" pill live on the screen, so the card stays
     one card high. A tap anywhere else on the card opens the screen.
   - **Where signing cannot be offered.** Over plain HTTP the read lists
     each open request without its challenge, its keys or its RP id, which
     nothing there can use, and names no signer and no pending
     registration; the card's note is "Signing needs the page over HTTPS."
     and it offers Decline… alone. A browser without passkeys over HTTPS
     shows "This browser cannot use passkeys." in the note, from what only
     the browser knows, and Decline… alone. ``POST /api/signing/decline``
     is taken over plain HTTP, behind the device token and from the page's
     own origin; register, sign and approve still answer 409 there.
   - **The screen's first line.** Under the chip, one line says what is
     asked and what follows doing nothing (guideline 6), so a reader who
     stops there knows both: for an open request "The agent that asked is
     waiting. Nothing is written until you answer, and the request ends in
     <time> if you do not."; for a signed one "Signed. The command writes
     it now.", which asks nothing. Board 2 of the approved mockup does not
     draw this line: it is a design reading made to meet guideline 6,
     added after the guideline review of the build, and the user may
     overrule it.
   - **The screen.** As "11 · A signature": "Who asks, and why" says "An
     agent working in <project> asks you to sign this as <who>, and waits
     for your answer.", and its note line is the reason the plan carries
     (``--reason``), else the command's own question. The three sentences
     of the quiet card say what follows each answer, the last with the time
     the request has left. Technical details holds the command, the
     request's id and the project's identity. A request that leaves the
     read (signed and written, declined, expired) takes its screen with
     it, back to the overview, as a gone session's detail does.
   - **Settings.** A 44 px icon button in the header, before Refresh,
     opens it. Its first lines say that nothing on it waits for the user
     (guideline 6). Signing holds the passkey row, the name field with
     Register… and each pending registration's row with Approve… or its
     terminal line, as the Signatures section drew them; Notifications the
     "Alerts on this device" row, whose on and off lines now end "never for
     a review"; Permissions the Phone rules row, drawn while phones added
     any rule, as on the overview before; Reviews one row, "Kept for <days>
     days", whose line names ``oracle.reviews.days`` as the key each
     project sets it with, drawn while the reviews are read. A labelled
     list with nothing in it is not drawn.
   - **New session… moves** to the head of the Projects section, as a pill,
     opening the sheet with the first project chosen. The header change
     needs it: the approved mockup draws two icon buttons there, and a
     header of three controls is one nobody approved (guideline 7).
   - **Not changed here.** The Reviews tile and the Recent reviews feed
     stay until increment 3; the Leftovers card, the proposals and the
     terminal dashboard are not touched.
   - **Words.** ``panel.WORDS`` gains the screen's and the card's fixed
     strings ("Waiting for your signature", "Sign with your passkey",
     "What it does", "Who asks, and why", "What you sign", "Sign a ruling",
     "Settings" and the rest the two screens show) and loses "Signatures"
     and "Signed by {who}", which nothing shows any more.
   - **Owners and arrows.** ``oracle/panel`` owns every word and the card's
     place; ``oracle/webpage`` draws the card and the two screens;
     ``oracle/web`` hands the read and widens the decline route;
     ``oracle/signing`` lists a request over plain HTTP. No module arrow is
     added or removed.
   - **Patterns.** No new abstraction: ``SigningPage`` stays the page's
     Facade (``patterns.rst#gof.facade``), and the commands' table is a data
     entry per command, as the steps' table is.
   - **Plug-in.** None added: the page's modules are host code
     (:need:`DEC_ADR_043_D10`). The change owes the ``empty`` removal run.
   - **Residue.** Owed on a phone: signing a request and declining one from
     its Needs you card and its screen, with Face ID, over HTTPS; and a
     decline over plain HTTP.

.. dec:: ADR-043 increment 3: reviews leave the overview for one counted row and a Reviews screen that names only the landings worth a look
   :id: DEC_ADR_043_I3
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_REVIEWS, COMP_ORACLE_REVIEWACTIONS

   Designed before the code, within :need:`DEC_ADR_043_D1`,
   :need:`DEC_ADR_043_D5`, :need:`DEC_ADR_043_D6` and
   :need:`DEC_ADR_043_D7`, item 6 of "Overview, redrawn", screen "12 ·
   Reviews" and "8 · Chain, changed" of :doc:`oracle-panel.rst
   </architecture/oracle-panel>`, and boards 1 and 3 of the approved mockup.
   Each point is a *design reading* the user may overrule, but for the
   three the user ruled on 2026-12-11, answering the guideline judge's fail
   on ``oracle.plain-words`` (a verdict's head named its rule by id, and a
   landing with no name was titled by its session's id): the screen's
   middle sentence stays, a rule goes by its title, read as
   :need:`DEC_ADR_043_D8`'s last point says, brought forward from increment
   4, and a landing with no name is titled as a session's card is. No
   exception was signed.

   - **The standing verdict.** ``ReviewReader`` marks each verdict of a
     landing ``superseded`` when a later verdict on the same rule was
     recorded in the session, and counts a landing by its standing verdicts
     only, the last on each rule: ``counts`` is ``pass``, ``fail`` and
     ``na`` over the rules judged, and ``total`` is how many rules were
     judged. A superseded fail is neither counted nor a reason to name the
     landing; where the landing lists its verdicts it reads as judged again
     (on the rule's standing verdict since increment 4,
     :need:`DEC_ADR_043_I4`).
   - **Where the user's ruling is read from.** The session's own records,
     read through the inert store already opened for the landing: an
     *exception* is a finding of ``guidelines.mechanical_clean`` recorded
     ``excepted`` in the pipeline's landing record
     (``evidence["guidelines_landings"]``); a *grant* (``invariant
     override <rule>``) is a grant that record marks ``spent``, or one the
     session spent (``overrides`` carrying ``one_shot``); an *override* is
     a forced advance, recorded in the pipeline's or the session's
     ``overrides`` with the gates it passed (``gates`` not empty, or
     ``structural``), or a landing record marked ``forced``. A forced
     advance is the user's (ADR-037: an agent never forces a gate). Not
     read: the signed rulings' log, whose records name no session, so a
     ruling could be tied to a landing only by its time, and two sessions
     of one project would share it. So an exception to a judgement rule,
     which leaves its rule unowed and writes nothing at the landing, is not
     seen; the landing's other reasons still name it.
   - **When.** The landing records carry no clock time for a ruling (ADR-012
     DN-7), so the card's when is the landing's age in its kicker, and its
     note says which ruling: "It landed under your ruling: an exception to
     a rule", "an exception for this session" (a grant, worded as its
     signing card words ``override``) or "a step you forced past a check",
     joined by "and" where there are several.
   - **Overturned by the user.** The follow-up an overturn after the
     landing files is found in the project's queue (``core/queue``): an
     entry whose brief begins with the title ``core/verdicts.followup_title``
     gives that landing's rule, commit and session, the one function that
     wrote it. The landing is named while such an entry is not ``done``; its
     follow-up has landed once it is. An entry taken off the queue names
     nothing. The queue's path is found with the state root, once a minute;
     a queue that cannot be read is said on the screen as a project's
     failed read, and its landings are still listed. An overturn before the
     merge needs nothing more: the user's fail is a verdict, so it either
     stands (a fail) or a later verdict superseded it (the rework landed).
   - **Why a landing is named.** The read gives each landing ``why``, in
     this order: ``overturned`` (with how many), ``fail`` (how many
     standing fails), ``ruling`` (which). An empty ``why`` is all clear.
     The panel words it and decides nothing: the chip is the first reason
     ("You overturned 1 verdict", "Landed with 1 fail", "Landed under your
     ruling"), and the note line is the ruling sentence where there is a
     ruling, else the first reason's sentence. A verdict with no judge
     stamp is not a reason (ruling 3).
   - **The commit not kept** (:need:`DEC_ADR_043_D7`). ``oracle/reviews``
     holds ``COMMIT_KEPT_SINCE``, 2026-12-08, the day
     :need:`DEC_ADR_040_I3` began stamping the landed commit; the read
     carries it as ``kept_since`` and each landing with no commit as
     ``no_commit``, ``before`` (landed before that day) or ``after``.
     Opened, a landing's line says "Landed before 8 December 2026, when
     invariant began keeping the landed commit", or for ``after`` "The
     landed commit could not be kept", in place of "Commit not recorded",
     and "No rule applied to this change" in place of "No verdicts
     recorded". The quiet card under All clear counts each kind across
     every landing in the window, while there are any.
   - **The list.** "Nothing here needs you", after Projects, holds the
     Reviews row while the reviews are read and the Leftovers row while
     there are leftovers, each a 64 px row with a chevron opening its
     screen, drawn from what the row carries (``opens``), never its id.
     The Reviews row's line is "<n> landings in <days> days · <k> worth a
     look", the second part absent at none; "No landings in the last
     <days> days." when there are none; the failed read's sentence when
     the read fails. The Leftovers row is "Leftovers" over the leftovers
     card's line; that card and its "N leftovers to tidy" title go. A list
     with no row is not drawn.
   - **The Reviews screen.** The back link; the kicker "Nothing here needs
     you"; the title "Reviews"; the sentence "What the agents judged on
     work that has already landed. Nothing here waits for you, and you
     sign none of it. If a judgement looks wrong, overturn it and the work
     reopens." (guideline 6: its middle sentence, which board 3 does not
     draw, says nothing is asked and so nothing follows doing nothing; the
     user's ruling of 2026-12-11 keeps it, and screen 12 of the redesign of
     record now says it too);
     each project's failed read; **Worth a look · <k>**, the named
     landings newest first, three cards then a row "<n> more" that shows
     the rest; **All clear · <n>**, one 64 px row per period, newest first:
     "Today", "Yesterday", "Earlier this week" (the week starts on
     Monday), "Last week", then "Week of <d Month>", each over "<n>
     landings · every one a pass", or "· <m> with no rule to judge" where
     some had no verdict; the quiet card; "Landings are kept here for
     <days> days."; and, with no landing at all, "No landings in the last
     <days> days." in place of the groups. Days and weeks are the Mac's
     local calendar.
   - **A landing.** A period row opens in place to its landings. This
     increment drew a Worth a look card, and each landing of an opened
     period, as a disclosure holding the landing's verdicts; increment 4
     replaced it with the landing's own screen, which both open
     (:need:`DEC_ADR_043_I4`). What stands of it: the commit, the session's
     id and each rule's id show under Technical details alone (guideline 5),
     and :need:`DEC_ADR_043_D7`'s words stand where no commit was kept.
   - **A landing's title** (the user's ruling of 2026-12-11). The session's
     name without its id, as a session's card titles it; where the session
     has no name, the task of its last pipeline that names one, else
     "Unnamed session": the fallback a session card's title takes, through
     the one function both call (``panel.session_title``). Never the
     session's id. The read carries ``name`` (``None`` for a session with
     none, where it carried the id before) and ``task``.
   - **A rule's title** (the user's ruling of 2026-12-11, bringing
     :need:`DEC_ADR_043_D8`'s last point forward from increment 4).
     ``project_settings`` reads each rule's title from the project's
     ruleset, once a minute with the state root: the ruleset
     ``guidelines.ruleset`` names, in the project's tree, or its store's
     where ``records.guidelines`` is ``store`` (``core/rules``'
     ``guidelines_in_store``), loaded by ``core/guidelines.load`` against
     the engine's rule ids (``core/rules.all_rules``), its active and
     paused rules both. ``ReviewReader.verdicts`` gives each verdict
     ``title``: the rule's title where the ruleset still holds the rule,
     else its id (a retired rule). A project that names no ruleset
     (``guidelines.ruleset`` unset) is no failure: with no ruleset it has
     no judgement rule, so it records no verdict to title, and one recorded
     before it dropped its ruleset goes by its id, as a retired rule's does.
     A ruleset that is named but cannot be read or does not validate is the
     project's failed read, as its queue's is (the re-judge's fail on
     ``oracle.plain-words``, 2026-12-11: the id must not show with nothing
     to say why): ``ProjectSettings`` carries the load's refusal as
     ``ruleset_error``, the read gives it in ``errors`` with ``part``
     ``ruleset`` while the project has a landing, and the Reviews screen
     says "<project>: the rules' titles cannot be read, so each rule goes
     by its id: <why>" above the groups; every rule then goes by its id and
     the landings are still listed. The titles that loaded last are not
     kept over a failure (*design reading*): an id shows as a title only
     while the screen says why. The panel opens no ruleset. A verdict goes by
     "<rule title>" and "Pass", "Fail" or "Not applicable" (one head here,
     the title and state of a card or row since increment 4); each rule's id
     moves under the landing's Technical details, "<title>: rule <id>" ("Rule <id>" where the title is the id);
     Overturn…'s confirm asks "Overturn the verdict on <title>?", the title
     ``oracle/reviewactions.derive`` reads with the verdict, and the
     command it shows still names the id. Built of :need:`DEC_ADR_043_D8`
     by this increment: its last point (the title's read) and rule ids only
     under Technical details; increment 4 built the rest, the landing's
     own screen with Did not pass and Passed (:need:`DEC_ADR_043_I4`).
   - **The Chain screen.** Its review cards give way to the Reviews row,
     with the same line, opening the Reviews screen, while the reviews are
     read.
   - **What goes.** The Recent reviews section, the Reviews tile (the strip
     is four tiles), the "New" chip, the browser's store
     ``invariant-oracle-reviews-seen`` and the strip's count of unopened
     cards (``unseen``). No alert or web push is sent for a landing or a
     verdict; none was before, and none is added.
   - **Words.** ``panel.WORDS`` gains the list's, the row's, the screen's,
     the chips', the notes' and the quiet card's strings, "judged again",
     "{n} rules judged", "No rule applied to this change", the two
     commit sentences, the three status words ("Pass", "Fail", "Not
     applicable"), a rule id's two Technical lines and the sentence for a
     ruleset that cannot be read; it loses "Reviews" as a tile, "Recent reviews",
     "New", "Commit not recorded", "No verdicts recorded" and "{n}
     verdicts".
   - **Owners and arrows.** ``oracle/reviews`` finds why a landing is named
     and its standing; ``oracle/panel`` words the row, the list and the
     screen; ``oracle/webpage`` draws them; ``oracle/web`` hands the read as
     before. ``oracle/reviews`` gains ``reviews → core/queue``
     (``queue_path``, ``read_queue``, read only) and ``reviews →
     domains/pipeline`` (``LANDINGS_KEY``, where the landing records are
     kept), both inward; it already reads ``core/verdicts``. By the user's
     ruling of 2026-12-11 it also gains ``reviews → core/guidelines``
     (``load``: each rule's title) and ``reviews → core/rules``
     (``all_rules``, ``guidelines_in_store``: the rule ids a ruleset is
     validated against, and which tree holds it), both inward and read only.
     ``oracle/reviewactions`` adds the verdict's title to ``derive``'s facts,
     with no new arrow. No arrow reaches ``hosts/``, and the panel still
     imports no ``reviews``.
   - **Patterns.** No new abstraction: ``Reviews`` stays the Repository it
     is (``patterns.rst#enterprise.repository``), its read grown by fields.
   - **Plug-in.** None added: the page's modules are host code
     (:need:`DEC_ADR_043_D10`). The change owes the ``empty`` removal run.
   - **Residue.** Owed on a phone: the overview's list, the Reviews screen
     with a named landing and a period opened, and an overturn from it.

.. dec:: ADR-043 increment 4: a landing has a screen of its own, which says nothing is asked, shows what did not pass first with the ruling it landed under, and lists what passed by title with Overturn… in an opened row
   :id: DEC_ADR_043_I4
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_REVIEWS

   Designed before the code, within :need:`DEC_ADR_043_D6`,
   :need:`DEC_ADR_043_D7` and :need:`DEC_ADR_043_D8`, screen "13 · One
   landing" of :doc:`oracle-panel.rst </architecture/oracle-panel>`, and board
   4 of the approved mockup. It replaces the disclosure increment 3 drew a
   landing as (:need:`DEC_ADR_043_I3`). Each point is a *design reading* the
   user may overrule.

   - **Two ways in, one way back.** A Worth a look card is one button: the
     project and age, the title with a chevron, its chip and its note. A
     landing of an opened period is a 64 px list row, as screen 12 has it:
     its title over "<project> · landed <age> ago · <n> rules judged" ("No
     rule applied to this change" with none). Either opens the landing's
     screen, whose back link is "Reviews". Going back to Reviews restores
     where the user was: the opened periods, "<n> more" already unfolded
     and the scroll position, as the overview's return does.
   - **What is asked** (guideline 6). Board 4 does not say it, so the header
     adds one line after the count: "Nothing is asked of you here. The work
     has landed, and nothing changes if you do nothing." Increments 2 and 3
     added theirs the same way.
   - **No commit on the surface** (guideline 5). Board 4's line reads "9
     rules judged · commit d3ac538", and :need:`DEC_ADR_043_D8` copied it.
     The user's own blocker rule (``oracle.plain-words``: "No session id,
     commit hash, rule id or state name outside Technical details") says
     otherwise, and increment 3 already took the commit off a landing's line
     for it. So the line is "9 rules judged", and the whole commit is under
     Technical details.
   - **The header.** The kicker "<project> · landed <age> ago" ("landed just
     now" under a minute), the title, the chips "<k> fail" (problem tone),
     "<n> pass" and "<m> not applicable" (idle tone), each drawn only when it
     counts something, so the chips add up to the rules judged; then the
     line, after :need:`DEC_ADR_043_D7`'s words where no commit was kept, or
     "No rule applied to this change" with no verdict.
   - **The ruling it landed under.** "The work landed under your ruling: an
     exception to a rule." (increment 3's three wordings), in the needs
     accent, on each Did not pass card. Board 4 words it as the exception
     the user signed, with the day and the hour, which claims two things the
     records do not hold: a ruling has no clock time there, and it is read
     per landing, tied to no rule. The
     sentence names the work, so it is true on any rule's card. With no
     standing fail there is no such card, and the header carries the
     sentence, so a landing named for its ruling always says which. The
     header also says "You overturned 1 verdict. Its follow-up is on the
     queue and has not landed yet." while that names it.
   - **Did not pass.** One card per rule whose standing verdict is a fail,
     in the order recorded: the title, the chip "Fail", the judge's note,
     the cited lines in an inset, the ruling's sentence, "A fail cannot be
     overturned: it already stands against the work." Past three, the rest
     fold into "<n> more", which shows them in place, by the same code as
     Worth a look (guideline 4). "Overturned by the user" stands on a fail
     that is the user's own.
   - **Passed.** The rules whose standing verdict is a pass, then those not
     applicable: "Passed · <n>", "Passed · <n>, not applicable · <m>", or
     "Not applicable · <m>". 56 px rows by title, "Pass" in the ``live``
     green or "Not applicable" in ``text-secondary``, and a chevron. A row
     opens in place to a card: the judge's note, the cited lines, "Judged by
     <agent>", and where the read offers it (ADR-040 D9, unchanged) the
     field "Disagree? Say why, for the session" and "Overturn…" at once, with
     no pill to open the field first. An opened row stays open across a
     refresh.
   - **Judged again** (:need:`DEC_ADR_043_D6`). Board 4 draws no superseded
     verdict. It gets no row or card of its own: it stands on no count, and a
     rule would appear twice. The rule's standing card or opened row ends
     with "An earlier verdict, judged again since: Fail. <its note>", one
     line each, and its cited lines are under Technical details.
   - **Why it does not apply.** A not applicable verdict records the
     condition its rule declares as a name (``no_executable_change``). The
     read carries it apart from the cited lines (``na``), and the row says
     "Does not apply: no executable change."
   - **Technical details.** The whole commit, the session's id, then one line
     per verdict: the rule's id, "judged again since" where superseded, and
     who judged it on which model, or "Not stamped". A surface line never
     says "Not stamped" (ruling 3).
   - **A rule that goes by its id.** Where the project's ruleset does not
     load, every rule's title is its id (:need:`DEC_ADR_043_I3`), and
     increment 3 ruled that an id shows only while the screen says why. The
     Reviews screen's sentence is not on this one, so a landing with rules
     judged repeats it in its header: "<project>: the rules' titles cannot
     be read, so each rule goes by its id: <why>".
   - **Row separators.** A list row that is itself a button lost the 1 px
     line the List row component has between rows, in every list that has
     one (the overview's "Nothing here needs you" too); it is drawn again.
   - **The overturn's sentence.** The quiet card is drawn only where a
     verdict on the screen can be overturned, so a read-only page does not
     explain an action it has not got.
   - **A landing that leaves the read** (aged out of its window, its project
     unread, the whole read failed). The screen stays: the back link, why
     the read failed where it did, "This landing cannot be shown now.
     Nothing here waits for you.", and how long landings are kept. Moving
     the user to another screen would leave the browser's history a step
     ahead of what is drawn, so the next Back would do nothing, and one
     failed read would lose their place. With no reader at all it falls to
     the overview, as Reviews does.
   - **A note being typed.** While the field has focus a refresh redraws
     nothing, and a draft survives every redraw, as before. New: going to
     another screen ends the hold. Before, the phone's back gesture with the
     field focused left the old screen drawn until the field was touched
     again.
   - **The read and the routes.** The state view carries each landing's
     screen head by its id (``view.reviews.landings``), so the screen has its
     title, chips and lines at once; ``GET /api/review`` answers the rest,
     worded by ``panel.landing_verdicts`` (in place of ``review_verdicts``):
     ``failed``, ``passed``, ``offered`` and ``technical``. Read on opening,
     held, and read again on the next opening after a failure.
   - **Owners and arrows.** ``oracle/panel`` sorts and words the verdicts;
     ``oracle/webpage`` draws them; ``oracle/web`` hands the read over as
     before; ``oracle/reviews`` carries the condition apart. No module arrow
     is added or removed, and the panel still imports no ``reviews``.
   - **Patterns.** No new abstraction.
   - **Plug-in.** None added: the page's modules are host code
     (:need:`DEC_ADR_043_D10`). The change owes the ``empty`` removal run.
   - **Residue.** Owed on a phone: a landing opened from a Worth a look card
     and from a period, the way back to the same place, and an overturn from
     an opened row.

.. dec:: ADR-043 increment 5: a proposal offers Add to queue…, Start now… and Dismiss…, the queue gains accept, and past three a project's proposals fold into one row
   :id: DEC_ADR_043_I5
   :status: accepted
   :part_of: DEC_ADR_043
   :affects: COMP_ORACLE_CHAINVIEW, COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_CMD_QUEUE, COMP_DOMAINS_QUEUE

   Designed before the code, within :need:`DEC_ADR_043_D9` and
   :need:`DEC_ADR_043_D10`, item 3 of "Overview, redrawn" and "8 · Chain,
   changed" of :doc:`oracle-panel.rst </architecture/oracle-panel>`, and board
   1 of the approved mockup. Each point is a *design reading* the user may
   overrule.

   - **The verb.** ``invariant queue accept ID [--if-queued-at N] [--json]``:
     a queued entry of the ``propose`` mode (``queue add --propose``,
     :need:`DEC_ADR_027_D78`) becomes an ordinary entry where it stands. Its
     mode is cleared and nothing else of it changes: its position, brief,
     waits, the item it serves, its model and that model's signature. The
     chain then runs it in its turn, as any queued entry. Refused (exit 2),
     writing nothing: an entry the queue does not hold, one not ``queued``,
     one of no ``propose`` mode ("is not a proposal"), and, with
     ``--if-queued-at``, one no longer queued at that position, checked under
     the queue's lock as the phone's move and remove are
     (:need:`DEC_ADR_027_D33`). Its name is the increments table's "the
     queue's accept verb". ``domains/queue.accept`` makes the edit under the
     lock, renders the plan page and commits, as every edit does; JSON
     ``{"accepted", "path", "next", "entries"}``.
   - **Where the command sits.** A verb of the ``queue`` group, whose code
     still sits in ``cli/main.py``, host and the composition root (ADR-033
     ruling 25), beside ``remove`` and ``move``; no file of the ``queue``
     plug-in's paths exists to hold it, and moving the group there is a
     refactor of its own. As :need:`DEC_ADR_043_I1` found for ``guidelines
     add``, the change owes the ``empty`` removal run and no plug-in's.
   - **What each proposal runs.** A proposal whose entry is of the
     ``propose`` mode: Add to queue… is ``queue accept Q<n> --if-queued-at
     <position>``, Start now… is :need:`DEC_ADR_027_D34`'s ``oracle chain
     start <project> --entry Q<n>``, and Dismiss… is ``queue remove Q<n>
     --if-queued-at <position>``, the step Remove… runs.
   - **A proposal with no entry** (a backlog item no queue entry names,
     :need:`DEC_ADR_027_D34`'s ``--item``). Add to queue… is ``queue add
     <item>``, the user's add, which appends: an item that is on no queue has
     no place to keep, so it joins the end and the chain runs it in its turn.
     ``queue add`` refuses an item an entry already holds or one that is
     closed, so a stale confirm writes nothing. Dismiss… is not offered:
     there is no entry to take off, and the backlog item stays open, which is
     all Dismiss… would leave; nothing records a dismissal, so no new state
     is added. Start now… is ``--item``.
   - **A proposal the project's own chain setting makes.** Under
     ``oracle.chain.queue: propose`` or ``oracle.chain.backlog: propose``, set
     only by the user (:need:`DEC_ADR_027_D78`), the chain proposes an
     ordinary or a mirrored entry. Add to queue… is not offered on it. That
     **departs from** :need:`DEC_ADR_043_D9`, whose design reading says "Add
     to queue… is offered on every proposal": the entry is on the queue
     already, an ordinary entry, so there is nothing to add, ``accept``
     refuses it, and the read offers nothing a verb would refuse
     (:need:`DEC_ADR_027_D70`). What holds it is the user's own setting,
     which no button on a proposal changes. Start now… and Dismiss… are as
     above. Its note says "It is on the queue, but <project> starts it only
     when you do." in place of "Not on the queue. It runs only if you take
     it.", which would not be true of it.
   - **A proposal with nothing to press is no card** (guideline 1). D9 ends
     "so the card still has an action"; with the departure above that fails
     for one proposal: an entry the chain setting proposes, which another
     queued entry waits on, while the chain follows a start. It is not drawn
     under Needs you. It leaves the cards before the first three are taken,
     so it is in no card, no fold row's count and not in the Need you tile;
     a card is drawn only with an action, on a page that may not act as
     well. Its Chain screen row stays, as every proposal's does, and the
     project's chain line still counts it: the row's note adds, after why it
     cannot start, "You can start it here once that work ends.", which is
     when Start now… is offered on it. Its card is drawn then too. Every
     other proposal has an action whatever the chain does.
   - **Who proposed it.** "Proposed by a session" is true only of an entry of
     the ``propose`` mode, and D9's words stay on it as they are. No session
     proposed what the chain's setting offers, so its chip says where it came
     from: "Proposed from the queue" on a queued entry, "Proposed from the
     backlog" on a backlog item, in the same tone and place. The fold row
     says "from sessions" only when every proposal folded into it is a
     session's, else "<n> more proposals" ("1 more proposal").
   - **Offered whatever the chain does.** Add to queue… and Dismiss… are
     offered running, starting, paused, held or idle; Start now… only while
     the chain follows no start, as :need:`DEC_ADR_027_D34` has it, and
     otherwise the card and the row do not draw it and the note adds "It
     cannot start now: <project> is running other work." (no entry id, no
     state name: guideline 5). Dismiss… is not offered on an entry a queued
     entry waits on, as Remove… is not (:need:`DEC_ADR_027_D70`).
   - **The card.** As item 3 of "Overview, redrawn": the project and its age,
     the entry's ref or the item's title, the chip saying who proposed it
     (needs tone), the note, and the button grid "Add to queue…" (primary),
     "Start now…", "Dismiss…" and Details, each drawn only where the read
     offers it and the page may act. Which proposals are cards is
     :need:`DEC_ADR_027_D35`'s, less those with nothing to press.
   - **Folding** (guideline 4). The first three of a project's proposals that
     have an action, in the read's order (the queue's, then the backlog's),
     are cards; the rest of those are one 64 px list row under Needs you,
     "<n> more proposals from sessions" ("1 more proposal from a session" for
     one) over the project's name, with a chevron, opening that project's Chain screen. The project's name is
     the row's line because several projects may fold at once and the title
     alone names none. The row is counted once in the Need you tile and the
     document title, as the loop cards' fold is, and ranks with the
     proposals, after the dated ones.
   - **The Chain screen.** Each Proposed row is the title over the card's
     note, with the pills "Add to queue…", "Start now…" and "Dismiss…" in
     place of its one "Start…", right-aligned and wrapping as a queue row's
     controls do. The block still lists every queued entry of the
     ``propose`` mode, reached by the chain step or not, and is not folded.
   - **The confirm sheets.** Add to queue…: "Add Q<n> to the queue?", "Makes
     Q<n>, <ref>, an ordinary entry where it stands in <project>'s queue, so
     the chain runs it in its turn. Nothing starts now.", "Add to queue"; for
     a backlog item "Add <item> to the queue?", "Puts <title> at the end of
     <project>'s queue, so the chain runs it in its turn. Nothing starts
     now.". Dismiss…: "Dismiss Q<n>?", "Takes Q<n>, <ref>, off <project>'s
     queue, so it never runs. A work item it came from stays open on the
     backlog.", and the deed "Remove from queue", Remove…'s, since it runs
     Remove…'s command. Start now… opens Start's sheet unchanged.
   - **Words.** ``panel.WORDS`` gains "Proposed by a session", "Not on the
     queue. It runs only if you take it.", "Proposed from the queue",
     "Proposed from the backlog", the held sentence, "It cannot
     start now: {project} is running other work.", "You can start it here
     once that work ends.", "Add to queue…", "Start
     now…", "Dismiss…", "{n} more proposals from sessions", "{n} more
     proposals" and their one-forms;
     the chain's table loses the chip "Proposed" and the Proposed rows' lines
     "From the queue: it starts only when you start it." and "The backlog's
     first ready item, offered because nothing is queued.". The Chain
     screen's heading "Proposed" stays. The Proposed rows' single "Start…"
     pill goes; "Start…" stays on the Now card's idle start
     (:need:`DEC_ADR_042_D11`).
   - **Owners and arrows.** ``domains/queue`` owns the edit and
     ``cli/main`` composes the verb; ``oracle/chainview`` offers ``accept``,
     ``add_item`` and ``dismiss`` and derives each one's argv from a table, a
     data entry per action, in place of a branch per action in ``derive``;
     ``oracle/panel`` words the card, the note, the fold row and the sheets;
     ``oracle/webpage`` draws the fold row and the rows' pills (the card's
     button grid is the stall card's), choosing each overview card's drawing
     from a table by the card's kind, the signing card, the fold row and a
     start's card as entries and the full card (the compact one in a compact
     group) as the default, so a new kind of card is a new entry and no
     branch. The page runs each through the keyed
     confirm and act as it runs a move: the oracle writes nothing itself. No
     module arrow is added or removed.
   - **Patterns.** No new abstraction: the argv table, the table of what a
     proposal says and offers by who made it, and the page's table of card
     drawings are data, as the steps' table is, so no catalogue pattern
     applies.
   - **What it closes.** BUG_171: a proposal is offered Add to queue…, which
     makes it an ordinary entry the chain runs, whatever the chain does, and
     the queue command has the verb; its "approve and run" is Start now…,
     which ruling 6 offers only while no start is followed. The first half of
     BUG_160: a proposal card under a followed start still offers Add to
     queue…. BUG_160's second half (a chain following a start whose host
     died) is not touched; nor is IDEA_066's defer, which the user did not
     choose.
   - **Residue.** Owed on a phone: Add to queue…, Start now… and Dismiss…
     from a card and from the Chain screen, and the fold row opening the
     Chain screen.

.. dec:: ADR-043 increment 6: every remaining row and screen says what is asked and where to act, in plain words, folded past three
   :id: DEC_ADR_043_I6
   :status: accepted
   :part_of: DEC_ADR_043
   :amends: DEC_ADR_027_D35, DEC_ADR_038_I2
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_REVIEWACTIONS, COMP_ORACLE_SIGNALS, COMP_ORACLE_CHAINVIEW, COMP_CLI_MAIN

   Designed before the code, within :need:`DEC_ADR_043_D2` and rulings 12 to
   15. The audit read every kind of card, row, chip, sentence, group, sheet
   and screen the page draws (Needs you, Problems, Working, Idle, Leftovers,
   Chain, session detail, Conversation, Phone rules, the confirm, destructive,
   permission, start and result sheets, the header's notices and the pairing
   pages) against the seven guidelines; what increments 2 to 5 built was not
   read again. Each point but rulings 12 to 15 is a *design reading* the user
   may overrule. No section, screen or kind of row is added (guideline 7):
   every fix is a sentence, a fold row of the kind Worth a look already has,
   or a Technical details disclosure, the component screens 2, 8, 11 and 13
   end with.

   - **A stuck session** (:ref:`ruling 12 <adr-043-ruling-12>`). The ``stuck``
     signal with cause ``reported`` puts its row under Needs you, ahead of
     Problems: a group names, beside its signal kinds, the kind and cause
     pairs it takes first (``Group.causes``), so the rule is data. Its card
     says what it reported ("It reported that it needs you: <note>", "…that
     it is blocked", "…that it is stuck"), and offers Reply… where the page
     sends to its window, as a card waiting for input does. The card never
     carries a step button, with Reply… or without: its one ask is the answer
     the session waits for, and the step stays the detail's Suggested next
     step. Where Reply… cannot be offered the note ends "Answer it in its own
     window on the Mac." The chain's own stuck card goes; the project's chain
     line still says " · 1 stuck". The detail's sentence says the report in
     the same words.
   - **Docs free** (:ref:`ruling 13 <adr-043-ruling-13>`). Its card offers
     Reply… the same way, its note "Tell Claude to go on."; without Reply…,
     "Tell Claude to go on, in its own window on the Mac." A Resume… its row
     is offered stays.
   - **The usage over its cap** (:ref:`ruling 14 <adr-043-ruling-14>`). No
     card. A held project's chain line reads "Chain: held until the week's
     usage falls", or "Chain: held until the week's usage can be read" for an
     unknown reading, whose card stays with Go ahead….
   - **The chain's words in one table.** Each chain status, and for a held
     chain each kind of usage hold, is one entry of a table keyed by
     (status, hold) (``_CHAIN_WORDS``, each a ``ChainWords`` value): the
     project line's word, the Chain screen's first line, the suffix that line
     takes where Start… is drawn (waiting only), and whether the hold is a
     card under Needs you (an unknown reading only). Neither the line, the
     lead nor the usage card tests a status or a hold (the re-judge's
     ``solid.open-closed`` fail, 2026-12-15). ``oracle/chainview`` names the
     holds its read gives (``HOLD_OVER``, ``HOLD_UNKNOWN``, ``oracle/usage``'s),
     so the table's keys are the read's own words and no arrow is added.
   - **Folding** (:ref:`ruling 15 <adr-043-ruling-15>`). A group that folds
     (``Group.folds``: Problems, Working, Idle) shows its first three cards
     in its order, then "<n> more", which shows the rest in place and stays
     shown across a refresh and the way back, as Worth a look's does. The
     tiles and the document title count every card.
   - **What a card asks, in one table.** The signals that wait on the user's
     word are one table keyed by the signal's kind and cause (``_ASKS``), each
     entry carrying the card's note words, whether it offers Reply…, whether
     its step is withheld from the card, and where to act when it has nothing
     to press (or the sentence that replaces its note): a question or a
     permission prompt, input, a stuck report, docs free. A new kind of ask is
     a new entry, never a branch (the guideline judge's ``solid.open-closed``
     fail on the first build, 2026-12-15). An entry may also carry the
     sentence its detail says (``Ask.sentence``: a stuck report's words). A prompt the page read but cannot
     answer from here ends "Answer it in its own window on the Mac."; a note
     that already says where (a prompt that cannot be read, a prompt the page
     did not read) is kept as it is.
   - **One unreadable record is the scan's word.** ``oracle/signals`` gives
     the ``error`` signal of an unreadable row the cause ``record`` when the
     row names a session and ``scan`` when it is the project; the alert's key
     is unchanged. The panel's facts table words each cause; it decides
     nothing.
   - **A card with nothing to press says where to act** (guideline 1). A
     Needs you or Problems card with no button, Reply… or Answer… ends its
     note with one sentence, by the first reason that holds: its ask's where
     (above); waiting for input, "Write it in its own window on the Mac."; tests with nothing to
     replay, "This page cannot re-run these tests. Run them from the
     session's own window on the Mac."; a record or project that cannot be
     read, "Fix it on the Mac: Technical details, under Details, says what
     stops the read."; a step the page may not run, "This page cannot run
     it. Details has the command to run on the Mac."; anything else, "Go on
     with it in its own window on the Mac." One unreadable session record
     reads "Cannot read this record" and "invariant cannot read this
     session's record.", not "Cannot read this project". The oracle out of
     date says "It restarts itself within a minute. If this is still here
     after that, restart it on the Mac: Details has the command." or
     "Restart it on the Mac: Details has the command.", then "Not read:
     <names>.".
   - **Each screen's first line** (guideline 6). The session detail, the
     Conversation and the Chain screen carry one line under their chips, the
     pattern increments 2 and 4 used, from a table: on a detail by the first
     signal that holds (waiting, a stuck report, finished, docs free, a
     problem, paused, merged, waiting for the docs, working, else idle), on
     the Chain screen by its status. Leftovers, Phone rules and Settings say
     it in their intro. Each sheet's expiry line says "Nothing happens unless
     you confirm it. This expires in <time>."; the phone rule's removal sheet
     says "If you cancel, the rule stays and Claude goes on using it."
   - **Plain words** (guideline 5). A leftover window's row loses its id, a
     left-over folder's its folder and branch names, and a closed Technical
     details at the end of Leftovers lists them. "Process id not recorded" is
     "Cannot tell whether it is still open"; "Its process ids disagree" is
     "Two processes claim it". A sheet's place is "this session's folder";
     what a removal deletes is named by the session's title ("The folder of
     <title>", "The branch of <title>"); what a close ends is "The Claude
     window in <project>, idle <age>"; the exact folder, branch, window and
     process are behind the sheet's closed toggle. The waiting window's line
     is "It starts the next queued work by itself when there is some.", its
     name under the Chain screen's Technical details. An overturn's refusal
     names the rule by its title. The watcher's banner, the plain-HTTP warning
     and an unpaired device's line are the panel's words and say what to run
     on the Mac.
   - **Only exceptions named** (guideline 4). The Chain screen's queue shows
     its first three entries and every entry in a loop, then "Show <n> more",
     the Leftovers screen's fold row. Phone rules, a project's Proposed rows
     and Projects are not folded (*design reading*: each is its own list of
     what the user acts on).
   - **Readings with no change.** A wait or a signing request is never folded
     (guideline 2). The overview's first line is the strip, whose first tile
     counts what is asked. "invariant said: …" quotes a command's own line
     as it printed it (ADR-009 D9), and a result sheet answers the user's own
     tap. Queue numbers and work item ids are not among guideline 5's kinds.
   - **The send not confirmed** says its reason where it has one (an
     "always" whose rule did not appear, or several did), which tells where
     to look (Phone rules). "Send from here works for Terminal windows only."
     ends "Write to this one where it runs."
   - **Owners and arrows.** ``oracle/panel`` owns every word, the groups'
     folding and the leads; ``oracle/webpage`` draws them; ``oracle/web``
     hands the banner's word; ``oracle/reviewactions`` titles its refusal;
     ``cli/main`` hands the page the plain-HTTP sentence from
     ``panel.WORDS`` (an arrow it has). No module arrow is added or removed.
   - **Patterns.** No new abstraction: the asks (``_ASKS``, each entry an
     ``Ask`` value), the chain's words (``_CHAIN_WORDS``, each a
     ``ChainWords`` value), the leads, the where-to-act sentences and the
     groups' causes are data tables, as the steps' table is, so no catalogue
     pattern applies.
   - **Plug-in.** None added: the page's modules are host code
     (:need:`DEC_ADR_043_D10`). The change owes the ``empty`` removal run.
   - **Residue.** Owed on a phone: Reply… on a stuck session's card and on a
     docs-free card, a folded Idle group opened, and the Chain screen's queue
     unfolded.
