The comparison of today's page with the app
===========================================

.. comp:: ``tests/oracle_parity``
   :id: COMP_ORACLE_PARITY
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_PANEL, COMP_ORACLE_WEBPAGE, COMP_ORACLE_WEB, COMP_ORACLE_FRONTDOOR, COMP_ORACLE_WEBACTIONS, COMP_ORACLE_CONTRACT

   **Owns:** what today's page can do, read out of its code, and the table that says where the app does each of it (:need:`DEC_ADR_045_I27B`). ``collected`` answers the names of each group; ``Place`` is an entry; ``wrong`` holds the two to each other by name and looks up whatever an entry names: a route in the contract, a screen in the app's entries, a component,
   a name in a module, a sentence, a test, a decision. ``owed`` is what is still to come. The entries stand in four files beside it, ``tests/parity_door.py``, ``_lines``, ``_tasks`` and ``_rest``, each the owner of whole groups. ``tests/parity_unread.py`` lists every table and word of ``panel`` that is not collected, with why not, and ``unread`` holds that list to the code.
   It stands with the tests, since nothing that is shipped asks it.

   **Never does:** run the page or the app: the fifteen items do that, in ``tests/test_oracle_parity_*.py``; hold a name of today's page that was not read from it.

How it works
------------

.. mermaid::

   flowchart LR
       PAGE["web, webpage, frontdoor, panel, webactions, talk, signing"]:::component -- "syntax tree, script, tables" --> C["collected"]:::component
       L["parity_door, _lines, _tasks, _rest"]:::component -- "TABLE" --> M["merged: one owner a group"]:::component
       C --> W["wrong"]:::component
       PAGE -- "every table and word" --> U["unread"]:::component
       N["parity_unread: why it is not collected"]:::component --> U
       C --> U
       U --> T
       M --> W
       W -- "looks up" --> APP["the contract, the app's sources, the modules, the tests, the decisions"]:::component
       W --> T["test_oracle_parity: red by the thing's name"]:::component

A collector reads one form of the code. Where that form changes, its own test says so: each group has names it is known to have. The page's script is a text and no module, so its taps, its screens and its addresses are found by how they are written there.

When the old page is deleted (:need:`DEC_ADR_045_I27C`) the collectors go with it. The right-hand side stays as the list of what the app must have. Until then the address of the old page, ``/old``, is one of the paths, and stands beside the app.
