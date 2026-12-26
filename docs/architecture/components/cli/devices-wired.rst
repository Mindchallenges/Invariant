Trusted devices, wired
======================

.. comp:: ``cli/device_wiring``
   :id: COMP_CLI_DEVICE_WIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_045_I19B
   :uses: COMP_ORACLE_DEVICES, COMP_ORACLE_PHONERULES

   **Owns:** what the app's trusted devices ask of this Mac, the filling of ``oracle/phones``'s port ``DeviceDesk`` (an Adapter,
   ``patterns.rst#gof.adapter``), ``PairedDevices``: the devices, the permissions given from one, the number that takes one back and what
   became of that, and how a code stands, by its id. It gives facts, and the feature has the words.

   **Never does:** ask for a passkey; know a code.

.. comp:: ``cli/device_pairing``
   :id: COMP_CLI_DEVICE_PAIRING
   :part_of: SUB_COMMAND_LINE
   :decided_by: DEC_ADR_008_D3, DEC_ADR_045_I19B
   :uses: COMP_ORACLE_DEVICES, COMP_DOMAINS_SIGNING, COMP_CORE_SIGNING, COMP_CORE_SIGNINGSTORE, COMP_CORE_HOME

   **Owns:** ``oracle web pair``: the code, its link and what both print; and with ``--to`` the request before it, what it says and warns
   of, the record in this Mac's own log of signed rulings, and only then the code. A Mac with no address in the private network is refused
   before anybody is asked.

   **Never does:** put the code or the link into a request, a record or a line of the audit; make a code before the signature is there.
