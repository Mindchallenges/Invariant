Ideas from IDEA_091
===================

.. idea:: Dart and Flutter adapters carry the build, test, hazard and style gates for a five-platform app
   :id: IDEA_091
   :status: accepted
   :priority: high
   :effort: L
   :tier: 2
   :area: adapters/dart,adapters/flutter,domains/pipeline,domains/sweep

   **Context:** A consuming Flutter project targeting five platforms (iOS, Android, macOS, Windows, Linux) needs the Dart and Flutter adapters (ADR-019) to carry the same gates every other ecosystem gets: a build gate, scoped tests, the coverage floor, the hazards of its toolchain, and a gate rejecting literal style values in view code. Today the adapters read test counts and lcov coverage and know one hazard (dart_test.no_tests_ran); the imports engine for .dart exists (ADR-032 inc 5) and so does Reference's external package form (ADR-033 inc 2). The gaps: invariant has no build gate for any ecosystem (commands.build is declared in the manifest but no gate or pipeline leg runs it), and the dart adapter has no lexical mask, so a guideline pattern rule with in: code cannot be answered on .dart.

   **Proposal:** a build gate for every ecosystem, and for dart and flutter the test, coverage, hazard and style-value gates below. This item folds in IDEA_046 (failing-test names and a dart test run's scope; the nightly matrix needs the sweep reading) and IDEA_047 (the Dart lexical mask, references and workspace source areas; the style gate needs the mask, and a shared-core app is likely a pub workspace). Both are closed into this item.

   **Rulings (user, 2026-12-06):**

   1. Build cadence: each change builds ONE fast target the project configures; the full five-target build matrix runs on the sweep cadence (nightly; ADR-010, DEC_ADR_010_D10 spirit).
   2. Windows and Linux builds run locally on the same Mac through virtualization: Linux in a Docker container, Windows in a VirtualBox VM (the Windows 11 evaluation image, rebuilt when it expires). Invariant stays generic: a build target is a command, and a container or VM runner is just the project's configured command. Provisioning the container and the VM is the consuming project's own work item, not this one; until it lands, the Windows and Linux legs of the proof are owed.
   3. Tests: per change, the host-VM test run (flutter test / dart test, unit and widget) is the test and coverage gate; integration tests run per target on the sweep cadence, alongside the build matrix.
   4. Hazards beyond "No tests ran" (all four): (a) a run with --update-goldens, which passes by rewriting its own expected images; (b) a change that adds analyzer suppressions (// ignore:, // ignore_for_file:); (c) a change that adds coverage ignores (// coverage:ignore-file, coverage:ignore-start/end); (d) an integration or build run with no explicit device or target, so Flutter picks whatever device is attached.
   5. Literal style values: BOTH a Dart lexical mask in the adapter, so a guideline pattern rule with in: code works on .dart (the project writes its own patterns and view globs; zero from day one; the per-file baseline only shrinks), AND an AST lint owned by the consuming app as an analyzer plugin run by flutter analyze, reaching invariant through the existing lint command (built by the consumer later; this item proves only the wiring on a sample).
   6. IDEA_046 and IDEA_047 fold wholly into this item.
   7. Proof: on a throwaway app made by flutter create for all five platforms, outside the repository, as ADR-019 was proved (Flutter 3.47.9 on this Mac; iOS, Android and macOS toolchains present).

   **Acceptance:**

   * A change is gated on a build of the one fast target the project configures, for any ecosystem that declares commands.build; a failing build blocks the change, and a project that declares no build command is unaffected.
   * The sweep runs the full build matrix (one configured command per target) and the per-target integration tests, and files each red per target.
   * A flutter test / dart test run on the host is the test and coverage gate for a change; scoped runs and failing-test names read as IDEA_046 asks.
   * Each of the four hazards is reported when it fires: a run with --update-goldens, an added // ignore: or // ignore_for_file:, an added coverage ignore marker, and an integration or build run with no explicit device or target.
   * A guideline pattern rule with in: code, comments or strings is answered on a .dart file, and a comment-only .dart edit is set aside by the coverage floor, as IDEA_047 asks.
   * A literal style value in a sample view file is rejected through the pattern rule, and a sample analyzer-plugin lint reaches the gate through the project's lint command.
   * The proof on a throwaway five-platform flutter create app, outside the repository, shows each gate firing on the macOS, iOS and Android legs; the Windows and Linux legs are recorded as owed until the consuming project provisions its container and VM.

   **Risks / open questions:**

   * The Windows and Linux legs of the proof depend on the consuming project's provisioning, which this item does not own; the item may need to close with those legs owed.
   * The Windows 11 evaluation image expires and is rebuilt; a nightly matrix leg that cannot start must read as owed or red, not as a pass.
   * A build gate for every ecosystem is a cross-cutting change; how a project that declares no build command, or a slow build, is treated is for the ADR.
   * Lexing Dart strings with ${} nesting (carried from IDEA_047): the reader must answer None rather than guess.
   * Detecting an added suppression or coverage ignore means reading the change, not the file; what counts as added is for the ADR.
   * Test names with quotes or regex characters must survive the shell (carried from IDEA_046).

   **Why now / why this tier:** High value for the consumer: it is one of the spikes its go/no-go waits on. Effort L: a new gate across ecosystems plus new adapter seams. Goes ADR first, then increments.

   **Related:** ADR-019, ADR-010, ADR-012, ADR-013, ADR-032, ADR-033, IDEA_036, IDEA_038, BUG_018; folds IDEA_046 and IDEA_047.

   .. invariant-history:
      - from: proposed
        to: accepted
        reason: null
        forced: false
        ruling: user, 2026-12-08
        evidence: d30459f1852577555d6e14e47bc3322fe9b862d8
