{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence which part of the work is this subsystem's, and name
   its components.

What it is made of
------------------

Replace the drawing with the real one: each component in it, and each call
that crosses its border.

.. mermaid::

   flowchart LR
       CALLER["Another subsystem"]:::subsystem --> ONE
       subgraph THIS["This subsystem"]
           ONE["A component"]:::component --> TWO["Another component"]:::component
       end
       class THIS subsystem

Who may call whom
-----------------

Say which way the calls go, and name each exception, so that a reviewer can
tell a deliberate one from a leak.
