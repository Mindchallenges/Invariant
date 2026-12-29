The Settings screen's half in the engine
========================================

The engine's half of the plug-in ``oracle-settings``: the settings, a waiting task's model and effort, the alerts of the device
in hand (:need:`DEC_ADR_045_I18`, :need:`DEC_ADR_045_I18B`), a project's house rules and the trusted devices (:need:`DEC_ADR_045_I19B`).

.. mermaid::

   flowchart LR
       MAIN["cli/main: _ORACLE_FEATURES"]:::component --> S["oracle/settings"]:::component
       S --> M["oracle/taskmodel"]:::component
       S --> A["oracle/ownalerts"]:::component
       S --> B["oracle/rulebook"]:::component
       S --> P["oracle/phones"]:::component
       S --> T["oracle/settingturns"]:::component
       B --> T
       P --> T
       M --> R
       B --> R
       P --> R
       B --> W["oracle/rulewords"]:::component
       T --> R["oracle/signedruns"]:::component
       M --> READS["oracle/reads"]:::component
       CM["cli/model_choices"]:::component -. "fills EntryDesk" .-> M
       CA["cli/alerts_wiring"]:::component -. "fills AlertDesk" .-> A
       CW["cli/setting_wiring"]:::component -. "fills Ports" .-> S
       CR["cli/rule_wiring"]:::component -. "fills RuleDesk" .-> B
       CD["cli/device_wiring"]:::component -. "fills DeviceDesk" .-> P

.. comp:: ``oracle/settings``
   :id: COMP_ORACLE_SETTINGS
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_SETTINGS, COMP_CORE_SETTINGS_VALUES, COMP_CORE_SETTINGS_WORDS, COMP_CORE_ACCEPTED, COMP_CORE_PLAINWORDS, COMP_DOMAINS_SETTINGS, COMP_DOMAINS_SETTINGREAD, COMP_DOMAINS_SETTINGPLACES, COMP_ORACLE_SETTINGTURNS, COMP_ORACLE_TASKMODEL, COMP_ORACLE_OWNALERTS, COMP_ORACLE_RULEBOOK, COMP_ORACLE_PHONES, COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS

   **Owns:** the feature's entry: its contribution, which is the routes of all its modules, the screens ``settings``, ``model``, ``devices``, ``rules`` and
   ``rule``, and "Change model or effort" on a stop. And of the settings the rows of a project and of this Mac, one setting whole, and how a change of
   one is planned and worded. Every project is resolved for each look, once for all its rows,
   from its files as they are then (:need:`DEC_ADR_050_D7`); one that cannot be read says so on its own button.
   ``DOORS`` are the six rows that stand on no
   setting. "Alerts on this device" has a sheet of its own in the app and says "On" or "Off" for the device that asks; the three of the house rules
   lead to the project's ``rules``, "Trusted devices" to ``devices``, "Passkeys that can sign" to the feature ``oracle-signing``'s screen. Each but the
   alerts has a sheet here too, under a key that begins with ``door.``, for an app built without its screen: what it is, that it is done at
   the Mac, and the lines to run there.

   How many tasks are under way in a project it asks through ``Ports.under_way``, for ruling 44's warning: a number, or nothing where nobody can tell.

   Its first sentence says whether anything there is the user's call: a setting on this Mac
   that is looser than they allowed (``Ports.waits``) is named with what it was and is, and
   its row never stands behind "<n> more".

   **Never does:** write a setting: it begins the one command that does.

.. comp:: ``oracle/settingturns``
   :id: COMP_ORACLE_SETTINGTURNS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_CONTRACT

   **Owns:** what every subject of the feature shares of a change (:need:`DEC_ADR_045_I18B`): the four routes under ``/settings`` its turns go by (``FOLLOWED``), whichever plan gave the turn, and,
   as every subject is above it, the two sentences that more than one of them says: that nothing is asked and nothing changes by itself, and that a
   project is gone. The turns themselves are :need:`COMP_ORACLE_SIGNEDRUNS`'s since :need:`DEC_ADR_045_I26C`.

   **Never does:** follow a change, or know what kinds there are.

