{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence what it does for whoever asks for it.

From start to end
-----------------

Replace the drawing with the real one, then say each step under it: what
starts it, which component does it, and what is different afterwards.

.. mermaid::

   flowchart TD
       START(["What starts it"]):::actor --> STEP["A step, and who does it"]:::function
       STEP --> CHOICE{"A choice"}:::function
       CHOICE -- "yes" --> DONE(["What is different now"]):::function
       CHOICE -- "no" --> ELSE["What happens instead"]:::function

When it goes wrong
------------------

Say what can fail, who notices and how, and what to do then.
