import {
  type Change, type NewTalk, type Opened, type OpeningPlan,
  getConversationNew, getConversationNewOpened, postConversationNewDecline, postConversationNewOpen, postConversationNewPlan, postConversationNewSign,
} from "../entities/contract";
import { NOTHING_WANTED, type WantedTalk, isNothing, keptIn, openingOf, withKept, withoutWords } from "../entities/wanted-talk";
import {
  type Answer, type Busy, type Cancel, type ChangeState, type Clock, type KeepingReader, type Kept, type Passkey, type Poll, type PollState, type Problem, type Sender,
  type WhyNotDone, answered, createChange, createPoll, createWatched, isDone,
} from "../../../sdk/use-cases";

/** Milliseconds without a letter before the Mac looks at what is typed. */
const REST = 600;
/** The most a new conversation may be, in bytes, as its route takes it. */
const MOST = 40_960;

export interface OpeningState
  extends ChangeState<OpeningPlan>, Pick<PollState<NewTalk>, "data" | "problem" | "failures">, Pick<Opened, "conversation" | "waits"> {
  readonly wanted: WantedTalk;
  /** What a plan was refused for, until the next one. */
  readonly marks: readonly string[];
  /** What the Mac says of "Go back", until something else is wanted. */
  readonly wentBack: string | null;
  /** The plan before while the next one is asked for, so that what it takes up can stay empty and nothing jumps. */
  readonly looked: OpeningPlan | null;
}

/**
 * A conversation that is opened by hand (board 26). The change is the host's
 * (`createChange`), over this feature's routes. What is typed is kept apart from what the Mac
 * says, so a refresh and a refusal leave it alone. Once it is open it is looked for as long
 * as the sheet is there: its key may change, and it may be closed.
 */
export interface OpeningOne {
  state(): OpeningState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): void;
  /** Looked at once the typing rests. */
  write(more: Partial<Pick<WantedTalk, "name" | "words">>): void;
  /** It is looked at at once. */
  pick(model: WantedTalk["model"]): void;
  /** The yes to the plan that is shown. Without one, or a second time, it does nothing. */
  open(): Promise<void>;
  /** Call it from the tap itself. */
  sign(): Promise<void>;
  goBack(): void;
  /** The sheet is left: what waits for a passkey is declined, and what is being opened goes on. */
  leave(): void;
}

export interface OpeningParts {
  readonly project: string;
  readonly reader: KeepingReader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly passkey: Pick<Passkey, "can" | "assert">;
  readonly busy: Busy;
  readonly kept: Kept;
}

/** Whether a conversation can be opened there, as it was read last. */
export const isOpen = ({ data, problem }: Pick<OpeningState, "data" | "problem">): boolean =>
  data !== null && data.unread === null && problem?.kind !== "refused";

/**
 * Whether the message is longer than the Mac takes. It is said here, and such a message is not
 * sent. The Mac counts letters, and a browser some of them twice, so this is never the more
 * generous of the two.
 */
export const isTooLong = ({ data, wanted }: Pick<OpeningState, "data" | "wanted">): boolean => data !== null && wanted.words.length > data.most;

/** Whether the Mac can be asked about it. With nothing typed it can, too. */
const isAskable = (state: OpeningState): boolean => isOpen(state) && !isTooLong(state);

const isUnknown = <T>(answer: Answer<T>): answer is { readonly ok: false; readonly problem: Extract<Problem, { kind: "refused" }> } =>
  !answer.ok && answer.problem.kind === "refused" && answer.problem.status === 404;

