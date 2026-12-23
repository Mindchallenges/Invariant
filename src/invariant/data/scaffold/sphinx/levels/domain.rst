{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence what this is, in the words of the people who use it, and
   which component keeps it.

States
------

Replace the drawing with the real one: each state it can be in, and what leads
from one to the next.

.. mermaid::

   stateDiagram-v2
       [*] --> Open
       Open --> Closed: what closes it
       Closed --> [*]
       class Open, Closed domain

Rules
-----

Say what always holds, what is refused, and what is said when it is.
