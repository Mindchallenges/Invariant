.. _adr-043:

ADR-043 — The oracle page shows what waits for the user first, counts information, and is held to design guidelines the user owns
=================================================================================================================================

.. dec:: The oracle page shows what waits for the user first, counts information, and is held to design guidelines the user owns
   :id: DEC_ADR_043
   :status: accepted
   :amends: DEC_ADR_009_D2, DEC_ADR_040_D8, DEC_ADR_037_D9, DEC_ADR_037_D15, DEC_ADR_037_D30, DEC_ADR_027_D34, DEC_ADR_027_D42, DEC_ADR_029_D55
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_REVIEWS, COMP_ORACLE_SIGNING, COMP_ORACLE_CHAINVIEW, COMP_CORE_GUIDELINES, COMP_CMD_GUIDELINES, COMP_CMD_QUEUE, COMP_DOMAINS_QUEUE

   - **Status:** Accepted (2026-12-09, :ref:`ruling 10 <adr-043-ruling-10>`);
     increments 1 and 2 built (:need:`DEC_ADR_043_I1`,
     :need:`DEC_ADR_043_I2`). The rulings below are the user's, given on 2026-12-09 in
     session bbb56437 (queue entry Q296, IDEA_095): the ask, then two
     interview rounds, each answer picked from concrete options with the
     mockup open, then the record's acceptance and the rules' severity.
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
     The amendment notes on those decisions are written with this record.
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

Decisions
---------

.. dec:: Rulings 1 and 2: everything the page shows is sorted by one question: does it wait for the user, is it broken, or is it information
   :id: DEC_ADR_043_D1
   :status: accepted
   :part_of: DEC_ADR_043
   :amends: DEC_ADR_009_D2
   :affects: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE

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
   - **Working** and **Idle** are unchanged.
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
     gives the count of rules judged and the commit's short form.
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
     opens no ruleset.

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
