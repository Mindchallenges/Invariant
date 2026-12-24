"""Every registered project's documents, read as data (ADR-045 D9, D10, I20).

A project's Sphinx documents become pages an app can draw without ever setting
markup. In the order it happens:

- :mod:`.sources` says where a project's documents are, and copies the files of
  a commit, or of a session's worktree, into a folder of ours;
- ``data/docs_reader/driver.py`` builds that copy with the project's own Sphinx;
- :mod:`.making` turns what it wrote into what is kept: :mod:`.tree` makes a
  body into nodes, :mod:`.addresses` says where a link leads, :mod:`.needs`
  reads the needs, :mod:`.pages` cuts a page into blocks and parts;
- :mod:`.kept` is what is kept of each project, and what is said of it;
- :mod:`.builds` decides when, one at a time; :mod:`.running` runs a program
  at low priority;
- :mod:`.index` keeps the words of what has landed and :mod:`.search` asks it;
  :mod:`.words` says what a word is to both;
- :mod:`.compare` tells what changed between two builds of a page, and
  :mod:`.looked` what is new since the user last looked.

It imports ``core`` and ``domains/docs``, and is told everything else.
:mod:`.feature` is what the command line takes of it.
"""
