The redesign (ADR-043)
======================

**Approved 2026-12-09; increments 2 to 6 built** (items 1, 3's signing
request and 5 of "Overview, redrawn", screens 11 and 14, and "As built in
ADR-043 increment 2"; items 2 and 6, screen 12, the Reviews row of "8 ·
Chain, changed", and "As built in ADR-043 increment 3"; screen 13, and "As
built in ADR-043 increment 4"; item 3's proposal,
the Proposed rows of "8 · Chain, changed", and "As built in ADR-043
increment 5", at the end of this section). The user approved a mockup of five
screens (ADR-043 :ref:`ruling 9 <adr-043-ruling-9>`) and accepted the
record (:ref:`ruling 10 <adr-043-ruling-10>`); this section copies
what the build needs from it, and wins where the two disagree. It changes
the overview, moves the Signatures, Notifications and Phone rules blocks to
a Settings screen, and replaces the Recent reviews feed ("As built for
ADR-040 increment 3" above) with a Reviews screen. Every other screen on
this page stays as it is, but for the Chain screen ("8 · Chain, changed"
below). No token and no component is new: the values are those of
"Tokens" and "Components" above. One icon is new, the Settings button's.
Until an increment of ADR-043 builds a part, the sections above describe
what the page serves.

**Modules and arrows.** No module is added, and no arrow the layering
rules forbid is needed. ``oracle/web`` hands ``panel.view`` the signing
read (``SigningPage.view``) as it hands it the chain's and the reviews',
where today it sets ``view.signing`` beside the panel's view; the panel
still imports no ``signing``. The ``Reviews`` port's read grows by why a
landing is named and by each rule's title, which ``ReviewReader`` reads
from ``core/`` and ``domains/`` records. Add to queue… is one more step
``oracle/chainview`` derives, over a new verb of ``invariant queue``. The
panel words what it is handed and reads nothing itself
(:need:`DEC_ADR_043_D4`, :need:`DEC_ADR_043_D6`, :need:`DEC_ADR_043_D8`,
:need:`DEC_ADR_043_D9`). The increment that builds each redraws "Where it
sits" above for what it adds.

.. invariant: allow-privacy

Mockup: https://claude.ai/artifact/M4U9hKYow32Decpaeefhrw (boards: today's
page with the live numbers; 1 Overview; 2 A signature; 3 Reviews; 4 One
landing; 5 Settings; flows A to C).

What may appear, and where (:need:`DEC_ADR_043_D1`):

.. mermaid::

   stateDiagram-v2
       [*] --> Sorted: something happens
       Sorted --> NeedsYou: someone waits for the user
       Sorted --> Problems: something is broken
       Sorted --> Information: neither
       NeedsYou --> [*]: the user acts on the card
       Problems --> [*]: the step that fixes it runs
       Information --> Counted: one row, its own screen
       Counted --> Named: an exception (worth a look)
       Counted --> [*]: ages out of its window

The seven guidelines every row and screen is held to are
:need:`DEC_ADR_043_D2`'s; they become rules of the ruleset with ADR-043's
increment 1 (:need:`DEC_ADR_043_D3`).

Overview, redrawn
-----------------

Top to bottom, the spacing of screen 1:

1. **Header** (built, increment 2). "Sessions" and the freshness line, as
   today. On the right, two 44 px icon buttons: Settings (opens the
   Settings screen; its icon is new, two slider lines with a knob on each,
   20 px, stroke 2), then Refresh. "New session…" is no longer in the
   header (item 5).
2. **Summary strip** (built, increment 3). Four tiles: Need you,
   Problems, Working, Leftovers. No Reviews tile (:need:`DEC_ADR_043_D5`).
3. **Needs you.** Full cards, in this order: signing requests, then the
   rest by severity and age as today.

   - *A signing request* (:need:`DEC_ADR_043_D4`; built, increment 2): the project and the
     request's age; a plain title ("Sign an exception for one session");
     the chip "Waiting for your signature" (needs tone); one note line
     saying what cannot go on without it; a two-button row, "Sign…"
     (primary) and "Decline…" (secondary). The card opens the signature
     screen. Where signing cannot be offered (plain HTTP, a browser
     without passkeys) the card has no "Sign…": its note says why, and
     "Decline…" stays. A request already signed asks nothing more and is
     not drawn or counted here (guideline 1).
   - *A proposal* (:need:`DEC_ADR_043_D9`; built, increment 5): the project and its age; the
     entry's title; the chip "Proposed by a session"; the note "Not on the
     queue. It runs only if you take it."; the card button grid: "Add to
     queue…" (primary), "Start now…", "Dismiss…", Details. A proposal the
     chain's own setting makes says so in its chip and note, and one with
     nothing to press is not a card ("As built in ADR-043 increment 5").
     Past three
     proposals in a project, one list row, "<n> more proposals from
     sessions", with a chevron, opening that project's Chain screen.
   - Every other Needs you card is as today.

4. **Problems, Working, Idle**, as today.
5. **Projects** (the pill built, increment 2), as today, with the header's
   "New session…" now a pill in its section head: it opens the sheet of screen 7 with the first project
   chosen, as the header's button did. A project's row keeps its own pill
   (:need:`DEC_ADR_027_D36`); the mockup does not draw it.
6. **Nothing here needs you** (built, increment 3). A group heading in ``text-secondary`` and a
   quiet list (``surface-quiet``, 1 px ``border``, radius 18) of 64 px
   rows, each a title over one secondary line, with a chevron:

   - "Reviews" over "<n> landings in <days> days · <k> worth a look",
     opening the Reviews screen;
   - "Leftovers" over the leftovers card's line, opening the Leftovers
     screen. The leftovers card is no longer drawn on its own;
   - "Alerts" over how the paired devices stand, opening Settings, while none
     of them gets any and none lost them (:need:`DEC_ADR_027_B237`).

The Recent reviews, Signatures, Notifications and Phone rules blocks are
not on the overview.

14 · Settings (built, increment 2)
----------------------------------

.. ui:: Panel screen: Settings
   :id: UI_PANEL_SETTINGS
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for this device's own settings: its passkey,
   its alerts, the phone rules and how long reviews are kept.
   ``oracle/panel`` words it and ``oracle/webpage`` draws it
   (:need:`DEC_ADR_043_D4`).

The back link, the title "Settings", one sentence saying nothing here
waits for the user (guideline 6), or, on a device that lost its alerts, that it
did, what follows if nothing is done, and that they are turned on below, or why
they cannot be (:need:`DEC_ADR_027_B237`), then four labelled lists of 64 px
rows: **Signing** (the passkey rows, Register…, and a pending
registration's Approve… or terminal line, each as "As built for ADR-037
increment 1" and "increment 3" have them); **Notifications** (the "Alerts
on this device" row of "As built for ADR-027 increment 4", its line now
ending "never for a review"); **Permissions** (the Phone rules row, opening
screen 10); **Reviews** ("Kept for <days> days", with the key that sets
it).

Words
-----

These join ``panel.WORDS`` as each increment builds its part (increments
2's to 5's are built; "As built in ADR-043 increment 2" to "increment 5"
below list them): "Nothing here
needs you", "Waiting for your signature", "Sign with your
passkey", "What it does", "Who asks, and why", "What you sign", "Sign a
ruling", "Proposed by a session", "Proposed from the queue", "Proposed from
the backlog", "Not on the queue. It runs only if you
take it.", "Add to queue…", "Start now…", "Dismiss…", "{n} more proposals
from sessions", "{n} more proposals", "{n} landings in {days} days", "{k} worth a look", "Worth
a look", "All clear", "Landed with {n} fail", "Landed under your ruling",
"You overturned {n} verdict", "Did not pass", "Passed", "A fail cannot be
overturned: it already stands against the work.", "Disagree? Say why, for
the session", "No rule applied to this change", "Settings". They leave
it: "Recent reviews", "New", "Commit not recorded", "No verdicts
recorded", and those a screen above replaces: "Signatures", the proposal
chip's "Proposed", "Why, for the session". "Sign…" is there already. The
screens above are the list: a string one of them shows and this paragraph
omits joins the table too.

As built in ADR-043 increment 2
-------------------------------

The signing request's card, screen 11 and screen 14
(:need:`DEC_ADR_043_I2`), drawn from this page's tokens and components and
the approved mockup's boards 1, 2 and 5. Where the build decided what the
design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| How the panel gets the request   | ``oracle/web`` hands ``SigningPage.view`` to          |
|                                  | ``panel.view`` as ``signing``; the panel returns it   |
|                                  | worded as ``view.signing`` (each request with its     |
|                                  | screen's words) and places the cards. No arrow is new |
+----------------------------------+-------------------------------------------------------+
| The card's place                 | One per open request not yet signed: first in Needs   |
|                                  | you, ahead of every other card, the oldest request    |
|                                  | first; counted in the Need you tile and the document  |
|                                  | title                                                 |
+----------------------------------+-------------------------------------------------------+
| The kicker                       | The project's name, the last part of the identity the |
|                                  | plan carries, and the request's age; the identity is  |
|                                  | under Technical details                               |
+----------------------------------+-------------------------------------------------------+
| The title and "What it does"     | The panel's table of ruling commands, one entry per   |
|                                  | command that files a request; any other command is    |
|                                  | "Sign a ruling", whose sentence points to the lines   |
|                                  | it shows. The screen's title is the card's title as a |
|                                  | question                                              |
+----------------------------------+-------------------------------------------------------+
| The note line                    | "The agent that asked is waiting. Nothing is written  |
|                                  | until you answer."; over plain HTTP "Signing needs    |
|                                  | the page over HTTPS."; in a browser without passkeys  |
|                                  | "This browser cannot use passkeys."                   |
+----------------------------------+-------------------------------------------------------+
| Signed, not yet written          | No card: nothing is asked of the user any more, so it |
|                                  | is neither placed in Needs you nor counted in the     |
|                                  | tile or the title (guideline 1), and a command that   |
|                                  | dies after the signature leaves nothing behind. It    |
|                                  | stays in ``view.signing``: its screen, when open,     |
|                                  | shows the chip "Signed" (working tone), the line      |
|                                  | "Signed. The command writes it now." and no buttons,  |
|                                  | until the command spends the request                  |
+----------------------------------+-------------------------------------------------------+
| The screen's first line          | Under the chip: "The agent that asked is waiting.     |
|                                  | Nothing is written until you answer, and the request  |
|                                  | ends in <time> if you do not."; once signed, "Signed. |
|                                  | The command writes it now." A design reading made to  |
|                                  | meet guideline 6; board 2 of the mockup does not draw |
|                                  | it                                                    |
+----------------------------------+-------------------------------------------------------+
| Sign…                            | The Signatures card's Sign, unchanged: the challenge  |
|                                  | is in the view, the tap's first deed is               |
|                                  | ``navigator.credentials.get`` (BUG_175). A failure is |
|                                  | the problem inset in the card ("Not signed: …")       |
+----------------------------------+-------------------------------------------------------+
| Decline… on the card             | Opens the screen with the note field already open     |
|                                  | under its buttons; the field, its "Decline" pill and  |
|                                  | the route are ADR-037 increment 8's                   |
+----------------------------------+-------------------------------------------------------+
| Who asks, and why                | "An agent working in <project> asks you to sign this  |
|                                  | as <who>, and waits for your answer.", over the       |
|                                  | reason the plan carries, else the command's question  |
+----------------------------------+-------------------------------------------------------+
| The three sentences              | "If you sign, the command writes what is shown above  |
|                                  | and the agent carries on." · "If you decline, nothing |
|                                  | is written: the command stops and the agent reads     |
|                                  | your note." · "If you do neither, nothing is written, |
|                                  | and the request ends in <time>."                      |
+----------------------------------+-------------------------------------------------------+
| A request that leaves the read   | Its screen goes with it, back to the overview, as a   |
|                                  | gone session's detail does                            |
+----------------------------------+-------------------------------------------------------+
| Over plain HTTP                  | The read lists each open request without its          |
|                                  | challenge, keys or RP id, names no signer and no      |
|                                  | pending registration; ``POST /api/signing/decline``   |
|                                  | is taken there behind the device token and the        |
|                                  | page's own origin; register, sign and approve still   |
|                                  | answer 409                                            |
+----------------------------------+-------------------------------------------------------+
| The Settings button              | A 44 px ``iconbtn`` before Refresh, its icon inline   |
|                                  | SVG, labelled "Settings"; hidden on every screen but  |
|                                  | the overview, as Refresh is                           |
+----------------------------------+-------------------------------------------------------+
| Settings' lists                  | Signing: the passkey row, the name field with         |
|                                  | Register…, each pending registration's row. Alerts:   |
|                                  | the "Alerts on this device" row under                 |
|                                  | "Notifications". Permissions: the Phone rules row,    |
|                                  | while phones added any. Reviews: "Kept for <days>     |
|                                  | days" over "Each project sets it with                 |
|                                  | oracle.reviews.days.", while the reviews are read. A  |
|                                  | list with nothing in it is not drawn                  |
+----------------------------------+-------------------------------------------------------+
| The alert row's line             | On: "On: the Mac's alerts and the chain's notices     |
|                                  | reach this device, never for a review." Off: "Off.    |
|                                  | Turn them on to get the Mac's alerts and the chain's  |
|                                  | notices here, never for a review."                    |
+----------------------------------+-------------------------------------------------------+
| New session…                     | A pill in the Projects section's head, opening the    |
|                                  | sheet with the first project chosen; each project's   |
|                                  | row keeps its own                                     |
+----------------------------------+-------------------------------------------------------+
| A field and the refresh          | While the passkey's name or a decline's note has      |
|                                  | focus, a refresh does not redraw Settings or the      |
|                                  | signature screen, as it did not redraw the overview   |
|                                  | (BUG_175's hold); moving to another screen ends the   |
|                                  | hold                                                  |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: "Settings", the Settings sentence,
"Signing", "Permissions", "Waiting for your signature", "Signed", the
card's note, "Signature · {project}", "What it does", "Who asks, and why",
its sentence, "What you sign", "Sign with your passkey", the screen's
first line, the three sentences, "Sign a ruling", "Kept for {days} days" and its line. They
left it: "Signatures" and "Signed by {who}". Not changed here: the Reviews
tile and the Recent reviews feed (increment 3).

Owed on a phone: signing a request and declining one from its Needs you
card and from its screen, with Face ID, over HTTPS; and declining one over
plain HTTP.
