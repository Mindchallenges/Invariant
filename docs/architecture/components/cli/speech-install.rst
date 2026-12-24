``cli/speech_install``
======================

.. comp:: ``cli/speech_install``
   :id: COMP_CLI_SPEECH_INSTALL
   :part_of: SUB_COMMAND_LINE
   :uses: COMP_CORE_HOME, COMP_CORE_SPOKEN, COMP_CLI_PROMPTS, COMP_HOSTS_HOMEBREW

   **Owns:** ``invariant oracle speech`` (:need:`DEC_ADR_045_I11`): ``Speech`` installs the
   program ``whisper-cli`` and one model under ``<invariant home>/speech/``, says what is
   there and removes it. Every file is named with its origin, size and licence before
   anything is fetched, and the answer is no unless it is yes. What arrives is kept only if
   its size and its SHA-256 are those in the code. ``Program`` is a Strategy
   (``patterns.rst#gof.strategy``): one that is on the Mac is used; for Apple's chips
   Homebrew has it ready; for an Intel Mac it is built from its source in invariant's own
   folder.

   **Never does:** run unasked: this is the only code that fetches either.
