The host modules, drawn
=======================

What the host modules call, each arrow with what it carries:

.. mermaid::

   graph TD
       subgraph host["hosts/ — agent-host adapters"]
           CC[claude_code]
           CCTEL[claude_code_telemetry]
           CCLAUNCH[claude_code_launch]
           CCTABS["terminal_tabs: TerminalTabs, Terminal.app's arm and close by tty (ADR-031 D16); open_window, a new window running one line (ADR-042 D4, inc 5)"]
           CCTMUX["tmux: TmuxLauncher, TmuxTyper, TmuxReader, invariant-named sessions (ADR-042 D3, inc 4); TmuxProgram, doctor's probe and init's install (D6, inc 7); TmuxPanes as the scan's WindowProbe, attach (D4, inc 5); TmuxSessions as the reaper's ReapWindows (D5, inc 6)"]
           CCBREW["homebrew: Homebrew, brew on PATH and brew install (ADR-042 D6, inc 7)"]
           CCWIRE["claude_code_wiring: wiring_plan, receipt (ADR-014 D11)"]
           CCASSETS["assets: the managed-asset format and its one classifier"]
           CCUSAGE["claude_code_usage: the status line's plan_usage, its install (ADR-027 ruling 10)"]
           CCTALK["claude_code_talk: SessionTalk, a window's conversation read fail closed, tool lines (ADR-029 inc 1, 2)"]
           CCDIALOG["claude_code_dialog: the question dialog, both ways (BUG_236)"]
           CCLINE["claude_code_line: a line of the oracle's own, only into an empty input line it has seen (BUG_198)"]
           CCMACH["machine: this machine read, macOS and Linux (ADR-046 D19)"]
           CCWHISPER["whisper_cpp: WhisperCpp, speech written down (ADR-045 I11)"]
       end
       AGENTS["data: agents/*.md"]
       CAGENTS["core: agents"]
       CSPOKEN["core: spoken"]
       CGUIDE["core: guidelines"]
       CDIALOGS["core: dialogs"]
       CLI["cli: invariant CLI"]
       CSHELL["core: shell"]
       CROOM["core: room"]
       GIT["core: git"]
       MANIFEST["core: manifest"]
       PLAN["core: plan"]
       PRIVACY["core: privacy"]
       RULES["core: rules"]
       STATS["core: stats"]
       CC --> CLI
       CC --> PLAN
       CC -- "question_tool: its own dialog (BUG_236)" --> CCDIALOG
       CCDIALOG -- "Asked, Tapped" --> CDIALOGS
       CCMACH -- "Reading: what it answers" --> CROOM
       CC --> RULES
       CC -. reads the claim token named by .-> CCLAUNCH
       CC -- "subagent_model: the audit's one bounded read" --> CCTEL
       CC -- "plan_assets: every install, doctor, uninstall" --> CCASSETS
       CC -- "wiring_plan(repo or local), the receipt, the exclude lines, drift" --> CCWIRE
       CCWIRE -- "common_dir: the clone's info/exclude" --> GIT
       CC -- "main_checkout: the receipt's root" --> GIT
       CC -- "working_directories: a shell call's proof of place (ADR-025 D1)" --> CSHELL
       CCTABS -- run_tab_script, parent_process, process_environment --> CCLAUNCH
       CCTMUX -- "LaunchPlan, LAUNCH_UNSET, NAMED_KEYS, MOVE_KEYS, is_tty_name" --> CCLAUNCH
       CCLAUNCH --> CCTEL
       CCTALK -- "scan_tail, parse_timestamp: the tail reader" --> CCTEL
       CCLINE -- "input_box: the input line on a screen" --> CCTALK
       CCWHISPER -- "Written, NotHeard: what a model answers" --> CSPOKEN
       CCTEL -- implements SampleSource --> STATS
       CCTEL --> GIT
       CC -- reads the sources --> AGENTS
       CC -- "parse, merge, AgentSource: plan_assets renders every agent with its overlay" --> CAGENTS
       CC -- "agents.library, agents.overlays, agents.tiers, host.tier_map, host.tier_effort, host.window_effort; project_relative" --> MANIFEST
       CC -- "the overlay's privacy scan; AttributionTrailer, which ATTRIBUTION_TRAILERS declares (ADR-024 D1)" --> PRIVACY
       CC -- "is_exempt_path: an overlay is policy (D10); agents_currency, AgentCopy, AGENTS_REPAIR: the library agents current and agent tier hints rows" --> RULES
       CC -- render_turn_index, render_edit: the pure renderers it only wraps --> CGUIDE
