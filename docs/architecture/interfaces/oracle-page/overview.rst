The overview screen
===================

.. mermaid::

   stateDiagram-v2
       [*] --> Overview
       Overview --> Overview: tap a count (scroll to its group)
       Overview --> Chain: a project's "<n> more proposals from sessions" row (ADR-043 inc 5)
       Overview --> Detail: tap a card, or Details
       Overview --> Leftovers: Leftovers tile, or the leftovers card
       Overview --> Confirm: a card's primary button
       Detail --> Confirm: suggested step, or a More actions row
       Detail --> Destructive: a red More actions row (inc 7)
       Leftovers --> Destructive: Close… / Remove… (inc 6, 7)
       Confirm --> Result: Run
       Destructive --> Result: the red button
       Confirm --> Detail: Cancel
       Destructive --> Detail: Cancel
       Result --> Detail: Done
       Destructive --> Leftovers: Cancel (a close from the leftovers, inc 6)
       Result --> Leftovers: Done (a close from the leftovers, inc 6)
       Overview --> NewSession: New session… (the Projects head since ADR-043 inc 2), or a project's New session…
       NewSession --> NewSession: an edit (the Mac is asked again)
       NewSession --> Result: Start session
       NewSession --> Overview: Cancel
       Overview --> Result: a Starting… card
       Overview --> Chain: a project's row, or a chain card's Details
       Overview --> Confirm: a chain card's button (inc 3)
       Chain --> Confirm: up, down, Remove…, Start…, Pause or Resume chain…, Continue…
       Chain --> Confirm: a proposal's Add to queue…, Start now… or Dismiss… (ADR-043 inc 5)
       Chain --> Destructive: Retry…, Close… (a stalled chained start)
       Chain --> Confirm: Leave open… (a landed window, ruling 21)
       Chain --> Destructive: Close… (a landed window, ruling 21)
       Confirm --> Chain: Cancel (an action from the Chain screen)
       Destructive --> Chain: Cancel (an action from the Chain screen)
       Result --> Chain: Done (an action from the Chain screen)
       Detail --> Overview: back
       Leftovers --> Overview: back
       Chain --> Overview: back
       Overview --> Reviews: the Reviews row of "Nothing here needs you" (ADR-043 inc 3)
       Overview --> Leftovers: the Leftovers row of "Nothing here needs you" (ADR-043 inc 3)
       Chain --> Reviews: the Reviews row (ADR-043 inc 3)
       Reviews --> Reviews: a period opens in place; "<n> more" shows the rest
       Reviews --> Landing: a Worth a look card, or a landing of an opened period (ADR-043 inc 4)
       Landing --> Landing: a passed rule opens in place; "<n> more" shows the rest
       Landing --> Confirm: an opened rule's Overturn…, with its note (ADR-040 inc 4)
       Confirm --> Landing: Cancel (an overturn)
       Result --> Landing: Done (an overturn)
       Landing --> Reviews: back, to the place it was left at
       Reviews --> Overview: back
       Overview --> Signature: a signing request's card, or its Decline… (ADR-043 inc 2)
       Overview --> Overview: a signing request's Sign… (the passkey's own sheet)
       Signature --> Signature: Sign with your passkey, or Decline… and its note
       Signature --> Overview: back, or the request leaves the read
       Overview --> Settings: the header's Settings button (ADR-043 inc 2)
       Settings --> PhoneRules: the Phone rules row
       Settings --> Overview: back

The detail, leftovers and Chain screens are views inside the one page, not new
routes: they are drawn from the state document the page already polls, so
they refresh with it. Back to the overview, and since ADR-043 increment 4 back
to the Reviews screen, returns to the scroll position the person left.
The confirm, destructive confirm and result are bottom sheets over the
screen they were opened from.

1 · Overview
------------

Top to bottom, with 20 px between blocks and a 16 px side margin:

1. **Header.** "Sessions" as the title, and under it the freshness line: a
   7 px green dot and "Live · updated N s ago". When stale it reads "Stale ·
   updated N s ago" in red, with a red dot. On the right, a round 44 px
   Refresh button that reads at once; since ADR-043 increment 2 the Settings
   button stands before it ("Overview, redrawn" below). Where the oracle's new
   app is served, "New app" stands before both and leads to it
   (:need:`DEC_ADR_045_D17`, :doc:`/architecture/interfaces/oracle-app/index`).
