``cli/signed_entries``
======================

.. comp:: ``cli/signed_entries``
   :id: COMP_CLI_SIGNED_ENTRIES
   :part_of: SUB_COMMAND_LINE

   **Owns:** ``CliEntryModels`` (ADR-037 increment 7,
   :need:`DEC_ADR_037_D23`, :need:`DEC_ADR_037_D28`), the Adapter that
   implements ``domains/queue.EntryModels``: the model line from the user
   config's ``signing`` block over the host's defaults
   (``cli/main.host_model_line``), the forbidden list
   (``cli/main.host_forbidden_models``), the project's identity
   (``core/identity``'s key, else its main checkout's folder), ``sign``
   through ``domains/signing.RulingSigning`` over the signing home with the
   seams ``cli/main`` offers the signed route (``_signing_clock``,
   ``_signing_sleep``, ``_signing_announce``), and ``verify`` through
   ``core/signing.verify_record`` with this machine's signers;
   ``NotSigned``, the refusal of a wait that ended unsigned, carrying the
   request; ``refusal``, the document a queue command prints for it. Since
   increment 8 (:need:`DEC_ADR_037_D31`): ``sign`` raises
   ``core/signing.SigningDeclined`` for a request declined on the page, and
   ``refusal`` prints it as ``refused: "declined"`` with the note, by the document and the
   sentence every command shares (``cli/main``). Since ADR-045 increment 18
   (:need:`DEC_ADR_045_I18B`): the host's effort levels (``efforts``); a request filed by a
   run of the oracle's page carries the run's number and is not announced; and ``sign`` asks
   the queue once more, after the signature is there and before it is spent, whether the entry is
   still what was signed. Since increment 26 (:need:`DEC_ADR_045_I26C`) it hands the queue's use case the project's own route with the facts others are measured by, beside the model line

   **Never does:** decide that an entry needs a signature
   (``core/modelline`` and ``domains/queue`` do); write the queue; ask at a
   terminal
