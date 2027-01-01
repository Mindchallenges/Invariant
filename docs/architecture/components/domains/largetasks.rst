``domains/largetasks``
======================

.. comp:: ``domains/largetasks``
   :id: COMP_DOMAINS_LARGETASKS
   :part_of: SUB_USE_CASES
   :decided_by: DEC_ADR_051_D8, DEC_ADR_051_D10, DEC_ADR_051_I1
   :uses: COMP_CORE_SPACE, COMP_CORE_STORE

   **Owns:** that a conversation whose temporary folder is large is told so: a look at the folders of all
   open conversations, bounded in time, what was found, and the one sentence each of them is still owed.

   **Never does:** delete, move or open a file in these folders; know a host, a process or where a folder
   is (``OpenFolders`` answers); read a disk (``Scales`` does); decide when a look is due (``oracle/spacestep``
   does); type into a window.

- **Two ports of its own** (``patterns.rst#enterprise.dependency-injection``), one for each role. ``OpenFolders``: which conversations are open, and
  the folders of one, as far as the time it is given lasts (``Own``, a value that says whether these are all). ``Scales``: what some folders measure, given how long that may take. ``cli/space_wiring`` fills them with
  ``hosts/claude_code_folders`` and ``hosts/disk``.
- **What it keeps** (``patterns.rst#enterprise.repository``) is ``storage/open-folders.json`` in invariant's own folder, which the user alone may
  read: for each conversation over the limit how much its folder holds, whether that look was finished, and how far it was told. One at or
  under the limit is not in it. It holds ids and numbers, and no path and no name.
- **A look** takes at most 5 seconds a conversation, finding its folders and measuring them together, and 5 minutes in all. What it did not come to, or could measure nothing of in its time, keeps what was known of it.
- **One look at a time,** whoever began it: it holds a lock (``locks/looking.lock``), and one that finds it held ends with nothing done.
- **Asked at every step of a conversation** (``news``), so it reads one small file, no setting and no folder, and takes the lock only when
  there is something to say.
