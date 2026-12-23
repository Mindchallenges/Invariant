{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   **Owns:** say what this part alone is responsible for.

   **Never does:** say what it leaves to others. This is the line that keeps
   two parts from growing the same responsibility.

   **Uses:** name the parts it calls, and link them with the option ``:uses:``.

How it works
------------

Say what a reader has to know before changing it, and replace the drawing with
the real one: what calls it, and what it calls.

.. mermaid::

   flowchart LR
       CALLER["What calls it"]:::component --> THIS["This component"]:::component
       THIS --> USED["What it calls"]:::component
