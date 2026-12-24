``oracle/speech``
=================

.. comp:: ``oracle/speech``
   :id: COMP_ORACLE_SPEECH
   :part_of: SUB_ORACLE
   :uses: COMP_CORE_SPOKEN, COMP_ORACLE_EXCHANGE

   **Owns:** turning a recording into text (:need:`DEC_ADR_045_D23`,
   :need:`DEC_ADR_045_I11`). ``recording`` takes one form alone: WAV, one channel, 16 bits,
   16000 a second, two minutes and 4 MB at most, written anew from its samples. ``Listener``
   tells silence first, by how loud the sound is, since a speech model writes whole sentences
   over silence; then it has the rest written down, one at a time on the Mac, through
   ``Transcriber``, the port a host fills (``patterns.rst#gof.adapter``). ``Hearings`` works
   beside the request that asked and keeps each text for ten minutes. Whether an answer can be
   spoken here at all is the port's ``ready``, which the page, and the watcher before it
   offers a question aloud, ask each time.

   **Never does:** keep a sound; say what a text means (``core/spoken`` does); import
   ``hosts/``.
