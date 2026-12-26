One landing, and overturning a verdict
======================================

A recorded verdict overturned from the feed (ADR-040 ruling 6,
:need:`DEC_ADR_040_D9`, :need:`DEC_ADR_040_I4`), drawn from this page's
tokens and components with no mockup round: Reject…'s inline field and the
confirm sheet a Chain screen action opens. The feed itself stays as
increment 3 built it; this is its one action, and it runs a CLI step on the
Mac, as the queue's actions do. The oracle writes nothing itself. Since
ADR-043 increment 4 the action sits in an opened row of a landing's Passed
list, its field drawn at once, with no pill to open it first ("As built in
ADR-043 increment 4" below); which verdict offers it, the key, the confirm,
the step and the result are as here.

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| Where it lives                   | An opened review card, in the head of each verdict    |
|                                  | the read offers it on: the latest verdict of its rule |
|                                  | in that landing, with status pass or na, where the    |
|                                  | page may act. A fail, an earlier verdict of a rule    |
|                                  | and the user's own overturn carry nothing             |
+----------------------------------+-------------------------------------------------------+
| Overturn…                        | A pill in the verdict's head. It opens a field under  |
|                                  | the verdict, "Why, for the session" (1 to 280         |
|                                  | characters, one line), with an "Overturn…" pill; an   |
|                                  | empty note says "Write why, so the session can act on |
|                                  | it." and asks nothing. While the field has focus a    |
|                                  | refresh does not redraw the page, as Reject…'s field; |
|                                  | a touch off it ends the hold                          |
+----------------------------------+-------------------------------------------------------+
| The confirm                      | Screen 3's sheet over the screen it came from:        |
|                                  | "Overturn <rule>?", the sentence "Files a follow-up   |
|                                  | for <rule> in <project> with your note and the        |
|                                  | verdict's citations, and queues it at the head, to    |
|                                  | run on its own. Nothing else changes.",               |
|                                  | the Command block (``invariant guidelines verdicts    |
|                                  | overturn <session> <rule> --note …``) in the          |
|                                  | project's main checkout, and "Overturn". No passkey:  |
|                                  | it only tightens                                      |
+----------------------------------+-------------------------------------------------------+
| What the server binds            | The key, ``<project>|review:overturn:<session>:       |
|                                  | <rule>``, travels with the note to                    |
|                                  | ``/api/confirm``; the server reads the landing again  |
|                                  | and derives the step itself, and the nonce binds the  |
|                                  | step with the note. ``/api/act`` carries the key and  |
|                                  | the nonce only; a step derived differently at the     |
|                                  | press (the verdict superseded, the landing out of the |
|                                  | window) is not run. One overturn per landing at a     |
|                                  | time                                                  |
+----------------------------------+-------------------------------------------------------+
| The result                       | Screen 5's sheet, as every action's, its deed         |
|                                  | "Overturn"; a refusal (overturned already, a fail     |
|                                  | already) is the command's own line under "Why".       |
|                                  | Audited in the actions log, as every action is        |
+----------------------------------+-------------------------------------------------------+
| An overturn record               | The user's fail recorded before a merge shows in that |
|                                  | landing's card with "Overturned by the user" in place |
|                                  | of its judged-by line                                 |
+----------------------------------+-------------------------------------------------------+

The labels join ``panel.WORDS``: "Overturn…", "Why, for the session",
"Write why, so the session can act on it.", "Overturned by the user".

Owed on a phone: overturning a verdict from the home-screen app and seeing
the follow-up at the head of the project's queue.

As built in ADR-043 increment 4
-------------------------------

Screen 13, and what opens it (:need:`DEC_ADR_043_I4`), drawn from this
page's tokens and components and the approved mockup's board 4. Where the
build decided what the design left open:

+----------------------------------+-------------------------------------------------------+
| Question                         | As built                                              |
+==================================+=======================================================+
| What opens it                    | A Worth a look card, one button (project and age, the |
|                                  | title with a chevron, chip, note); a landing of an    |
|                                  | opened period, a 64 px row: its title over "<project> |
|                                  | · landed <age> ago · <n> rules judged" ("No rule      |
|                                  | applied to this change" with none)                    |
+----------------------------------+-------------------------------------------------------+
| The way back                     | "‹ Reviews", to the place the user left: the opened   |
|                                  | periods, the unfolded "<n> more" and the scroll       |
|                                  | position                                              |
+----------------------------------+-------------------------------------------------------+
| What is asked                    | Under the count: "Nothing is asked of you here. The   |
|                                  | work has landed, and nothing changes if you do        |
|                                  | nothing." (guideline 6; not on board 4)               |
+----------------------------------+-------------------------------------------------------+
| The commit                       | Whole, under Technical details only. Board 4 writes   |
|                                  | its short form beside the count; guideline 5 keeps    |
|                                  | any commit off the surface                            |
+----------------------------------+-------------------------------------------------------+
| The kicker                       | "<project> · landed <age> ago"; "landed just now"     |
|                                  | under a minute                                        |
+----------------------------------+-------------------------------------------------------+
| The chips                        | "<k> fail", "<n> pass", "<m> not applicable", each    |
|                                  | only when it counts something: together, the rules    |
|                                  | judged                                                |
+----------------------------------+-------------------------------------------------------+
| The ruling it landed under       | "The work landed under your ruling: an exception to a |
|                                  | rule." (the wordings of increment 3) on each Did not  |
|                                  | pass card, or in the header when nothing failed. No   |
|                                  | time and no rule is claimed for it: a ruling is       |
|                                  | recorded per landing, with neither                    |
+----------------------------------+-------------------------------------------------------+
| A verdict you overturned         | In the header while it names the landing: "You        |
|                                  | overturned 1 verdict. Its follow-up is on the queue   |
|                                  | and has not landed yet."                              |
+----------------------------------+-------------------------------------------------------+
| Did not pass                     | One card per standing fail, in the order recorded;    |
|                                  | three, then "<n> more", which shows the rest in       |
|                                  | place, as Worth a look. The user's own fail adds      |
|                                  | "Overturned by the user"                              |
+----------------------------------+-------------------------------------------------------+
| Passed                           | Passes, then what does not apply: "Passed · <n>",     |
|                                  | "Passed · <n>, not applicable · <m>", or "Not         |
|                                  | applicable · <m>". Closed rows share a list; an       |
|                                  | opened row is a card in its place, and stays open     |
|                                  | across a refresh                                      |
+----------------------------------+-------------------------------------------------------+
| Why a rule does not apply        | "Does not apply: no executable change.", the          |
|                                  | condition the rule declares, in words; the read       |
|                                  | carries it apart from the cited lines (``na``)        |
+----------------------------------+-------------------------------------------------------+
| A rule judged again              | On its standing card or opened row: "An earlier       |
|                                  | verdict, judged again since: Fail. <its note>", one   |
|                                  | line each. It has no row of its own and stands on no  |
|                                  | count                                                 |
+----------------------------------+-------------------------------------------------------+
| A rule that goes by its id       | Where the project's ruleset does not load, the header |
|                                  | of a landing with rules judged says the Reviews       |
|                                  | screen's sentence, "<project>: the rules' titles      |
|                                  | cannot be read, so each rule goes by its id: <why>":  |
|                                  | an id shows only while the screen says why            |
+----------------------------------+-------------------------------------------------------+
| Overturn…                        | In an opened row the read offers it on: the field and |
|                                  | the button at once. The quiet card about overturning  |
|                                  | is drawn only where a verdict can be overturned       |
+----------------------------------+-------------------------------------------------------+
| Technical details                | The whole commit (none where none was kept), the      |
|                                  | session's id, then one line per verdict: "<title>:    |
|                                  | rule <id>", "judged again since", and who judged it   |
|                                  | on which model, or "Not stamped"; a superseded        |
|                                  | verdict's line ends with what it cited                |
+----------------------------------+-------------------------------------------------------+
| The read                         | The head is in the state view                         |
|                                  | (``view.reviews.landings``, by the landing's id), so  |
|                                  | it draws at once, over "Reading…" until ``GET         |
|                                  | /api/review`` answers ``failed``, ``passed``,         |
|                                  | ``offered`` and ``technical``. A failure is the       |
|                                  | problem inset; the next opening reads again           |
+----------------------------------+-------------------------------------------------------+
| A landing that leaves the read   | The screen stays, with the back link, why the read    |
|                                  | failed where it did, "This landing cannot be shown    |
|                                  | now. Nothing here waits for you." and how long        |
|                                  | landings are kept; the next read that has it draws it |
|                                  | again. With no reader, the overview                   |
+----------------------------------+-------------------------------------------------------+
| A note being typed               | While the field has focus a refresh draws nothing,    |
|                                  | and the draft survives a redraw. Going to another     |
|                                  | screen, the phone's back gesture included, ends the   |
|                                  | hold                                                  |
+----------------------------------+-------------------------------------------------------+

The words that joined ``panel.WORDS``: the kicker's two forms, the period
row's line, "{n} pass", "{n} not applicable", the line saying nothing is asked,
the landing's ruling sentence, "Did not pass", the three Passed headings, "A
fail cannot be overturned: it already stands against the work.", "Does not
apply: {why}.", the two earlier-verdict sentences, "judged again since", "1 to
280 characters", the overturning sentence and "This landing cannot be shown
now. Nothing here waits for you." "Why, for the session" is now "Disagree? Say why,
for the session". They left it: "judged again" as the end of a head, and the
second "Overturn…" (one button now).

Owed on a phone: a landing opened from a Worth a look card and from a period,
the way back to the same place, and an overturn from an opened row.

13 · One landing (built, increment 4)
-------------------------------------

Top to bottom: the back link "‹ Reviews"; the kicker "<project> · landed
<age> ago"; the landing's title; chips "<k> fail" (problem tone, when any),
"<n> pass" and "<m> not applicable" (idle tone, when any); the line "<n>
rules judged" (board 4 of the mockup adds the commit's short form, which
guideline 5 keeps under Technical details, :need:`DEC_ADR_043_I4`); the line
"Nothing is asked of you here. The work has landed, and nothing changes if
you do nothing." (guideline 6; the board does not draw it); the group **Did
not pass** (heading in ``accent-problem``), one card per standing fail: the
rule's title, the chip "Fail", the judge's note, the cited lines in an inset
block, in ``accent-needs`` the ruling the work landed under where there is
one, and the note "A fail cannot be overturned: it already stands against
the work."; past three, a row "<n> more"; the group **Passed · <n>**, a list
of 56 px rows, the rule's title with "Pass" in ``live`` (or "Not applicable"
in ``text-secondary``) and a chevron; an opened row is a card with the
judge's note, the cited lines, "Judged by <agent>", the label "Disagree? Say
why, for the session" over its field (placeholder "1 to 280 characters"),
and "Overturn…" (secondary, 44 px), which opens the confirm of "As built for
ADR-040 increment 4"; a quiet card, "Overturning files a follow-up with your
note and puts it first on <project>'s queue. Nothing else changes."; "Technical
details", closed: the rule ids, the session's id, the full commit, and
"Not stamped" for a verdict with no stamp. A landing with no kept commit
or no verdicts says so here in :need:`DEC_ADR_043_D7`'s words.

