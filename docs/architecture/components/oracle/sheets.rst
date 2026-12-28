What a command is on a sheet
============================

.. comp:: ``oracle/sheets``
   :id: COMP_ORACLE_SHEETS
   :part_of: SUB_ORACLE
   :uses: COMP_ORACLE_RECOMMEND

   **Owns:** what a sheet holds beside its words, whoever words it (:need:`DEC_ADR_045_I27B`). ``step_key`` is what an ``invariant`` command goes by: ``tests``, ``merge``, ``close``. ``copy_line`` is the line as it can be pasted, or a comment that says it cannot where a variable is masked. ``command`` puts together a ``Command``: the line,
   where it runs, its folder, what is added to its environment, the line a terminal is opened with, and the names of what goes. ``reason`` is what an ended command said of itself, its own message or its last line, for whoever finds a sentence for it.
   ``DESTRUCTIVE`` and ``ENDS`` name the steps that take something away, and the one that ends a program.

   **Never does:** say a word of a page: a title, a question, a button or a sentence are ``oracle/stepwords``' and ``oracle/deedwords``', and ``oracle/panel``'s for as long as the old page is there; run, confirm or record anything.

How it works
------------

.. mermaid::

   flowchart LR
       WA["oracle/webactions: confirm, run, record"]:::component -- "Wording: step, chain, attach, sent_back, told" --> SW["oracle/stepwords: the app's"]:::component
       WA -- "the same" --> P["oracle/panel: the old page's"]:::component
       SW --> S["oracle/sheets"]:::component
       P --> S
       WA -- "reason" --> S
       S --> R["oracle/recommend: the commands"]:::component

``Command`` is a value object (``patterns.rst#domain.value-object``). The rest are functions and name none.
