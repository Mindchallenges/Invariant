``core/onelook``
================

.. comp:: ``core/onelook``
   :id: COMP_CORE_ONELOOK
   :part_of: SUB_ENGINE
   :decided_by: DEC_ADR_050_D9

   **Owns:** a *look*, one short read of many things that belong to one moment:

   - ``look()`` opens one, for the thread that opens it and for what it starts through here.
   - ``once(key, ask)`` answers a question once in it. Where no look is open it just asks.
   - ``ahead(asks)`` begins some that are needed later, side by side, and gives no answer: who needs one asks through ``once``.

   **Never does:** outlast its look; keep an error; open a look for a command that decides or changes something.

A read of the machine asks the same of a project five times over, by as many readers: where its queue lies, what its settings are, what its
backlog says. Each asks through ``once`` and none knows of the others.

- **Who opens one.** A scan, a read made of it, and a request to the app that only shows something. A look inside a look is a new one, so a scan that is made
  anew asks anew.
- **What is asked through it.** ``core/git``'s five questions about where a folder belongs (``toplevel``, ``common_dir``,
  ``main_checkout``, ``current_branch``, ``worktrees``), what :need:`COMP_ORACLE_PROJECTREADS` reads of a project,
  the filed questions (:need:`COMP_CORE_QUESTIONSTORE`), what the scan asks of the host's programs, and what the screens of settings and of a new task ask for each row or each choice: the settings'
  catalogue, the shipped agents' tiers and a project's own model, effort and route. A
  gate, a landing and a signing open no look, so there each question is asked as before.
- **An answer is handed to several,** within one look, by readers that only read. It is not kept beyond it.
- **It ends whole.** What was begun ahead is waited for, so nothing is at work once the look is over.
- **It is of its threads alone:** the one that opened it and the helpers it began. It remembers which they are, by their numbers, and forgets them when it ends, since a number is given again to a later thread. A thread that somebody starts inside a look has no part in it, also under a Python that hands
  a thread the context of the one that started it (``-X thread_inherit_context``, which a free-threaded one does by itself). So the checkpoints' threads, begun in a scan and living longer, ask anew.
- **No question waits for itself.** Who asks for an answer that is on its way waits for it, without an end of its own. That is safe because a question only ever asks others that come before it: the backlog and the queue's place ask for the
  settings, the table of programs for the host's records, and these ask for none. *What a later one must not do:* ask through ``once``, inside its own question, for itself or for one that leads back to it; or wait in a
  helper for something that only another helper will begin, since there are eight of them and all may be waiting. ``ahead`` gives no answer for that reason.

It names no pattern: it is a table of answers with the life of one call.
