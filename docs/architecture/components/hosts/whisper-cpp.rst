``hosts/whisper_cpp``
=====================

.. comp:: ``hosts/whisper_cpp``
   :id: COMP_HOSTS_WHISPER_CPP
   :part_of: SUB_HOSTS
   :uses: COMP_CORE_SPOKEN

   **Owns:** writing speech down with whisper.cpp on this Mac (:need:`DEC_ADR_045_D23`,
   :need:`DEC_ADR_045_I11`): ``WhisperCpp`` runs ``whisper-cli`` with a model that lies here,
   at low priority, with four threads at most and for a minute at most. It has the shape of
   ``oracle/speech.Transcriber``, an Adapter (``patterns.rst#gof.adapter``) the CLI hands in.
   The sound goes in on standard input and the text comes back as JSON, so nothing is written
   to the disk. The model finds the language itself; one that is none of those asked for is
   heard again in the likeliest of them. What a model writes over noise is left out.

   **Never does:** fetch or install anything (``cli/speech_install`` does); keep a sound;
   import ``oracle/``; judge what was said.
