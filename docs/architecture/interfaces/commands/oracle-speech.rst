invariant oracle speech
=======================

Answering a question by speaking needs a program and one model on the Mac. This group is the
only thing that fetches either (:need:`DEC_ADR_045_D23`, :need:`DEC_ADR_045_I11`).

::

   invariant oracle speech install [--model turbo|small]
       Name every file with its size, its origin and its licence, ask, then fetch.
       No is the answer unless it is yes, and a run with no terminal fetches
       nothing. A file is kept only if its size and its SHA-256 are those in the
       code. `turbo` is the large model, 574 MB; `small`, 190 MB, hears a little
       less well and answers in about half the time. Without --model a Mac with
       Apple's chip gets `turbo`, one with an Intel chip `small`. One model at a
       time: another takes its place. After an install one sentence is timed,
       and a Mac that needs more than 15 seconds for it is told so.
   invariant oracle speech status [--json]
       Whether it is installed, and where.
   invariant oracle speech remove
       Delete what was installed, after asking at a terminal.

The program is ``whisper-cli``, of whisper.cpp: one that is on the Mac already is used; for
Apple's chips Homebrew installs it; for an Intel Mac, for which Homebrew has none ready, it is
built from its published source in ``~/.invariant/speech/`` and installs nothing else.
``invariant doctor`` names what is there. The page reads a question aloud with the device's own
voice and needs none of this.
