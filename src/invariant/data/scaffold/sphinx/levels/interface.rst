{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence who or what meets the system here, and by which means: a
   command, a file, a page or a protocol.

What it takes and what it answers
---------------------------------

Replace the drawing and the table with the real ones: a row for each thing that
can be asked here.

.. mermaid::

   flowchart LR
       OUTSIDE["What is outside"]:::external -- "what it sends" --> THIS(("This interface")):::interface
       THIS --> PART["The component behind it"]:::component

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - It takes
     - It answers
     - It refuses
   * - What is asked
     - What comes back
     - What is not allowed, and what is said then
