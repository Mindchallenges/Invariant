import type { Answer, Problem } from "../entities/answer";
import type { Change, Planned } from "../entities/contract/shared";
import type { Signed } from "../entities/passkey";
import type { Busy } from "./busy";
import { happened } from "./deeds";
import type { Cancel, Clock, Passkey } from "./ports";
import { type SignState, type Signing, createSigning } from "./sign";
import { createWatched } from "./watched";

/** Milliseconds between two looks at a change, and between two tries where nobody answers. */
const LOOK = 1000;
const TRY = 5000;

/** Why nothing was changed. `not-arrived`: nobody answered, and the Mac knows of no change. */
export type WhyNotDone =
  | Problem
  | { readonly kind: "not-arrived" }
  | { readonly kind: "not-done"; readonly says: string };

/** What following a plan takes: the turn that says yes to it, and whether it is signed. */
export type Begins = Pick<Planned, "turn" | "locked">;

/** A feature's five routes, a function each. `A` is what it wants, in its own words, and `P` what is said of it before the yes. */
export interface ChangeSteps<A, P extends Begins = Planned> {
  /** What it would do. Nothing is written. */
  readonly plan: (wanted: A) => Promise<Answer<P>>;
  /** The yes to the plan of that turn. */
  readonly apply: (turn: string) => Promise<Answer<Change>>;
  /** How it stands. A 404 says that the Mac knows of none. */
  readonly look: (turn: string) => Promise<Answer<Change>>;
  readonly sign: (signed: Signed) => Promise<Answer<Change>>;
  /** Back from the passkey. */
  readonly decline: (turn: string) => Promise<Answer<unknown>>;
}

