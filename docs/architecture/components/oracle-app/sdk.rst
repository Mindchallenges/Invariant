The app's SDK
=============

.. comp:: ``oracle-app/src/sdk``
   :id: COMP_APP_SDK
   :part_of: SUB_ORACLE_APP
   :uses: COMP_APP_ENTITIES, COMP_APP_USE_CASES, COMP_APP_ADAPTERS, COMP_APP_UI

   **Owns:** all a plug-in may import of the host, version 0.12.0
   (:need:`DEC_ADR_045_D14`, :need:`DEC_ADR_045_I4`). What a screen reads again and again is asked with ``reader.again``, and is then drawn at once when the screen is opened again (:need:`DEC_ADR_050_D10`). ``definePlugin`` takes what a feature
   contributes: tabs, screens, each saying which tab is lit on it, blocks beside a
   document, and sheets on a project's screen (``projectSheets``, :need:`DEC_ADR_045_I26D`): the screen draws a button for each, in the registry's order (``ProjectSheetButtons``), and the one that is open
   (``OpenProjectSheet``), and knows none of them. It has a door for each layer, or a plug-in's inner layers would point outward
   through it: ``sdk/entities``, ``sdk/use-cases``, ``sdk/adapters`` and ``sdk`` itself for
   the screens and the entry. ``oracle-app/README.md`` lists what is lent. A ``Field`` takes ``marks``, the words of what was typed that were
   refused: it marks each place they stand and names them for a screen reader. With ``whole`` it cuts nothing that is pasted and says how many letters are too many,
   for words whose end must not be lost unseen (:need:`DEC_ADR_045_I26C`); ``useRoomBeside`` takes from how many pixels on there is room, where two columns are not all (:need:`DEC_ADR_045_I24B`).

   A ``Sheet`` takes a ``foot``, buttons that stay in view while the rest scrolls (:need:`DEC_ADR_045_B287`).

   **Never does:** take a card, a count or an action on a stop: those are filled in the
   engine, which alone can order them (:need:`COMP_ORACLE_SLOTS`).

What may be imported, by whom:

.. mermaid::

   flowchart LR
       APP["app/: puts it together"] --> REG["plugins/registry.ts"]
       REG --> ENTRY["a plug-in's index.ts"]
       ENTRY --> UI["its ui/"]
       UI --> AD["its adapters/"]
       AD --> UC["its use-cases/"]
       UC --> EN["its entities/"]
       UI --> S0["sdk"]
       AD --> S1["sdk/adapters, sdk/use-cases"]
       UC --> S2["sdk/use-cases"]
       EN --> S3["sdk/entities"]

A plug-in never imports another one, and only ``registry.ts`` imports a plug-in, by its entry.
The same lines hold in the engine, where a feature's half is handed to the host as a
``Contribution``. ESLint holds them as the app is written; the project's map of plug-ins holds
both halves at every landing (:doc:`plug-ins`).
