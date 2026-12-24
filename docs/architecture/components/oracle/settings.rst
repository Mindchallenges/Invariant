The Settings screen's half in the engine
========================================

.. comp:: ``oracle/settings``
   :id: COMP_ORACLE_SETTINGS
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_SETTINGS, COMP_CORE_SETTINGS_VALUES, COMP_CORE_SETTINGS_WORDS, COMP_CORE_ACCEPTED, COMP_CORE_PLAINWORDS, COMP_DOMAINS_SETTINGS, COMP_DOMAINS_SETTINGREAD, COMP_DOMAINS_SETTINGPLACES, COMP_ORACLE_SIGNEDRUNS, COMP_ORACLE_CONTRACT, COMP_ORACLE_ROUTES, COMP_ORACLE_SLOTS

   **Owns:** the engine's half of the plug-in ``oracle-settings`` (:need:`DEC_ADR_045_I18`):
   seven routes, the rows of a project and of this Mac, one setting whole, and a change as
   the page plans it and follows it. Every project is resolved once for all its rows and
   again when one of its files changed; one that cannot be read says so on its own button. A
   ``turn`` is a seal over the device, the plan's digest and how many changes the device has
   begun, so a second tap begins nothing. ``DOORS`` are the six rows that stand on no
   setting. "Alerts on this device" leads to today's page at its Settings, and "Passkeys that can
   sign" to the feature ``oracle-signing``'s screen; but for the alerts each has a
   sheet of its own, under a key that begins with ``door.``: what it is, that it is done at
   the Mac, and the lines to run there.

   Its first sentence says whether anything there is the user's call: a setting on this Mac
   that is looser than they allowed (``Ports.waits``) is named with what it was and is, and
   its row never stands behind "<n> more".

   **Never does:** write a setting: it begins the one command that does.

.. comp:: ``oracle/signedruns``
   :id: COMP_ORACLE_SIGNEDRUNS
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_SIGNING

   **Owns:** one ``invariant`` command that may wait for the passkey, begun from the page, a
   Command (``patterns.rst#gof.command``). The command is told its run's number in its
   environment and files its request with it, so the page finds its own request and nobody is
   notified of what they are looking at. One run at a time for a device. Nobody signs within
   three minutes, or "Go back" is tapped: the request is declined and the command ends. Each
   run is written in the audit when it begins and when it is over. The settings and who can
   sign have their runs apart, and each line says which it was of. ``Requests``, the signing
   requests of this Mac, is a Repository's port (``patterns.rst#enterprise.repository``) that
   ``core/signingstore`` fills; ``Process``, the program while it runs, is an Adapter's
   (``patterns.rst#gof.adapter``), filled by ``Subprocess``.

   **Never does:** take a command from the page; verify a signature.