.. ui:: Panel screen: One landing
   :id: UI_PANEL_LANDING
   :uses: COMP_ORACLE_PANEL

   The control panel's screen for one landing's verdicts: what did not
   pass first, then what passed, each rule by its title, with Overturn… in
   an opened pass. ``oracle/panel`` words it and ``oracle/webpage`` draws
   it (:need:`DEC_ADR_043_D8`).

Sent back from the app
----------------------

The app's screen of a landing (:doc:`/architecture/interfaces/oracle-app/inspections`) takes the same step as today's page, under another name (:need:`DEC_ADR_045_I26B`):

.. mermaid::

   sequenceDiagram
       participant A as plugins/reviews
       participant S as the host's action sheet
       participant W as oracle/webactions
       participant R as oracle/reviewactions
       participant C as invariant, on the Mac
       A->>S: ask: the finding's key, with the note
       S->>W: GET /confirm
       W->>R: derive, from a fresh read
       R->>R: is it still one to send back? is anything private in the note?
       alt it is not, or there is
           R-->>S: why, and no yes to give
       else
           R-->>S: the step, which the nonce binds with the note
           S->>W: POST /act
           W->>C: guidelines verdicts overturn, audited
           C->>C: an item, and its entry at the head of the line
           S-->>A: done: the screen reads again
       end
       A->>A: the row says "Sent back", with nothing to tap

**A finding is sent back once.** While its follow-up is open the command refuses a second one, so neither page offers it (``followed``, read from the project's line by the follow-up's title). Once that has landed the finding can be
sent back again. Where a follow-up was taken off the line and its item is still open, the finding is offered and the command says that it was sent back already.
