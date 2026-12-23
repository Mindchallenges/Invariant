{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence what it is, and who uses it for what.

What is around it
-----------------

Replace the drawing with the real one: the people who use the system and each
system it talks to, with what goes between them. What is inside it is not
drawn here.

.. mermaid::

   flowchart LR
       USER(["Who uses it"]):::actor -- "for what" --> THIS["The system"]:::system
       THIS -- "what goes over" --> OTHER["A system it talks to"]:::external
