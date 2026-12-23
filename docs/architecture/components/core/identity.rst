``core/identity``
=================

.. comp:: ``core/identity``
   :id: COMP_CORE_IDENTITY
   :part_of: SUB_ENGINE

   **Owns:** A repository's identity (ADR-014 D4): normalising an origin URL
   (``normalise_origin``, the host lowercased, the path too on GitHub, GitLab
   and Bitbucket), the git common directory read from ``.git`` and
   ``commondir`` (``common_dir_of``), a git config file parsed
   (``read_git_config``), and the identity itself (``repo_identity``,
   ``Identity``), all without a subprocess; a fresh local ID (``new_local_id``)
   and its write (``write_local_id``, through ``core/git``)

   **Never does:** Follow a config ``include``, or apply ``insteadOf``; decide
   which store an identity uses
