The settings on the command line
================================

.. comp:: ``cli/commands/config``
   :id: COMP_CLI_CONFIG
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_DOMAINS_SETTINGS, COMP_DOMAINS_SETTINGREAD

   **Owns:** the plug-in ``config`` (:need:`DEC_ADR_045_I17`): ``config set``
   (``changing``), which shows what changes, asks where it gets looser, with the warning
   directly above the question, and writes; and ``config show`` (``showing``), the key and
   the value a script reads, with the words the Settings screen says behind them.
   ``Typed`` is a person's yes at the keyboard.

   **Never does:** import host code (it is handed its ``Ports``); compare two values.

.. comp:: ``cli/setting_facts``
   :id: COMP_CLI_SETTING_FACTS
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_CORE_SETTINGS, COMP_CORE_MACHINES, COMP_CORE_HOME, COMP_HOSTS_CLAUDE_CODE, COMP_ORACLE_USAGE

   **Owns:** what a comparison of settings needs from the host, the user and the oracle: the
   model ladder, the forbidden models, the effort levels and what "nothing set" stands for; and what a route is
   called, in the settings' words, for every screen that names one (:need:`DEC_ADR_045_I26C`).

   **Never does:** compare.

.. comp:: ``cli/setting_wiring``
   :id: COMP_CLI_SETTING_WIRING
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_CLI_SETTING_FACTS, COMP_DOMAINS_SETTINGS, COMP_DOMAINS_SETTINGPLACES, COMP_DOMAINS_SETTINGSIGNED, COMP_DOMAINS_SETTINGREAD, COMP_DOMAINS_MACSETTINGS, COMP_DOMAINS_SIGNING, COMP_CLI_RUN_WIRING, COMP_ORACLE_SIGNEDRUNS

   **Owns:** the settings' use cases put together, for the command and for the app's Settings
   screen alike: which places the arguments name, who allows a change, and how a project's
   settings stand. The screen's own module, a plug-in's entry, is handed to ``settings_page`` by
   ``cli/main``, the composition root, and so are the desks of the feature's other subjects. ``unallowed`` gives the chain what is looser in the user's own file than
   they allowed, a sentence each. ``wrote_in_mac_file`` tells the watch what a command just
   wrote there: ``guidelines signer add`` and ``revoke``; ``store init``, ``link``, ``clone``
   and ``migrate``; and ``init`` where it links a store. A list that cannot be read is said
   and undoes nothing.

   **Never does:** hold a rule of its own.

.. comp:: ``cli/setting_allowing``
   :id: COMP_CLI_SETTING_ALLOWING
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_CORE_SETTINGS_WALK, COMP_CORE_SETTINGS, COMP_CORE_QUESTIONNAIRE, COMP_CORE_RULINGS, COMP_DOMAINS_SETTINGPLACES, COMP_CLI_PROMPTS

   **Owns:** what ``configure`` asks before it loosens a locked setting: one question for all
   that is locked among the answers, before anything is written, and the yes kept beside the
   values. A run that may not ask writes none of it and names the command that asks for the
   passkey.

   **Never does:** ask while ``init`` writes a project's first configuration.