export function createOpening({ project, reader, sender, clock, passkey, busy, kept }: OpeningParts): OpeningOne {
  const before = keptIn(kept.read(), project);
  /** What the Mac says of a turn it does not know. */
  let unknown: string | null = null;
  async function look(turn: string): Promise<Answer<Opened>> {
    const answer = await reader.read(getConversationNewOpened, { query: { turn } });
    if (isUnknown(answer)) unknown = answer.problem.says;
    return answer;
  }
  const change = createChange<WantedTalk, OpeningPlan>({
    steps: {
      plan: (wanted) => sender.send(postConversationNewPlan, openingOf(project, wanted), { most: MOST, changes: [] }),
      apply: async (turn) => changeOf(await sender.send(postConversationNewOpen, { turn })),
      look: async (turn) => changeOf(await look(turn)),
      sign: async (signed) => changeOf(await sender.send(postConversationNewSign, signed)),
      decline: async (turn) => {
        const answer = await sender.send(postConversationNewDecline, { turn });
        if (answer.ok && answer.data.change.state === "not_done") set({ wentBack: answer.data.change.says });
        return answer;
      },
    },
    clock,
    passkey,
    busy,
    before: before.run,
  });
  const source = createPoll(reader.again(getConversationNew, { query: { project } }), clock);
  const state = createWatched<OpeningState>({
    ...change.state(),
    data: source.state().data, problem: null, failures: 0,
    conversation: null, waits: false,
    wanted: before.wanted,
    marks: [], wentBack: null, looked: null,
  });
  const set = (more: Partial<OpeningState>) => state.set({ ...state.get(), ...more });

  /** An answer of this feature's as the change it is about. The rest of it is this one's. */
  function changeOf(answer: Answer<Opened>): Answer<Change> {
    if (!answer.ok) return answer;
    const { change: now, conversation, waits } = answer.data;
    set({ conversation, waits });
    return answered(now);
  }

  // -- what one can be, read again and again

  let unwatch: Cancel | null = null;
  let running = false;

  function read(): void {
    const wasAskable = isAskable(state.get());
    const { data, problem, failures } = source.state();
    set({ data, problem, failures });
    // Looked at as soon as the sheet opens, and again once the project can be read again.
    if (isAskable(state.get()) !== wasAskable) plan(0);
  }

  function unfollow(): void {
    unwatch?.();
    unwatch = null;
    source.stop();
  }

  function plan(rest: number): void {
    const now = state.get();
    if (isAskable(now)) return change.plan(now.wanted, rest);
    set({ looked: null });
    change.plan(null);
  }

  // -- the change

  let [saidWhy, why]: [WhyNotDone | null, WhyNotDone | null] = [null, null];

  change.watch(() => {
    const was = state.get();
    const now = change.state();
    const isNewWhy = now.why !== saidWhy;
    if (isNewWhy) {
      saidWhy = now.why;
      // The Mac had answered, and has forgotten it since: it says so itself.
      why = now.why?.kind === "not-arrived" && !was.unsure && unknown !== null ? { kind: "not-done", says: unknown } : now.why;
    }
    const isNew = now.plan !== null && now.plan !== was.plan;
    const marks = now.plan?.marks ?? [];
    set({ ...now, why, ...(isNew ? { marks, looked: now.plan } : {}) });
    if (isDone(now.change) && !isDone(was.change)) return arrived();
    // Only what nothing private was found in, and a plan that marks something has found it.
    if (now.run !== was.run || (isNew && marks.length === 0)) keep();
    if (isNew && marks.length > 0) kept.write(withoutWords(kept.read(), marks));
    // An answer that is no yes may be about what is shown no more: it is looked at anew.
    const isNo = (isNewWhy && why !== null) || (now.unplanned?.kind === "refused" && now.unplanned !== was.unplanned);
    if (isNo) void source.wake();
  });

  function keep(): void {
    const { wanted, run } = state.get();
    store(run === null && isNothing(wanted) ? null : { wanted, run });
  }

  const store = (one: Parameters<typeof withKept>[2]) => void kept.write(withKept(kept.read(), project, one));

  // -- once it was opened

  let after: Poll<Opened> | null = null;
  let unwatchAfter: Cancel | null = null;

  function arrived(): void {
    const turn = state.get().run?.turn ?? "";
    set({ wanted: NOTHING_WANTED, problem: null, failures: 0 });
    store(null);
    unfollow();
    const poll = createPoll(() => look(turn), clock);
    unwatchAfter = poll.watch(() => {
      const { data, problem, failures } = poll.state();
      if (problem?.kind === "refused" && problem.status === 404) return forgotten(problem.says);
      set({ problem, failures, ...(data !== null && isDone(data.change) ? data : {}) });
    });
    if (running) poll.start();
    after = poll;
  }

  /** The Mac knows nothing of it any more, and will not again. What it said of one that is not looked for stays. */
  function forgotten(says: string): void {
    unwatchAfter?.();
    after?.stop();
    const { change: last, waits } = state.get();
    set({ problem: null, waits: false, ...(waits && last !== null ? { change: { ...last, says, holds: null } } : {}) });
  }

  function become(more: Partial<WantedTalk>, rest: number): void {
    const { wanted, run } = state.get();
    if (run !== null) return;
    set({ wanted: { ...wanted, ...more }, wentBack: null });
    if (isNothing(state.get().wanted)) {
      set({ marks: [] });
      store(null);
    }
    plan(rest);
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      running = true;
      if (after !== null) return after.start();
      unwatch = source.watch(read);
      source.start();
      change.start();
      // Looked at as soon as the sheet opens, also where what can be opened is known from before.
      if (isAskable(state.get())) plan(0);
    },
    stop() {
      running = false;
      unfollow();
      after?.stop();
      change.stop();
    },
    wake: () => void (after ?? source).wake(),
    write: (more) => become(more, REST),
    pick: (model) => become({ model }, 0),
    open() {
      set({ wentBack: null });
      return change.apply();
    },
    sign: change.sign,
    goBack: change.goBack,
    leave() {
      const { wanted, run, change: now } = state.get();
      const goesOn = run !== null && !run.locked && !isDone(now);
      change.leave();
      if (goesOn) store({ wanted, run });
      unwatchAfter?.();
    },
  };
}
