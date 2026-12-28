Alerts, wired
=============

.. comp:: ``cli/alerts_wiring``
   :id: COMP_CLI_ALERTS_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_027_B237, DEC_ADR_045_I18B
   :uses: COMP_ORACLE_ALERTS, COMP_ORACLE_PUSH, COMP_ORACLE_DEVICES, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_NOTIFY, COMP_ORACLE_HOSTCARDS

   **Owns:** what the commands need of the devices' alerts, put together once: the book of
   subscriptions whose every ending leaves its line in the audit log, with the device's name;
   how the paired devices stand, and whether an alert reaches one, for ``questions.filed`` and
   the watcher's questions; doctor's row ``oracle alerts`` with its words; and ``unheard``, how they stand while they reach no device, for the first screen's card (:need:`DEC_ADR_045_I27B`). For the app it fills ``oracle/ownalerts``'s port
   ``AlertDesk`` over the same book: whether this Mac can send any, how one device stands, on, off, and a test that goes to that device
   and no other, by the notifier that sends all of them. It gives facts, and the feature has the words.

   **Never does:** decide what a device's standing is (``oracle/alerts`` does), or let a line that
   cannot be written cost what it is about.
