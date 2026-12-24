Components
==========

What does this one part own, and what does it never do?

Component responsibilities
--------------------------

A page per component. Its ``comp`` need says what it owns, what it
never does, and which other elements it ``uses``; the "never does" is what
stops two components from growing the same responsibility. A decision that
shapes an element links to it, and the build checks every link.

.. toctree::
   :maxdepth: 1

   core/index
   hosts/index
   domains/index
   cli/index
   oracle/index
   data/index
   adapters/index
   oracle-app/index
