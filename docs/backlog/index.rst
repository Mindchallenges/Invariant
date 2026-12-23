Backlog
=======

The work items, written by ``invariant item`` as ``idea`` and ``bug`` needs,
several on a page and in the order of their ids. An item holds the problem, the
evidence and the status; a decision it needs is a decision need, linked by id.

What is open
------------

.. needtable::
   :filter: type in ["idea", "bug"] and status not in ["closed", "done", "dropped", "fixed", "not_reproducible", "verified", "wont_fix"]
   :columns: id as "Item"; title as "What it is about"; status as "Status"
   :style: table
   :filter_warning: Nothing is open.

Every item
----------

.. toctree::
   :maxdepth: 1
   :glob:

   *