2. **Summary strip.** Four equal tiles in one row: Need you (amber), Problems
   (red), Working (blue), Leftovers (grey). Each tile is a count over a
   label. The first three are anchor links to their group, the last opens
   the Leftovers screen. A count of 0 still shows, so the strip never moves.
   ADR-040 increment 3 added a fifth tile, Reviews, counting the landings
   this browser had not opened; ADR-043 increment 3 took it away again
   (:need:`DEC_ADR_043_I3`). The strip draws every
   tile alike from what the view gives it, with no test on a tile's id: it
   shows its ``count``, and a tile naming a screen (``opens``) opens it in
   place of following its anchor.
3. **Groups**, in order: Needs you, Problems, Working, Idle. Each has an
   uppercase heading in its accent colour. A group with no rows is not
   drawn. Idle has no tile and uses the compact card.
4. **Leftovers card**, last: "N leftovers to tidy", a one-line breakdown
   ("8 Claude windows with no session, 2 left-over folders") and a chevron.
   Not drawn when there are none. Since ADR-043 increment 3 it is the
   Leftovers row of "Nothing here needs you" ("Overview, redrawn" below).

A plain-HTTP warning, the watcher banner and a read error keep their place
under the header (oracle.md, "What the page shows").

**Notifications** (ADR-027 increment 4; on the Settings screen since
ADR-043 increment 2, "14 · Settings" below), the overview's last block, after
Projects: the section label "Notifications" and one 64 px list row, "Alerts
on this device" over a line that says what this device gets, and one pill,
"Turn on" or "Turn off", which acts at once (no confirm sheet: the browser's
own permission prompt is the confirm). Drawn whenever the Mac's page knows
about push, so a Mac that cannot send them says why, with no pill.

**Full card** (Needs you, Problems). From top to bottom:

- a meta row: the project name, uppercase, on the left, and the age of the
  condition ("4 min") on the right;
- the session's title: its name without the trailing id, else its task;
- one or more state chips (wording table, "States");
- an optional note line (secondary text), such as "Its Claude window closed.
  Fixing a bug." or the permission note;
- a button row: the primary button (blue, flexible width) and Details
  (92 px, secondary). A row with nothing to run shows only Details, full
  width. A row waiting for input gets "Reply…" (ADR-029 increment 3) and one
  waiting on a question the page read gets "Answer…" (increment 5), which
  open its conversation at the prompt (ADR-029 D10). One waiting on filed
  questions says what they ask and gets an "Answer…" for each of the first
  three, which opens it in the app (:need:`DEC_ADR_045_B236`); where it waits on a
  prompt in its window too, the note says both and that button is
  "Conversation". A row waiting on a
  permission prompt, or on a question that cannot be read, shows no
  buttons, and the whole card opens the detail view (ADR-009 D8) until
  increment 6.

**Compact card** (Working, Idle). A single tappable row: the project
(uppercase), the title, and a line "``<phase>`` · active N min ago", with a
chevron. It opens the detail view.

As built in increment 3
-----------------------

Where the build had to decide something this page left open. Each is in
``oracle/panel``'s table, the only place the strings are spelled.

