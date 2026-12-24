``data/docs_reader``
====================

.. comp:: ``data/docs_reader``
   :id: COMP_DATA_DOCS_READER
   :part_of: SUB_SHIPPED_DATA

   **Owns:** ``driver.py``, one file of the standard library and Sphinx alone, run by a
   project's own Python on a copy of its documents (:need:`DEC_ADR_045_D9`,
   :need:`DEC_ADR_045_I20`). It builds with the project's ``conf.py`` and the HTML builder and
   writes each page as data: body and table of contents, the book in reading order, the
   needs, the pictures, and every warning. ``said.json`` is written last, so a folder without
   it is a build that was cut off. PlantUML is drawn here, twice, with
   ``plantuml-light.puml`` and ``plantuml-dark.puml``, made from the app's colours.

   **Never does:** import invariant, which is not installed there; write in the source folder;
   make anything safe to show (``oracle/documents/tree`` does).
