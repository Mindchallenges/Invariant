A house rule is changed
=======================

.. func:: A house rule is changed
   :id: FUNC_APP_HOUSE_RULE
   :uses: COMP_ORACLE_RULEBOOK, COMP_ORACLE_SETTINGTURNS, COMP_ORACLE_SIGNEDRUNS, COMP_CLI_RULE_WIRING, COMP_CLI_RULING_COMMIT, COMP_CLI_GUIDELINES, COMP_DOMAINS_GUIDELINES, COMP_DOMAINS_CHECKOUTWRITE, COMP_APP_SETTINGS
   :decided_by: DEC_ADR_045_I19, DEC_ADR_045_I19B, DEC_ADR_032_D7

   A rule gets a pass, holds looser or harder, gets other words or places, is removed, or is new: from the app, with the user's passkey,
   by the command an agent would propose, and committed on its own.

What each screen says is :doc:`/architecture/interfaces/oracle-app/house-rules`. How a plan becomes a turn and a run is followed is
:doc:`a-setting-is-changed`; this page has what is a rule's own.

.. mermaid::

   sequenceDiagram
       actor U as You
       participant P as The app
       participant B as oracle/rulebook
       participant D as cli/rule_wiring
       participant C as invariant guidelines
       participant G as The project's main checkout
       U->>P: Change its words, and why
       P->>B: POST /rulebook/plan, with each pause in typing
       B->>D: plan: what would be written, by whom, today
       D-->>B: the exact lines, their digest, or why not
       B-->>P: how it was, how it becomes, the lines, the warning, a turn
       U->>P: Sign and save
       P->>B: POST /settings/apply, with the turn
       B->>D: plan again: is it still what was shown?
       B->>D: before: the words into a private file
       B->>C: amend, --to, --commit, --if-plan
       C->>G: can it be written there now, and can every page be made of it?
       C->>P: a request, found by the run's number
       U->>P: Use my passkey
       C->>G: can it still? then the log, the rules, their pages, one commit
       C-->>B: written
       B->>D: after: the private file is gone
       B-->>P: "The rule has your words now."

What is asked, and when
-----------------------

1. **The list and one rule** are read from the project's main checkout, never from a task's own copy: what is changed here is what the next
   task begins with.
2. **A plan** is made by the same planners the commands have, so the lines that are shown are the lines that are written. It is made with
   the name of the passkey's owner and today's date, since both are in the entry. Midnight makes it another one, and so does any change of
   the rules: "Something changed since this was shown. Nothing was written. Look again first."
3. **What a person can put right on the phone** is found before anything is asked: no such file, a file the rule does not look at, a pass
   that is there, a place that cannot be read as one. What only the Mac can put right (a change nobody kept, a merge under way, the
   documents held by a task, a page that cannot be made of the rules as they would be) is found then too, and asked again by the command, before the request and once more when the signature is
   there.
4. **What was said of a pass for one line** is in the turn's digest too: its text and the numbers it stands on. Where the file moved meanwhile, what was shown
   is not so any more, and the sheet says it anew.
5. **The warning of a task under way** is worked out with each plan and is in the turn's digest. The rules a task was begun by are pinned in
   its pipeline; once its branch takes in other ones its evidence is owed again (:need:`BUG_220`), which is what the warning says.

What is written
---------------

``cli/ruling_commit`` writes it (:need:`COMP_CLI_RULING_COMMIT`): one commit in the project's main checkout, and where its rules are kept in a store two, the store's first: the record in ``signed-rulings.jsonl`` beside the rules, the rules with ``ruled`` and ``signed: <record>``,
and every page ``guidelines render`` makes of them, the block in the agents' instructions among them. So the next task finds rules, pages
and instructions that agree, and ``guidelines.user_rules_ruled`` finds each ruling with its record.

When it goes wrong
------------------

- **Git refuses the commit:** every file is as it was, the log too, and the screen says that it could not be changed. Where the store had taken its
  part already, it is taken back by a commit of its own. The signature is used up: the change is signed anew.
- **The web agent begins anew while a command waits:** the command waits on, and its request, which no page is looking at any more, has a
  card like any other. A signature there is still taken; without one the command gives up by itself. The app says that it does not know the
  change any more.
- **Somebody else changed the rules first:** the command refuses the plan, and the app shows the sheet with what was typed, looked at anew.
- **The page has no secure connection, or no passkey:** the sheet gives the line for the Mac. For new words that line names a file the user
  writes there.
