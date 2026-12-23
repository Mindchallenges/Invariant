invariant architecture
======================

Every page below answers one question about invariant, and the folder it lies
in says which. A level without a page is not listed; ``invariant docs page new``
adds it with its first one.

.. list-table::
   :header-rows: 1
   :widths: 20 20 60

   * - Level
     - Folder
     - The question its pages answer
   * - System
     - ``system/``
     - What is it, who uses it and what is around it?
   * - Subsystems
     - ``subsystems/``
     - Which big parts is it made of, and who may call whom?
   * - Components
     - ``components/``
     - What does this one part own, and what does it never do?
   * - Domains
     - ``domains/``
     - What does it keep track of, in which states, by which rules?
   * - Functions
     - ``functions/``
     - What does it do, from start to end, across the parts?
   * - Interfaces
     - ``interfaces/``
     - Where does something outside meet it?
   * - Deployment
     - ``deployment/``
     - Where does each part run, and how does it get there?

.. toctree::
   :maxdepth: 1

   system/index
   subsystems/index
   components/index
   domains/index
   functions/index
   interfaces/index
   deployment/index
