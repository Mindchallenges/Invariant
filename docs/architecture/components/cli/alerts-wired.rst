Alerts, wired
=============

.. comp:: ``cli/alerts_wiring``
   :id: COMP_CLI_ALERTS_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_027_B237
   :uses: COMP_ORACLE_ALERTS, COMP_ORACLE_PUSH, COMP_ORACLE_DEVICES, COMP_ORACLE_WEBACTIONS

   **Owns:** what the commands need of the devices' alerts, put together once: the book of
   subscriptions whose every ending leaves its line in the audit log, with the device's name;
   how the paired devices stand, and whether an alert reaches one, for ``questions.filed`` and
   the watcher's questions; and doctor's row ``oracle alerts`` with its words.

   **Never does:** decide what a device's standing is (``oracle/alerts`` does), or let a line that
   cannot be written cost what it is about.
