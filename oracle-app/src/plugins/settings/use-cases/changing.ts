import {
  type Change,
  type Planned,
  type Setting,
  getSetting,
  getSettingsChange,
  postSettingsApply,
  postSettingsDecline,
  postSettingsPlan,
  postSettingsSign,
} from "../entities/contract";
import { type Draft, isTouched, isWhole, standingOf } from "../entities/draft";
import { keptOf, textOf } from "../entities/kept";
import {
  type Busy,
  type Cancel,
  type Clock,
  type Kept,
  type Passkey,
  type Problem,
  type Reader,
  type Sender,
  type SignState,
  type Signing,
  createPoll,
  createSigning,
  createWatched,
} from "../../../sdk/use-cases";

/** Milliseconds without a letter before what is typed is asked about. */
const REST = 600;
/** Between two looks at a change, and between two tries where nobody answers. */
const LOOK = 1000;
const TRY = 5000;
/** The most a mapping or a command may be, in bytes, as its route takes it. */
const MOST = 16_384;

/** Why nothing was saved. `not-arrived`: nobody answered, and the Mac knows of no change. */
export type Why = Problem | { readonly kind: "not-arrived" } | { readonly kind: "not-done"; readonly says: string };

export interface ChangingState {
  /** As the Mac last said it; null before that. */
  readonly setting: Setting | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
  /** Null until something is picked or typed. */
  readonly draft: Draft | null;
  /** What this very draft would do; null while that is not known. */
  readonly plan: Planned | null;
  readonly planning: boolean;
  /** Why the plan could not be made. It is tried again by itself. */
  readonly unplanned: Problem | null;
  /** The plan that was said yes to, from then until its change is put away. */
  readonly run: Planned | null;
  readonly change: Change | null;
  /** The yes was sent and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  readonly why: Why | null;
  readonly signing: SignState<Change>["step"];
  readonly notSigned: Extract<SignState<Change>, { step: "not-signed" }>["why"] | null;
}

/**
 * One setting and the user's change to it, a Command (docs/guidelines/patterns,
 * gof.command): planned with every pick, saved once, signed where it is locked,
 * and followed until it is over. What is picked is kept apart from what the Mac
 * says, so a refresh and a refusal leave it alone.
 */
export interface Changing {
  state(): ChangingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  pick(value: string | null): void;
  /** The same for a field, asked about once the typing rests. */
  write(value: string | null): void;
  everywhere(on: boolean): void;
  /** The yes to the plan that is shown. Without one, or a second time, it does nothing. */
  save(): Promise<void>;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  /** Back from the passkey to what was picked. */
  goBack(): void;
  /** Puts everything away that is not saved. */
  leave(): void;
}

export interface ChangingParts {
  readonly project: string;
  readonly key: string;
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Passkey;
  readonly busy: Busy;
  readonly kept: Kept;
  /** The Mac has changed something: what else shows it should look again. */
  readonly onChanged: () => void;
}

const isDone = (change: Change | null) => change?.state === "done";
const PICKING = { run: null, change: null, unsure: false, signing: "ready", notSigned: null } as const;

export function createChanging(parts: ChangingParts): Changing {
  const { project, key, reader, sender, clock, passkey, busy, kept, onChanged } = parts;
  const before = keptOf(kept.read(), project, key);
  const state = createWatched<ChangingState>({
    ...PICKING,
    setting: null,
    problem: null,
    draft: before?.draft ?? null,
    plan: null,
    planning: false,
    unplanned: null,
    run: before?.run ?? null,
    why: null,
  });
  const set = (more: Partial<ChangingState>) => state.set({ ...state.get(), ...more });

  /** Counts the drafts and the runs: an answer about an older one is not shown. */
  let [draftNo, runNo] = [0, 0];
  let [nextPlan, nextLook]: [Cancel | null, Cancel | null] = [null, null];
  let signing: Signing<Change> | null = null;
  let unwatch: Cancel | null = null;
  let running = false;

  const poll = createPoll(() => reader.read(getSetting, { query: { project, key } }), clock);
  poll.watch(() => {
    const first = state.get().setting === null;
    set({ setting: poll.state().data, problem: poll.state().problem });
    // What was kept from before a reload is asked about once the setting is there.
    if (first && state.get().setting !== null && state.get().run === null) plan(0);
  });

  function keep(): void {
    const { draft, run } = state.get();
    kept.write(draft === null && run === null ? null : textOf({ project, key, draft, run }));
  }

  // -- the plan

  function become(draft: Draft, rest: number): void {
    const { setting, run } = state.get();
    if (setting === null || run !== null) return;
    set({ draft: isTouched(draft, setting) ? draft : null, why: null });
    keep();
    plan(rest);
  }

  function plan(rest: number): void {
    draftNo += 1;
    nextPlan?.();
    nextPlan = null;
    const { draft, setting } = state.get();
    const asks = draft !== null && setting !== null && isWhole(draft, setting);
    set({ plan: null, planning: asks, unplanned: null });
    if (!asks) return;
    const mine = draftNo;
    if (rest === 0) void ask(draft, mine);
    else nextPlan = clock.after(rest, () => void ask(draft, mine));
  }

  async function ask(draft: Draft, mine: number): Promise<void> {
    const answer = await sender.send(postSettingsPlan, { project, key, ...draft }, { most: MOST });
    if (mine !== draftNo) return;
    if (answer.ok) return set({ plan: answer.data, planning: false, unplanned: null });
    const again = answer.problem.kind !== "too-long" && running;
    set({ unplanned: answer.problem, planning: again });
    if (again) nextPlan = clock.after(TRY, () => void ask(draft, mine));
  }

  // -- the change

  async function save(): Promise<void> {
    const { plan: said, run } = state.get();
    if (run !== null || said === null || said.turn === null) return;
    const { turn } = said;
    const mine = begin();
    // Kept before it is sent: a page that is loaded again meanwhile finds it.
    set({ ...PICKING, run: said, why: null });
    keep();
    const answer = await sender.send(postSettingsApply, { turn });
    if (mine !== runNo) return;
    if (answer.ok) return follow(answer.data, turn, mine);
    if (answer.problem.kind !== "unreached") return toPicking(answer.problem);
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
    const answer = await reader.read(getSettingsChange, { query: { turn } });
    if (mine !== runNo) return;
    if (answer.ok) return follow(answer.data, turn, mine);
    const { problem } = answer;
    if (problem.kind === "refused" && problem.status === 404) return toPicking({ kind: "not-arrived" });
    if (problem.kind === "unpaired") return toPicking(problem);
    // Everything else says nothing about the change, which may be going on.
    nextLook = clock.after(TRY, () => void look(turn, mine));
  }

  function follow(change: Change, turn: string, mine: number): void {
    nextLook?.();
    // Over is over: an answer that was on its way for longer changes nothing.
    if (isDone(state.get().change)) return;
    if (change.state === "not_done") return toPicking({ kind: "not-done", says: change.says });
    set({ change, unsure: false });
    if (change.state === "done") {
      begin();
      set({ draft: null, plan: null });
      kept.write(null);
      void poll.wake();
      return onChanged();
    }
    nextLook = clock.after(LOOK, () => void look(turn, mine));
  }

  function toPicking(why: Why | null): void {
    begin();
    set({ ...PICKING, why });
    keep();
    plan(0);
  }

  function signingOf(turn: string): Signing<Change> {
    const made = createSigning<Change>({
      passkey,
      busy,
      send: (signed) => sender.send(postSettingsSign, signed),
    });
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
      poll.start();
      const { run } = state.get();
      if (run !== null && run.turn !== null) void look(run.turn, begin());
    },
    stop() {
      running = false;
      poll.stop();
      nextPlan?.();
      begin();
    },
    wake: poll.wake,
    pick: (value) => become({ value, everywhere: state.get().draft?.everywhere ?? false }, 0),
    write: (value) => become({ value, everywhere: state.get().draft?.everywhere ?? false }, REST),
    everywhere(on) {
      const { draft, setting } = state.get();
      if (setting !== null) become({ ...(draft ?? standingOf(setting)), everywhere: on }, 0);
    },
    save,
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
      const declined = sender.send(postSettingsDecline, { turn: run.turn });
      begin();
      set({ ...PICKING, why: null, plan: null, planning: true });
      keep();
      const mine = draftNo;
      void declined.then(() => {
        if (mine === draftNo && running) plan(0);
      });
    },
    leave() {
      const { run, change } = state.get();
      if (run !== null && run.locked && !isDone(change) && run.turn !== null) {
        void sender.send(postSettingsDecline, { turn: run.turn });
      }
      begin();
      set({ ...PICKING, draft: null, plan: null, planning: false, why: null });
      kept.write(null);
    },
  };
}
