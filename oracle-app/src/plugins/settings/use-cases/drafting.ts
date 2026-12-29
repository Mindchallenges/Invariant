import type { Planned } from "../entities/contract";
import { keptOf, textOf } from "../entities/kept";
import {
  type Answer,
  type Busy,
  type Cancel,
  type ChangeState,
  type Clock,
  type KeepingReader,
  type Kept,
  type Passkey,
  type Poll,
  type Problem,
  type Sender,
  createChange,
  createWatched,
  isDone,
} from "../../../sdk/use-cases";
import { stepsAfter } from "./steps";

/** `T` is what can be changed, as the Mac says it, `D` what the user picked for it, and `P` what the Mac says it would do. */
export interface DraftingState<T, D, P extends Planned = Planned> extends ChangeState<P> {
  /** As the Mac last said it; null before that. */
  readonly data: T | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
  /** Null until something is picked or typed. */
  readonly draft: D | null;
}

/**
 * One thing that can be changed and what the user picked for it. The change itself
 * is the host's (`createChange`), over this feature's routes. What is picked is kept
 * apart from what the Mac says, so a refresh and a refusal leave it alone.
 */
export interface Drafting<T, D, P extends Planned = Planned> {
  state(): DraftingState<T, D, P>;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** Another draft, made from the one there is, asked about after `rest` milliseconds. */
  become(next: (data: T, draft: D | null) => D, rest?: number): void;
  /** The yes to the plan that is shown. Without one, or a second time, it does nothing. */
  save(): Promise<void>;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  /** Back from the passkey to what was picked. */
  goBack(): void;
  /** Puts everything away that is not saved. */
  leave(): void;
}

/** What it takes of the host, the same for whatever is changed. */
export interface DraftingPorts {
  readonly reader: KeepingReader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  readonly kept: Kept;
}

interface DraftingParts<T, D, P extends Planned> extends DraftingPorts {
  /** Which one it is: what was kept of another is not this one's. */
  readonly of: string;
  /** What reads it. It is begun and ended with this. */
  readonly source: Poll<T>;
  readonly plan: (draft: D) => Promise<Answer<P>>;
  /** Whether it can be changed at all, as it stands now. */
  readonly isOpen: (data: T) => boolean;
  readonly isTouched: (draft: D, data: T) => boolean;
  /** Whether there is something to ask the Mac about; a field half typed is not. */
  readonly isWhole: (draft: D, data: T) => boolean;
  /** The Mac has changed something: what else shows it should look again. */
  readonly onChanged: () => void;
}

export function createDrafting<T, D, P extends Planned = Planned>(parts: DraftingParts<T, D, P>): Drafting<T, D, P> {
  const { of, source, reader, sender, clock, passkey, busy, kept, isOpen, isTouched, isWhole, onChanged } = parts;
  const before = keptOf<D, P>(kept.read(), of);
  const change = createChange<D, P>({
    steps: { plan: parts.plan, ...stepsAfter(reader, sender) },
    clock,
    passkey,
    busy,
    before: before?.run ?? null,
  });
  const state = createWatched<DraftingState<T, D, P>>({
    ...change.state(),
    data: source.state().data,
    problem: null,
    draft: before?.draft ?? null,
  });
  const set = (more: Partial<DraftingState<T, D, P>>) => state.set({ ...state.get(), ...more });

  let unwatch: Cancel | null = null;
  /** Nothing was asked about yet of what it is by now. */
  let isUnasked = true;
  function read(): void {
    set({ data: source.state().data, problem: source.state().problem });
    const { data, draft } = state.get();
    const isFirst = isUnasked;
    isUnasked = data === null;
    if (data === null) return;
    if (draft !== null && !isOpen(data)) become(null, data, 0);
    // What was kept from before a reload is asked about once there is something to ask about.
    else if (isFirst) plan(0);
  }

  change.watch(() => {
    const was = state.get();
    const now = change.state();
    const isOver = isDone(now.change) && !isDone(was.change);
    set(isOver ? { ...now, draft: null } : now);
    // An answer that is no yes may be about what is shown no more: it is looked at anew.
    const isNo = (now.why !== null && now.why !== was.why) || (now.unplanned?.kind === "refused" && now.unplanned !== was.unplanned);
    if (isOver || isNo) void source.wake();
    if (isOver) {
      kept.write(null);
      onChanged();
    } else if (now.run !== was.run) keep();
  });

  function keep(): void {
    const { draft, run } = state.get();
    kept.write(draft === null && run === null ? null : textOf({ of, draft, run }));
  }

  function become(draft: D | null, data: T, rest: number): void {
    set({ draft: draft !== null && isTouched(draft, data) ? draft : null });
    keep();
    plan(rest);
  }

  function plan(rest: number): void {
    const { draft, data } = state.get();
    change.plan(draft !== null && data !== null && isWhole(draft, data) ? draft : null, rest);
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      unwatch ??= source.watch(read);
      // It may have been read before, by whoever lent it.
      read();
      source.start();
      change.start();
    },
    stop() {
      unwatch?.();
      unwatch = null;
      source.stop();
      change.stop();
    },
    wake: source.wake,
    become(next, rest = 0) {
      const { data, draft, run } = state.get();
      if (data !== null && run === null && isOpen(data)) become(next(data, draft), data, rest);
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