.. comp:: ``oracle/taskmodel``
   :id: COMP_ORACLE_TASKMODEL
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_READS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_DOMAINS_SETTINGS

   **Owns:** the screen :ref:`"A task's model and effort" <oracle-app-task-model>`: which task a stop's key names, which were joined into it and
   whether it can still be changed, its two lists in words, and the plan of a change, which runs ``queue model``. What it asks outside is its port ``EntryDesk``, an Adapter's
   (``patterns.rst#gof.adapter``), which :need:`COMP_CLI_MODEL_CHOICES` fills: the entry as it is now, the choices, and what one of them would need.

   **Never does:** know which model is bigger; read or write the queue.

.. comp:: ``oracle/ownalerts``
   :id: COMP_ORACLE_OWNALERTS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES

   **Owns:** the alerts of the device that asks: how they stand, turning them on and off, a test, what its row in the settings
   says, and every sentence about them that is not the browser's to say. What it asks outside is its port ``AlertDesk``, an Adapter's (``patterns.rst#gof.adapter``), which
   :need:`COMP_CLI_ALERTS_WIRING` fills over the one book of subscriptions.

   **Never does:** say anything of another device; say what only the browser knows.

.. comp:: ``oracle/rulebook``
   :id: COMP_ORACLE_RULEBOOK
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_RULEWORDS, COMP_ORACLE_SETTINGTURNS, COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_CORE_ERRORS, COMP_CORE_SIGNING, COMP_DOMAINS_SETTINGS

   **Owns:** a project's house rules as :doc:`the app shows them </architecture/interfaces/oracle-app/house-rules>`: the list by topic with
   what the user changed, one rule whole with what may be done to it and why not, the lines of a file that break it, and the plan of every
   change. A plan is checked here for what a person can put right on the phone (no such file, a rule that does not look at it, a pass that is there
   already) and made by the desk; that nobody can tell which lines break a rule is told apart from no line doing so. Then it is an ``Offered`` like any other. What may be done to a rule is one
   entry each of ``ACTS``: what has to be filled in, what can go wrong by itself, why what was picked is not open, the look at its file, how it was and
   becomes, and what is said at its end. Everything else asks the entry and no act by name. What it asks outside is its port ``RuleDesk``, an Adapter's
   (``patterns.rst#gof.adapter``), which :need:`COMP_CLI_RULE_WIRING` fills. The desk gives facts, among them why a command would be refused.

   The desk is told beforehand whose books are asked for (``expects``), so that it can begin with all of them at once.

   **Never does:** read a ruleset, judge whether one may be changed, or word anything.

.. comp:: ``oracle/rulewords``
   :id: COMP_ORACLE_RULEWORDS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_CONTRACT, COMP_DOMAINS_SETTINGREAD, COMP_DOMAINS_SETTINGS

   **Owns:** every sentence, title and name the Mac says of a house rule in the app, from the facts ``oracle/rulebook`` has: how it holds, who checks it, where, since when, what is
   different about it, what each act is and means for how the rule holds now, how it was and how it becomes, each reason a change cannot be made with what to do about it, and
   the warning of :ref:`ruling 44 <adr-045-ruling-44>`. Tables, and functions over them; ``ROWS`` has an entry for each of the four rows under "Change it", with
   why it cannot be done to a rule.

   **Never does:** put an id, a path of the rules' file or a command into a sentence: they are technical details.

.. comp:: ``oracle/phones``
   :id: COMP_ORACLE_PHONES
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_SETTINGTURNS, COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_CORE_SIGNING, COMP_CORE_ERRORS, COMP_DOMAINS_SETTINGREAD

   **Owns:** the trusted devices as :doc:`the app shows them </architecture/interfaces/oracle-app/trusted-devices>`: this one first, when each was last here, the permissions given from
   one and taking one back, and who can sign, counted. One more is the plan that asks for the passkey, one less the one that does not. The link and the code
   for a new device are read out of the run that made them, for the device that began it and while they work. What it asks outside is its port ``DeviceDesk``, an
   Adapter's (``patterns.rst#gof.adapter``), which :need:`COMP_CLI_DEVICE_WIRING` fills.

   **Never does:** keep a code or a link; say anything of the alerts (``oracle/ownalerts`` does); write the store of the devices.

.. comp:: ``oracle/signedruns``
   :id: COMP_ORACLE_SIGNEDRUNS
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_SIGNING, COMP_CORE_ERRORS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES

   **Owns:** a change begun from the page, from its turn to its end, for every feature that has one: what was shown, the command it begins, and how it stands. That command may wait for the passkey, and is a
   Command (``patterns.rst#gof.command``). The command is told its run's number in its
   environment and files its request with it, so the page finds its own request and nobody is
   notified of what they are looking at. One run at a time for a device. Nobody signs within
   three minutes, or "Go back" is tapped: the request is declined and the command ends. Each
   run is written in the audit when it begins and when it is over, under the name of what it is and with the name of the device, which is kept with the run, since the device may be gone by then: whoever begins one says
   what it is (``named``), and of what where that is a project's (``row``) (:need:`DEC_ADR_045_I27B`), and the settings and who can sign have their runs apart. Whoever begins one can have something ready for as long as it runs: ``before`` is
   called right before the command starts, and only where one starts, and ``after`` once it is over, or never started. ``Requests``, the signing
   requests of this Mac, is a Repository's port (``patterns.rst#enterprise.repository``) that
   ``core/signingstore`` fills; ``Process``, the program while it runs, is an Adapter's
   (``patterns.rst#gof.adapter``), filled by ``Subprocess``.

   **A turn** is a seal over the device, the plan's digest and how many changes the device has begun, so a second tap begins nothing. ``Turns.offer`` keeps an ``Offered``, a change as it was shown, and
   gives its turn; four endpoints begin it, say how it stands, take the passkey's answer and go back. Which routes those are, what they answer, what is said while the command does its work, what of a yes whose turn is not known, which began nothing, and what of a change nobody knows any more, a feature brings as its ``Followed``
   (:need:`DEC_ADR_045_I26C`); so each has its own, and none a second mechanism. It says who may sign on this page, or why nobody can. What a change is called, and what is said of it at its end, is the ``Offered``'s; a "Go back", a late
   one and one with no reason given are worded here, alike for all. What an ``Offered`` has to have ready while its command runs is its ``before`` and ``after``. ``run_of`` gives a feature the run a turn began, for what its command
   answered and nobody else is told (:need:`DEC_ADR_045_I19B`).

   **Never does:** take a command from the page; verify a signature; plan a change, or know what kinds there are.
