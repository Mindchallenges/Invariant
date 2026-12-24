import {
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
  type ChangeState,
  type Clock,
  type Kept,
  type Passkey,
  type Problem,
  type Reader,
  type Sender,
  createChange,
  createPoll,
  createWatched,
  isDone,
} from "../../../sdk/use-cases";

/** Milliseconds without a letter before what is typed is asked about. */
const REST = 600;
/** The most a mapping or a command may be, in bytes, as its route takes it. */
const MOST = 16_384;

export interface ChangingState extends ChangeState {
  /** As the Mac last said it; null before that. */
  readonly setting: Setting | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
  /** Null until something is picked or typed. */
  readonly draft: Draft | null;
}

/**
 * One setting and what the user picked for it. The change itself is the host's
 * (`createChange`), over this feature's routes. What is picked is kept apart from
 * what the Mac says, so a refresh and a refusal leave it alone.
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
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  readonly kept: Kept;
  /** The Mac has changed something: what else shows it should look again. */
  readonly onChanged: () => void;
}

export function createChanging(parts: ChangingParts): Changing {
  const { project, key, reader, sender, clock, passkey, busy, kept, onChanged } = parts;
  const before = keptOf(kept.read(), project, key);
  const change = createChange<Draft>({
    steps: {
      plan: (draft) => sender.send(postSettingsPlan, { project, key, ...draft }, { most: MOST }),
      apply: (turn) => sender.send(postSettingsApply, { turn }),
      look: (turn) => reader.read(getSettingsChange, { query: { turn } }),
      sign: (signed) => sender.send(postSettingsSign, signed),
      decline: (turn) => sender.send(postSettingsDecline, { turn }),
    },
    clock,
    passkey,
    busy,
    before: before?.run ?? null,
  });
  const state = createWatched<ChangingState>({
    ...change.state(),
    setting: null,
    problem: null,
    draft: before?.draft ?? null,
  });
  const set = (more: Partial<ChangingState>) => state.set({ ...state.get(), ...more });

  const poll = createPoll(() => reader.read(getSetting, { query: { project, key } }), clock);
  poll.watch(() => {
    const first = state.get().setting === null;
    set({ setting: poll.state().data, problem: poll.state().problem });
    // What was kept from before a reload is asked about once the setting is there.
    if (first && state.get().setting !== null) plan(0);
  });

  change.watch(() => {
    const was = state.get();
    const now = change.state();
    const isOver = isDone(now.change) && !isDone(was.change);
    set(isOver ? { ...now, draft: null } : now);
    if (isOver) {
      kept.write(null);
      void poll.wake();
      onChanged();
    } else if (now.run !== was.run) keep();
  });

  function keep(): void {
    const { draft, run } = state.get();
    kept.write(draft === null && run === null ? null : textOf({ project, key, draft, run }));
  }

  function become(draft: Draft, rest: number): void {
    const { setting, run } = state.get();
    if (setting === null || run !== null) return;
    set({ draft: isTouched(draft, setting) ? draft : null });
    keep();
    plan(rest);
  }

  function plan(rest: number): void {
    const { draft, setting } = state.get();
    change.plan(draft !== null && setting !== null && isWhole(draft, setting) ? draft : null, rest);
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      poll.start();
      change.start();
    },
    stop() {
      poll.stop();
      change.stop();
    },
    wake: poll.wake,
    pick: (value) => become({ value, everywhere: state.get().draft?.everywhere ?? false }, 0),
    write: (value) => become({ value, everywhere: state.get().draft?.everywhere ?? false }, REST),
    everywhere(on) {
      const { draft, setting } = state.get();
      if (setting !== null) become({ ...(draft ?? standingOf(setting)), everywhere: on }, 0);
    },
    save: change.apply,
    sign: change.sign,
    goBack: change.goBack,
    leave() {
      change.leave();
      set({ draft: null });
      kept.write(null);
    },
  };
}
