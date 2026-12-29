import type { Problem } from "../entities/answer";
import { type Confirm, type Job, getConfirm, getJob, postAct } from "../entities/contract/actions";
import { pauseAfter } from "../entities/poll";
import type { Busy } from "./busy";
import { happened } from "./deeds";
import type { Cancel, Clock, Kept, Reader, Sender } from "./ports";
import { createWatched } from "./watched";

/** Seconds between two looks at an action that runs, as today's page has it. */
const LOOK = 1;

/**
 * Where an action stands. `gone` is an action the Mac no longer knows, because
 * it started again; `unsure` one whose yes was sent and never answered.
 */
export type ActionState =
  | { readonly step: "none" }
  | { readonly step: "asking" }
  | { readonly step: "asked" | "sending"; readonly confirm: Confirm }
  | { readonly step: "running"; readonly job: Job | null }
  /** `again`: it is known what was asked, so it can be asked once more. */
  | { readonly step: "done"; readonly job: Job; readonly again: boolean }
  | { readonly step: "stopped"; readonly why: Problem | { readonly kind: "gone" | "unsure" } };

/**
 * An action as a Command (docs/guidelines/patterns, gof.command): asked about,
 * confirmed, run, and followed until it is done. One at a time, for the whole
 * app: a second question takes the place of the first.
 */
export interface Actions {
  state(): ActionState;
  watch(changed: () => void): Cancel;
  /** Asks what it would do. Nothing runs yet. */
  ask(key: string, note?: string): Promise<void>;
  /** Asks the last question once more. */
  askAgain(): Promise<void>;
  /** The yes to what is asked. Without a question that may run it does nothing. */
  run(): Promise<void>;
  /** Puts it away. What already runs goes on, on the Mac. */
  dismiss(): void;
  /** Shows how an action stands or ended, by its job's id, for as long as the Mac knows it. */
  look(job: string): void;
  /** Follows an action that ran when the page was loaded again. */
  resume(): void;
}

export interface ActionParts {
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly busy: Busy;
  /** The id of the action that runs, so a reload finds it. */
  readonly kept: Kept;
}

export function createActions({ reader, sender, clock, busy, kept }: ActionParts): Actions {
  const state = createWatched<ActionState>({ step: "none" });
  let asked: { key: string; note?: string } | null = null;
  /** Counts what was begun, so the answer to something put away is not shown. */
  let turn = 0;
  let next: Cancel | null = null;
  let release: Cancel | null = null;

  function become(now: ActionState): void {
    // Loading the page again would lose the question. What runs is found again.
    const holds = now.step === "asked" || now.step === "sending";
    if (holds) release ??= busy.hold();
    else {
      release?.();
      release = null;
    }
    // It ran, or may have, and that is over later than its yes was sent.
    if (now.step === "done" || now.step === "stopped") happened();
    state.set(now);
  }

  function begin(): number {
    next?.();
    next = null;
    turn += 1;
    return turn;
  }

  async function ask(key: string, note?: string): Promise<void> {
    asked = note === undefined ? { key } : { key, note };
    const mine = begin();
    become({ step: "asking" });
    const answer = await reader.read(getConfirm, { query: asked });
    if (mine !== turn) return;
    become(answer.ok ? { step: "asked", confirm: answer.data } : { step: "stopped", why: answer.problem });
  }

  async function run(): Promise<void> {
    const now = state.get();
    if (now.step !== "asked" || now.confirm.run === null || now.confirm.nonce === null) return;
    const { confirm } = now;
    const mine = begin();
    become({ step: "sending", confirm });
    const answer = await sender.send(postAct, { key: confirm.key, nonce: now.confirm.nonce });
    if (mine !== turn) return;
    if (answer.ok) show(answer.data, mine);
    // No answer to a yes is not a no: it may run by now.
    else become({ step: "stopped", why: answer.problem.kind === "unreached" ? { kind: "unsure" } : answer.problem });
  }

  function show(job: Job, mine: number): void {
    if (job.state === "done") {
      kept.write(null);
      become({ step: "done", job, again: asked !== null });
      return;
    }
    kept.write(job.id);
    become({ step: "running", job });
    next = clock.after(LOOK * 1000, () => void follow(job.id, mine, 0));
  }

  async function follow(id: string, mine: number, failures: number): Promise<void> {
    const answer = await reader.read(getJob, { query: { id } });
    if (mine !== turn) return;
    if (answer.ok) return show(answer.data, mine);
    const { problem } = answer;
    if (problem.kind === "refused" || problem.kind === "unpaired") {
      kept.write(null);
      const gone = problem.kind === "refused" && problem.status === 404;
      become({ step: "stopped", why: gone ? { kind: "gone" } : problem });
      return;
    }
    next = clock.after(pauseAfter(failures + 1) * 1000, () => void follow(id, mine, failures + 1));
  }

  function look(id: string): void {
    asked = null;
    const mine = begin();
    become({ step: "running", job: null });
    void follow(id, mine, 0);
  }

  function dismiss(): void {
    begin();
    kept.write(null);
    become({ step: "none" });
  }

  return {
    state: state.get,
    watch: state.watch,
    ask,
    async askAgain() {
      // After a reload nobody knows the question any more: there is only putting it away.
      if (asked === null) dismiss();
      else await ask(asked.key, asked.note);
    },
    run,
    dismiss,
    look,
    resume() {
      const id = kept.read();
      if (id !== null && state.get().step === "none") look(id);
    },
  };
}
