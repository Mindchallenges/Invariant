invariant memory
================

::

   invariant memory check           Validate schema, links, index currency, dupes,
                                    privacy. Exit 1 on any failure.
   invariant memory write <name> --type <t> --description <d> [--body-file <f>]
   invariant memory index           Regenerate the index from the directory.
   invariant memory dedup           Report candidate duplicate pairs.
   invariant memory link-check      Report dead [[links]].

.. comp:: The memory commands
   :id: COMP_CMD_MEMORY
   :part_of: COMP_CLI_MAIN

   The command group for the memory directory's checks and index; each
   command's contract is in this section.