+----------------------------------+----------------------------------+
| Question                         | As built                         |
+==================================+==================================+
| The title of a row that is not a | "A Claude window with no         |
| session (an alerting orphan      | session", "A record invariant    |
| host, an unreadable record)      | cannot read"; a session with     |
|                                  | neither a name nor a task is     |
|                                  | "Unnamed session". The name      |
|                                  | drops its trailing id, and       |
|                                  | dashes become spaces             |
+----------------------------------+----------------------------------+
| "Paused" for a window that       | "Its Claude window closed        |
| closed without saying so         | without saying so, so nothing is |
|                                  | happening until you resume it."  |
|                                  | The "N ago" form waits for a     |
|                                  | true time: the only one today is |
|                                  | the attention record's           |
|                                  | modification time, which BUG_078 |
|                                  | shows is not one                 |
+----------------------------------+----------------------------------+
| A sentence whose time or count   | Its short form: "Claude asked    |
| is unknown                       | for permission.", "The last test |
|                                  | run failed.", "A check refused   |
|                                  | the last step." (the rules it    |
|                                  | knows are named, in plain words, |
|                                  | from a short table of the common |
|                                  | gates; an unknown rule is never  |
|                                  | named)                           |
+----------------------------------+----------------------------------+
| "Its Claude window closed" on a  | the note for a ``parked`` or     |
| card                             | ``host_gone`` row, followed by   |
|                                  | the phase ("Its Claude window    |
|                                  | closed. Fixing a bug.")          |
+----------------------------------+----------------------------------+
| A compact card with no phase or  | "Active N min ago" alone,        |
| no activity                      | "Active now" under a minute, or  |
|                                  | nothing                          |
+----------------------------------+----------------------------------+
| Leftover rows before increment 6 | A Claude window: "``<project>``  |
|                                  | · idle N" over "Still open on    |
|                                  | the Mac", "Already closed ·      |
|                                  | record only" or "Process id not  |
|                                  | recorded", then "· window <first |
|                                  | 8 of its id>". A folder:         |
|                                  | "``<project>`` ·                 |
|                                  | ``<folder name>``" over "On      |
|                                  | branch ``<branch>``" or "Not on  |
|                                  | a branch". The card's breakdown  |
|                                  | is singular for one ("1 Claude   |
|                                  | window with no session")         |
+----------------------------------+----------------------------------+
| The never-read freshness line    | "Stale · not updated yet"        |
+----------------------------------+----------------------------------+
| A failed refresh                 | a red line under the header,     |
|                                  | "Refresh failed N times in a row |
|                                  | (``<reason>``). Retrying."       |
+----------------------------------+----------------------------------+
| The result before increment 5    | "Running…", "Done in N s",       |
|                                  | "Failed, exit N" (or "Failed"    |
|                                  | for a window that did not open), |
|                                  | "Opened in a new window", the    |
|                                  | deed and "stopped after N s"     |
|                                  | under it, the output behind      |
|                                  | "Show full output". No "Why"     |
|                                  | yet: that is the summariser of   |
|                                  | increment 5                      |
+----------------------------------+----------------------------------+
| "Recent" entries                 | "Claude asked for permission",   |
|                                  | "Claude asked you a question",   |
|                                  | "A check refused the last step", |
|                                  | "A hook failed", "Claude started |
|                                  | working", "Claude finished its   |
|                                  | turn", "Its plan was updated",   |
|                                  | and "``<deed>``: ``<result>``"   |
|                                  | for this device's actions        |
+----------------------------------+----------------------------------+
| More actions                     | Not drawn in increment 3. The    |
|                                  | server derives only a row's      |
|                                  | recommended step (ADR-008 D9),   |
|                                  | so a second action such as       |
|                                  | resume, when it is not the       |
|                                  | suggestion, needs a route of its |
|                                  | own; increment 7 adds the        |
|                                  | section with its rows            |
+----------------------------------+----------------------------------+
| The destructive sheet for "Clean | ``session teardown`` is the one  |
| up…"                             | destructive step that exists     |
|                                  | today. Its sheet lists the       |
|                                  | folder and the branch, ends its  |
|                                  | sentence with "This cannot be    |
|                                  | undone.", puts Cancel first and  |
|                                  | the command behind "Exact        |
|                                  | command". "Checked just now"     |
|                                  | waits for increment 7's          |
|                                  | re-check, so it is not shown     |
+----------------------------------+----------------------------------+
| Freshness on the detail and      | The freshness line stays above   |
| leftovers screens                | the back link on every screen,   |
|                                  | so a stale read is never out of  |
|                                  | sight. The title and Refresh     |
|                                  | show on the overview only        |
+----------------------------------+----------------------------------+
| Copy feedback                    | the sheet's Copy reads "Copied"; |
|                                  | the detail's icon button's label |
|                                  | becomes "Copied"                 |
+----------------------------------+----------------------------------+

.. ui:: Panel screen: Overview
   :id: UI_PANEL_OVERVIEW
   :uses: COMP_ORACLE_PANEL

   The control panel's screen showing the sessions grouped by what they need
   from you, with the counts and the leftovers. ``oracle/panel`` decides its
   words and ``oracle/webpage`` draws it.
