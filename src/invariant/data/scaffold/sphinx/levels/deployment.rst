{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence which machine or place this is, and who looks after it.

What runs here
--------------

Replace the drawing with the real one: each component that runs here, and where
it comes from.

.. mermaid::

   flowchart LR
       SOURCE["Where it comes from"]:::external -- "how it gets here" --> PART
       subgraph THIS["This place"]
           PART["A component that runs here"]:::component
       end
       class THIS deployment

How it gets here
----------------

Say each step from a change to this place, and how a step is taken back.
