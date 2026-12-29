import {
  type Action, type Added, type Adding, type AddingPlan, type Change,
  getAdding, getAddingAdded, postAddingApply, postAddingDecline, postAddingPlan, postAddingSign,
} from "../entities/contract";
import { type Wanted, holdsAny, isBlank, keptIn, taskOf, textOf, wantedIn } from "../entities/wanted";
import {
  type Answer, type Busy, type Cancel, type ChangeState, type Clock, type KeepingReader, type Kept, type Passkey, type Poll, type PollState, type Sender,
  answered, createChange, createOlder, createPoll, createWatched, isDone,
} from "../../../sdk/use-cases";

/** Milliseconds without a letter before the words are asked about. */
const REST = 600;
/** The most a new task may be, in bytes, as its route takes it. */
const MOST = 16_384;

export interface AddingState extends ChangeState<AddingPlan>, Pick<PollState<Adding>, "data" | "problem" | "failures"> {
  /** `data` is of the project that is picked now. Until then it is the one's before it, and good for the names of the projects alone. */
  readonly isRead: boolean;
  readonly wanted: Wanted;
  /** The words a plan was refused for, until the next one. */
  readonly marks: readonly string[];
  /** What the Mac says of "Go back", until something else is wanted. */
  readonly wentBack: string | null;
  /** Its key on the line, once it is there. */
  readonly stop: string | null;
  /** What takes it off again, for as long as that is possible. */
  readonly off: Action | null;
}

/**
 * A task that is put on a line, words first (board 26 B). The change is the host's
 * (`createChange`), over this feature's routes. What is typed is kept apart from what the
 * Mac says, so a refresh and a refusal leave it alone.
 */
export interface AddingOne {
  state(): AddingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): void;
  /** Asked about once the typing rests. */
  write(words: string): void;
  /** One of the underlined words. It is asked about at once. */
  pick(more: Partial<Omit<Wanted, "words" | "project">>): void;
  /** Another project: what was picked was the other one's, and the words stay. */
  move(project: string): void;
  /** The yes to the plan that is shown. Without one, or a second time, it does nothing. */
  add(): Promise<void>;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  goBack(): void;
  /** The sheet is left: what waits for a passkey is declined, and what is being written goes on. */
  leave(): void;
}

export interface AddingParts {
  readonly project: string;
  readonly reader: KeepingReader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  readonly kept: Kept;
  /** It is on the line, so what shows the line should look again. */
  readonly onChanged: () => void;
}

/** Whether a task can be put on the line of the project that is picked, as it was read last. */
export const isOpen = ({ isRead, data, problem }: Pick<AddingState, "isRead" | "data" | "problem">): boolean =>
  isRead && data !== null && data.project !== null && data.unread === null && problem?.kind !== "refused";

/**
 * Whether the words are longer than the Mac takes. It is said here, since a long paste is too
 * much to send. The Mac counts letters, and a browser some of them twice, so this is never the
 * more generous of the two.
 */
export const isTooLong = (state: Pick<AddingState, "isRead" | "data" | "problem" | "wanted">): boolean =>
  isOpen(state) && state.data !== null && state.wanted.words.length > state.data.most;

/** Whether there is something the Mac can be asked about. */
const isAskable = (state: AddingState): boolean => isOpen(state) && !isBlank(state.wanted) && !isTooLong(state);

