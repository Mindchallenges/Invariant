A setting is changed
====================

.. func:: A setting is changed
   :id: FUNC_APP_SETTING
   :uses: COMP_CORE_SETTINGS, COMP_DOMAINS_SETTINGS, COMP_ORACLE_SETTINGS, COMP_ORACLE_SETTINGTURNS, COMP_ORACLE_TASKMODEL, COMP_ORACLE_SIGNEDRUNS, COMP_CLI_CONFIG, COMP_APP_SETTINGS, COMP_APP_USE_CASES
   :decided_by: DEC_ADR_045_D5, DEC_ADR_045_D6, DEC_ADR_045_D7, DEC_ADR_045_D8, DEC_ADR_045_I16, DEC_ADR_045_I17, DEC_ADR_045_I18, DEC_ADR_045_I18B

   One value is changed, in one project, in several or on this Mac; making it safer is free,
   and making it looser needs the user's own word: the passkey from the oracle, a typed yes at
   the Mac.

.. mermaid::

   flowchart TD
       TAP["a pick in the app"] --> PLAN["/settings/plan: what it would do, nothing written"]
       CMD["invariant config set"] --> P2["Settings.plan"]
       PLAN --> P2
       P2 --> L{"locked, and looser?"}
       L -- "no" --> W["write, then commit"]
       L -- "yes, at the Mac" --> T["a typed yes, with who and why"]
       L -- "yes, from the app" --> R["a signed run: the same command files a request"]
       R --> S["the passkey, on the same screen"]
       S --> LOG["the record goes into the log first"]
       T --> W
       LOG --> W
       W --> D["done: it holds from the next task on"]
       S -- "Go back, or three minutes" --> N["nothing is written"]

From a tap to a commit
----------------------

1. **The screen** asks ``/settings`` for a project's rows. What a value means in words, and
   which way is looser, is asked of ``core/settings``, so the page, ``config show`` and
   ``config set`` say the same.
2. **A pick, or a pause in typing,** asks ``/settings/plan``. The answer says what is there now,
   what it becomes, whether it needs the passkey, what can go wrong where the change is
   dangerous, and what each project would do. It comes with a ``turn``.
3. **"Save"** sends the turn back. The engine makes the plan again; one that is not true any
   more is refused. It then starts one ``invariant config set`` with the plan's digest, so
   there is one writer, whoever asks. A second tap on the same turn begins nothing.
4. **A looser value** makes that command file a signing request. The page finds it by the
   run's number and asks for the passkey on the same screen; there is no card and no notice
   for it, since its user is looking at it. The step itself is the host's of the app, and every
   feature with a change to sign has the same one. The signature covers the setting, both values,
   the warning and a fingerprint of each project's file, and names no project.
5. **Once the word is there,** each project's lock is taken, the plan is made once more, and
   only then is the signature used up. The record is written and committed before the file
   that rests on it, in the main checkout, on its own. Where git refuses, both files are put
   back as they were, and nothing of the change stays staged.
6. **Of several projects** a busy one is left out and named, and the others are written.

A waiting task's model and effort
---------------------------------

They go the same way, from ``/settings/task/plan`` on: one turn, one run, one signature for both. The command is
``queue model`` with the queue's digest, so an entry that started or was changed meanwhile refuses it. It asks for the
passkey where the model or the effort is bigger than the project's own, or where the model always asks. The signature
is for every task joined into the entry too, so the screen names each before it asks. It
stays with the entry, which the launch holds to it; there is no commit of a settings file, only the queue's own
(:doc:`/architecture/domains/queue`).

What stands beside the value
----------------------------

.. list-table::
   :header-rows: 1
   :widths: 34 66

   * - Allowed by
     - Kept
   * - The passkey, for a project
     - a record in ``signed-rulings.jsonl``, beside the ruleset, else beside the
       configuration; a lowered check, a freer profile and a shadowed lane also keep the
       ruling the load asks for, with ``signed``
   * - A typed yes, for a project
     - ``enforcement.rulings: setting.<key>`` with who, when, why and the value it allows
   * - Either, for this Mac's own file
     - ``~/.invariant/accepted.json``, and the record in ``~/.invariant/signed-rulings.jsonl``

When it goes wrong
------------------

- Nobody is at the terminal: ``config set`` refuses a locked change and says to name a signer
  with ``--to``.
- The page has no secure connection, or no passkey is registered for it: it says which, and
  gives the line that makes the same change at the Mac.
- A key whose files another command moves is refused, naming that command; one whose files are
  moved by hand is taken only at a terminal, with ``--files-moved``.
- A value the load would refuse is refused with the load's own sentence.
- ``docs.*`` checks a project's strict form holds, and ``config.changes_signed``, can never be
  lowered; the page shows why in place of the choices.

A change made past all of this
------------------------------

- **An agent's edit** that loosens a locked setting is refused before it is written, with both
  values and the line that asks the user (``config.rulings_by_user``).
- **At the landing** ``config.changes_signed`` compares the project's settings with those at the
  merge base, as the file lies there and as it is committed. A looser one without a new word is
  named with its line, and the work does not land.
- **The Mac's own file** passes no landing. At each look of the watcher it is compared with what
  the user last allowed. A looser value holds the chain: nothing starts by itself, no hand-over
  is claimed, ``oracle next`` says why, one notice is sent, and the line says "Your call: a
  setting on this Mac was loosened". One card on the first screen names the setting and opens
  Settings there, whose first sentence says the same. A start by the user still runs. Put back or signed, it is
  over by itself. To keep it, ``config set`` is run with the value that stands there: it asks for
  the word, from the allowed value to this one, and keeps it. The file stays as it is. A file nobody can read holds the
  chain in the same way, and every screen that speaks of it says that it cannot be checked, not that something was loosened.
- **A command that writes that file itself,** for a passkey or a linked store, tells the watch, so
  the user is not asked about what they just did.

**Left open:** changing the content of a project's own route file in place, with its checks taken
out, changes no setting and is not seen here.