export interface ChangeState<P extends Begins = Planned> {
  /** What is wanted just now would do this; null while that is not known. */
  readonly plan: P | null;
  readonly planning: boolean;
  /** Why the plan could not be made. It is tried again by itself. */
  readonly unplanned: Problem | null;
  /** The plan that was said yes to, from then until its change is put away. */
  readonly run: P | null;
  readonly change: Change | null;
  /** The yes was sent and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  readonly why: WhyNotDone | null;
  readonly signing: SignState<Change>["step"];
  readonly notSigned: Extract<SignState<Change>, { step: "not-signed" }>["why"] | null;
}

/**
 * A change as a Command (docs/guidelines/patterns, gof.command): planned with every
 * wish, said yes to once, signed where it is locked, and followed until it is over.
 */
export interface ChangeCommand<A, P extends Begins = Planned> {
  state(): ChangeState<P>;
  watch(changed: () => void): Cancel;
  /** Looks for a change that was begun before the page was loaded again. */
  start(): void;
  stop(): void;
  /**
   * What is wanted from now on, asked about after `rest` milliseconds; null is
   * nothing. While a change goes on it is only remembered, for after it.
   */
  plan(wanted: A | null, rest?: number): void;
  /** The yes to the plan that is shown. Without one, or a second time, it does nothing. */
  apply(): Promise<void>;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  /** Back from the passkey to what is wanted. */
  goBack(): void;
  /** Puts everything away that is not done. */
  leave(): void;
}

export interface ChangeParts<A, P extends Begins = Planned> {
  readonly steps: ChangeSteps<A, P>;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  /** What was said yes to before the page was loaded again, where the feature kept it. */
  readonly before: P | null;
}

const NO_RUN = { run: null, change: null, unsure: false, signing: "ready", notSigned: null } as const;
const NO_PLAN = { plan: null, planning: false, unplanned: null } as const;

export const isDone = (change: Change | null): boolean => change?.state === "done";

export function createChange<A, P extends Begins = Planned>({ steps, clock, passkey, busy, before }: ChangeParts<A, P>): ChangeCommand<A, P> {
  const state = createWatched<ChangeState<P>>({ ...NO_RUN, ...NO_PLAN, run: before, why: null });
  const set = (more: Partial<ChangeState<P>>) => state.set({ ...state.get(), ...more });

  /** Undefined until somebody says: after a reload the first word is no new wish. */
  let wanted: A | null | undefined;
  /** Count the wishes and the runs: an answer about an older one is not shown. */
  let [wishNo, runNo] = [0, 0];
  let [nextPlan, nextLook]: [Cancel | null, Cancel | null] = [null, null];
  let signing: Signing<Change> | null = null;
  let unwatch: Cancel | null = null;
  let running = false;

  // -- the plan

  function wish(rest: number): void {
    wishNo += 1;
    nextPlan?.();
    nextPlan = null;
    const asked = wanted ?? null;
    set({ ...NO_PLAN, planning: asked !== null });
    if (asked === null) return;
    const mine = wishNo;
    if (rest === 0) void ask(asked, mine);
    else nextPlan = clock.after(rest, () => void ask(asked, mine));
  }

  async function ask(asked: A, mine: number): Promise<void> {
    const answer = await steps.plan(asked);
    if (mine !== wishNo) return;
    if (answer.ok) return set({ plan: answer.data, planning: false, unplanned: null });
    const again = answer.problem.kind !== "too-long" && running;
    set({ unplanned: answer.problem, planning: again });
    if (again) nextPlan = clock.after(TRY, () => void ask(asked, mine));
  }

  // -- the change

  async function apply(): Promise<void> {
    const { plan: said, run } = state.get();
    if (run !== null || said === null || said.turn === null) return;
    const { turn } = said;
    const mine = begin();
    // Shown before it is sent: whoever keeps it finds it when the page is loaded again meanwhile.
    set({ ...NO_RUN, run: said, why: null });
    const answer = await steps.apply(turn);
    if (mine !== runNo) return;
    if (answer.ok) return follow(answer.data, turn, mine);
    if (answer.problem.kind !== "unreached") return toWish(answer.problem);
    // No answer to a yes is not a no: it is looked for, never sent again.
    set({ unsure: true });
    await look(turn, mine);
  }

  function begin(): number {
    nextLook?.();
    nextLook = null;
    unwatch?.();
    [signing, unwatch] = [null, null];
    runNo += 1;
    return runNo;
  }

  async function look(turn: string, mine: number): Promise<void> {
    const answer = await steps.look(turn);
    if (mine !== runNo) return;
    if (answer.ok) return follow(answer.data, turn, mine);
    const { problem } = answer;
    if (problem.kind === "refused" && problem.status === 404) return toWish({ kind: "not-arrived" });
    if (problem.kind === "unpaired") return toWish(problem);
    // Everything else says nothing about the change, which may be going on.
    nextLook = clock.after(TRY, () => void look(turn, mine));
  }

  function follow(change: Change, turn: string, mine: number): void {
    nextLook?.();
    // Over is over: an answer that was on its way for longer changes nothing.
    if (isDone(state.get().change)) return;
    if (change.state === "not_done") return toWish({ kind: "not-done", says: change.says });
    if (isDone(change)) {
      happened();
      begin();
      wanted = null;
      return set({ change, unsure: false, plan: null });
    }
    set({ change, unsure: false });
    nextLook = clock.after(LOOK, () => void look(turn, mine));
  }

  function toWish(why: WhyNotDone): void {
    // Some of it may have been done all the same.
    happened();
    begin();
    set({ ...NO_RUN, why });
    wish(0);
  }

  function signingOf(turn: string): Signing<Change> {
    const made = createSigning<Change>({ passkey, busy, send: steps.sign });
    const mine = runNo;
    unwatch = made.watch(() => {
      const now = made.state();
      set({ signing: now.step, notSigned: now.step === "not-signed" ? now.why : null });
      if (now.step === "signed" && mine === runNo) follow(now.data, turn, mine);
    });
    return made;
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      running = true;
      const { run, change } = state.get();
      if (run !== null && run.turn !== null && !isDone(change)) void look(run.turn, begin());
    },
    stop() {
      running = false;
      nextPlan?.();
      begin();
    },
    plan(asked, rest = 0) {
      const isFirst = wanted === undefined;
      wanted = asked;
      if (state.get().run !== null) return;
      // Why nothing was done belongs to the wish before this one.
      if (!isFirst) set({ why: null });
      wish(rest);
    },
    apply,
    async sign() {
      const { change, run } = state.get();
      if (run === null || run.turn === null || change === null || change.ask === null) return;
      signing ??= signingOf(run.turn);
      await signing.sign(change.ask);
    },
    goBack() {
      const { run } = state.get();
      if (run === null || run.turn === null) return;
      // Not waited for. One that does not arrive ends on the Mac by itself.
      const declined = steps.decline(run.turn);
      begin();
      set({ ...NO_RUN, ...NO_PLAN, why: null, planning: true });
      const mine = wishNo;
      void declined.then(() => {
        if (mine === wishNo && running) wish(0);
      });
    },
    leave() {
      const { run, change } = state.get();
      if (run !== null && run.locked && !isDone(change) && run.turn !== null) void steps.decline(run.turn);
      begin();
      wishNo += 1;
      nextPlan?.();
      wanted = null;
      set({ ...NO_RUN, ...NO_PLAN, why: null });
    },
  };
}
