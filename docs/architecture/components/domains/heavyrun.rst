``domains/heavyrun``
====================

.. comp:: ``domains/heavyrun``
   :id: COMP_DOMAINS_HEAVYRUN
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_046_D18, DEC_ADR_046_I5
   :uses: COMP_CORE_HEAVYTURN

   **Owns:** the program that runs while its command has the turn: started in a group of its own,
   followed by a small watcher, and ended with everything it started when the command that holds
   the turn is stopped, killed or out of time. Two ways to run it: ``captured``, for a run that is
   read and recorded, and ``as_it_is``, for ``pipeline run``.

   **Never does:** wait for the turn (it is handed the ``Holding``); read or record a result; end
   anything but the group whose number it was given when it started it.

- **The watcher** is one ``/bin/sh`` that waits on a pipe. While the holder lives it does nothing.
  When the holder says the run is over it is gone. When the pipe closes without that word, the
  holder is dead: the watcher ends the group, first asking, after 3 seconds not asking, and then
  goes itself. It keeps the lock file open until then, so the turn is free as soon as the tests
  that nobody reads any more are gone, and not while they still use every core.
- **What a run leaves behind on purpose** (a build daemon, a watch server) never holds the turn:
  the run is over when the command itself has ended, whoever still has its output open, and only
  the holder and the watcher have the lock file open.
- **At a terminal** ``as_it_is`` leaves the command in the terminal's own group, so that Ctrl-C and
  a question at the keyboard work as they always do. The watcher then ends that one process.
- **Without** ``/bin/sh`` the run goes ahead without a watcher.

No pattern of the catalogue fits the watcher: it is a process that outlives another one.