export function createAdding({ project, reader, sender, clock, passkey, busy, kept, onChanged }: AddingParts): AddingOne {
  const before = keptIn(kept.read(), project);
  const change = createChange<Wanted, AddingPlan>({
    steps: {
      plan: (wanted) => sender.send(postAddingPlan, taskOf(wanted), { most: MOST, changes: [] }),
      apply: async (turn) => changeOf(await sender.send(postAddingApply, { turn })),
      look: async (turn) => changeOf(await reader.read(getAddingAdded, { query: { turn } })),
      sign: async (signed) => changeOf(await sender.send(postAddingSign, signed)),
      decline: async (turn) => {
        const answer = changeOf(await sender.send(postAddingDecline, { turn }));
        if (answer.ok && answer.data.state === "not_done") set({ wentBack: answer.data.says });
        return answer;
      },
    },
    clock,
    passkey,
    busy,
    before: before.run,
  });
  const asks = (of: string) => createPoll(reader.again(getAdding, { query: { project: of } }), clock);
  let source = asks(before.wanted.project);
  const { data: known } = source.state();

  const state = createWatched<AddingState>({
    ...change.state(),
    data: known, problem: null, failures: 0, isRead: known !== null,
    wanted: before.wanted,
    marks: [], wentBack: null, stop: null, off: null,
  });
  const set = (more: Partial<AddingState>) => state.set({ ...state.get(), ...more });

  /** An answer of this feature's as the change it is about. The rest of it is this one's. */
  function changeOf(answer: Answer<Added>): Answer<Change> {
    if (!answer.ok) return answer;
    const { change: now, stop, off } = answer.data;
    set({ stop, off });
    return answered(now);
  }

  // -- what a task can be, read again and again

  let unwatch: Cancel | null = null;
  let running = false;
  /** When the names were read that stand there of the project before this one; null where there are none. */
  let named: number | null = null;
  const older = createOlder(() => {
    named = null;
    older(null);
    set({ data: null });
  });

  function read(): void {
    const wasAskable = isAskable(state.get());
    const { data, problem, failures } = source.state();
    const { isRead, data: was } = state.get();
    if (data !== null) older((named = null));
    // Of the project before this one the names stay; what was said of this one and holds no more goes.
    set({ problem, failures, isRead: data !== null, data: data ?? (isRead ? null : was) });
    // Words typed while the line could not be read are asked about once it can.
    if (isAskable(state.get()) !== wasAskable) plan(0);
  }

  function follow(): void {
    older(named);
    unwatch = source.watch(read);
    source.start();
  }

  function unfollow(): void {
    unwatch?.();
    unwatch = null;
    older(null);
    source.stop();
  }

  function plan(rest: number): void {
    const now = state.get();
    change.plan(isAskable(now) ? now.wanted : null, rest);
  }

  // -- the change

  change.watch(() => {
    const was = state.get();
    const now = change.state();
    const isNew = now.plan !== null && now.plan !== was.plan;
    set({ ...now, ...(isNew ? { marks: now.plan?.marks ?? [] } : {}) });
    if (isDone(now.change) && !isDone(was.change)) return arrived();
    // Only words nothing private was found in, and a plan that marks some has found it.
    if (now.run !== was.run || (isNew && now.plan?.marks.length === 0)) keep();
    if (isNew && holdsAny(kept.read(), now.plan?.marks ?? [])) kept.write(null);
    // An answer that is no yes may be about what is shown no more: it is looked at anew.
    const isNo = (now.why !== null && now.why !== was.why) || (now.unplanned?.kind === "refused" && now.unplanned !== was.unplanned);
    if (isNo) void source.wake();
  });

  function keep(): void {
    const { wanted, run } = state.get();
    kept.write(run === null && isBlank(wanted) ? null : textOf({ wanted, run }));
  }

  // -- once it is on the line

  /** It may start any moment, and then it cannot be taken off any more. */
  let after: Poll<Added> | null = null;
  let unwatchAfter: Cancel | null = null;

  function arrived(): void {
    const { wanted, run } = state.get();
    set({ wanted: wantedIn(wanted.project) });
    kept.write(null);
    unfollow();
    const turn = run?.turn ?? "";
    const poll = createPoll(() => reader.read(getAddingAdded, { query: { turn } }), clock);
    unwatchAfter = poll.watch(() => {
      const { data } = poll.state();
      // Where the Mac says nothing more of it, what was said stays.
      if (data !== null && isDone(data.change)) set(data);
    });
    if (running) poll.start();
    after = poll;
    onChanged();
  }

  function become(more: Partial<Wanted>, rest: number): void {
    const { wanted, run } = state.get();
    if (run !== null) return;
    set({ wanted: { ...wanted, ...more }, wentBack: null });
    if (isBlank(state.get().wanted)) {
      set({ marks: [] });
      kept.write(null);
    }
    plan(rest);
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      running = true;
      if (after !== null) return after.start();
      follow();
      change.start();
      // Known from before: words that were left here are asked about, though nothing new is read yet.
      if (isAskable(state.get())) plan(0);
    },
    stop() {
      running = false;
      unfollow();
      after?.stop();
      change.stop();
    },
    wake: () => void (after ?? source).wake(),
    write: (words) => become({ words }, REST),
    pick: (more) => become(more, 0),
    move(to) {
      const { wanted, run } = state.get();
      if (run !== null || to === wanted.project) return;
      const { readAt } = source.state();
      unfollow();
      source = asks(to);
      const { data } = source.state();
      named = data === null ? (readAt ?? named) : null;
      set({ isRead: data !== null, problem: null, failures: 0, ...(data === null ? {} : { data }) });
      become(wantedIn(to, wanted.words), 0);
      follow();
    },
    add() {
      set({ wentBack: null });
      return change.apply();
    },
    sign: change.sign,
    goBack: change.goBack,
    leave() {
      const { wanted, run, change: now } = state.get();
      const goesOn = run !== null && !run.locked && !isDone(now);
      change.leave();
      if (goesOn) kept.write(textOf({ wanted, run }));
      unwatchAfter?.();
    },
  };
}
