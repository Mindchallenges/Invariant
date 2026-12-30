A tap finds its answer ready
============================

.. func:: A tap finds its answer ready
   :id: FUNC_APP_AHEAD
   :uses: COMP_ORACLE_AHEAD, COMP_ORACLE_SCAN, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_LEFTOVERS, COMP_ORACLE_LASTLOOK, COMP_ORACLE_READS, COMP_ORACLE_APPAPI, COMP_APP_ENTITIES, COMP_APP_USE_CASES, COMP_APP_UI
   :decided_by: DEC_ADR_050

   A screen is answered from a read of the machine that was made before the tap, and says how old that is. One that was open before
   is drawn from its last answer meanwhile, and says how old that is too.

From start to end
-----------------

.. mermaid::

   sequenceDiagram
       participant P as The app
       participant A as The web agent
       participant T as Its reading thread
       participant W as The watcher
       P->>A: the app's page
       A-)T: somebody looks
       W-)T: what it saw, every five seconds
       T->>T: one read, and the first screen with it
       P->>A: GET /lines
       A-->>P: the first screen, "age": 4.2
       P->>P: "Live, updated 4 s ago", and counts on
       P->>A: POST, something is done
       A->>A: reads anew what it decides on
       A-)T: what was read may be so no more
       T->>T: a read that begins now
       P->>A: GET /lines
       A-->>P: from that read

1. **Somebody looks.** Any request of a trusted device to the app wakes the thread, its page too.
2. **The thread reads** what the watcher saw last, or scans where that will not do, and makes the first screen with it.
3. **A request gets the last read,** one for all of its answer, and the envelope says how old it is.
4. **The app counts from there:** from when it asked, less that age. The header says the oldest of all that is read again and again on the open page.
5. **Something is done.** What decides it is read anew. From then on only a read that began later is given out, and once more when it
   has really happened: a message was typed, an action ended.
6. **Nobody looks for five minutes,** and the thread rests.

A screen that asks for more, and a sheet that asks before it does
-----------------------------------------------------------------

- **What was left behind** asks git of each folder, which the read of the machine does not. The first tap waits for that. While the screen stays open it is made of each new read before the app asks again, on a thread of its own. Fifteen seconds after the app asked last
  nobody has it open, and git is left alone.
- **A button that asks first** opens a sheet, which is made from a scan that begins with the tap: of the one project the button is of, and of what other projects say about it. The yes scans that project once more. A command that ends a conversation looks at every project's tasks itself before it does.

A screen that was open before
-----------------------------

.. mermaid::

   sequenceDiagram
       actor U as You
       participant S as A screen
       participant P as Its poll
       participant M as The app's memory
       participant A as The web agent
       U->>S: a tap, and its page is kept from the last time
       S->>P: made for this address
       P->>M: what was said last?
       alt it may be drawn
           M-->>P: that, and when it is from
           P-->>S: in the first drawing
           Note over S,P: the header counts it from its own time
       else nothing, or not any more
           P-->>S: "Reading…"
       end
       P->>M: the same question
       M->>A: GET, as ever
       A-->>M: the new answer, "age": 3.1
       M->>M: remembered, unless something was done since it was asked for
       M-->>P: the new one takes its place

It is drawn where it was asked with the same address, is ten minutes old at most, and nothing was sent from the app since. After ten minutes it is gone, whether anybody asks or not. What is kept so, and what is not: :need:`DEC_ADR_050_I4`.

- **Its page is there too.** A screen is a file of the app's own. The first time somebody comes to an address, the router fetches it, and keeps it until the app is loaded again. So nothing is asked for between the tap and the drawing, however the screen is reached: by a link, by a step of the app or by Back. Only an address that a screen wrote for itself, as a page of the Library opened from another, is fetched once more by the first link to it.
- **Something is sent.** The memory is emptied when it goes out and again when it has ended. So the next screen says "Reading…" until the Mac has said how things stand after it.
- **The Mac refuses it.** What was drawn from the memory goes, and the Mac's words stand in its place.
- **The Mac does not trust the device any more,** the page has moved, or the Mac speaks another version. The whole memory goes, and what stands on the open screen from it alone, whichever read or sending was told so.
- **A question is answered.** Nothing goes out from a kept question before the Mac has said it again: the agent may have replied since. A tap before that is told so, and what was written stays. The same holds for a yes to a passkey that waits, and for "It is not mine": where nobody answers one of them, what came of it is told by who could sign before.
- **The Mac says nothing,** or there is no connection. What was drawn stays, and the header counts on and calls it stale from fifteen seconds on, as of any screen that is open.
- **A line that was scrolled far back** is drawn as far as it was loaded, at the stop its reader was at. The header counts what was loaded too, until it is read again right after the new answer.

When it goes wrong
------------------

- The watcher does not run, or runs another build: the web agent scans for itself, and the first screen says so of the watcher as before.
- The Mac is so busy that no new read comes: the last one is shown with its age, "Stale" from fifteen seconds on. Where none was
  made for two minutes, a request is refused after fifteen seconds, and the app asks again.
- Something was done at the keyboard: the screens show what was before it until the watcher looks again, and say its age.
- A read fails: each request says so, what is on the screen stays with its age, and the thread tries again after five seconds.
- A window does not answer: its task stands as its record has it, and nothing else waits.
