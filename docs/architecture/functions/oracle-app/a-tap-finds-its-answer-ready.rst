A tap finds its answer ready
============================

.. func:: A tap finds its answer ready
   :id: FUNC_APP_AHEAD
   :uses: COMP_ORACLE_AHEAD, COMP_ORACLE_LASTLOOK, COMP_ORACLE_READS, COMP_ORACLE_APPAPI, COMP_APP_ENTITIES
   :decided_by: DEC_ADR_050

   A screen is answered from a read of the machine that was made before the tap, and says how old that is.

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

When it goes wrong
------------------

- The watcher does not run, or runs another build: the web agent scans for itself, and the first screen says so of the watcher as before.
- The Mac is so busy that no new read comes: the last one is shown with its age, "Stale" from fifteen seconds on. Where none was
  made for two minutes, a request is refused after fifteen seconds, and the app asks again.
- Something was done at the keyboard: the screens show what was before it until the watcher looks again, and say its age.
- A read fails: each request says so, what is on the screen stays with its age, and the thread tries again after five seconds.
- A window does not answer: its task stands as its record has it, and nothing else waits.
