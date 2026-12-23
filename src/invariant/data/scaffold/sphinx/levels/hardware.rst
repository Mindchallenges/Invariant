{{heading}}

..
   {{question}}

.. {{directive}}:: {{title}}
   :id: {{id}}

   Say in one sentence what this device is, and whether the system runs on it
   or talks to it.

How it is connected
-------------------

Replace the drawing with the real one: each device, and on each connection its
protocol and speed.

.. mermaid::

   flowchart TD
       PART["The component that talks to it"]:::component -- "protocol, speed" --> THIS["This device"]:::hardware
       THIS -- "protocol, speed" --> OTHER["What it is wired to"]:::hardware

What it asks of the software
----------------------------

Say what it limits, memory, speed or power, and what the software does while it
is not there.
