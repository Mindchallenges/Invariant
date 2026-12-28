import {
  type Answered,
  type Asking,
  type Later,
  type Question,
  getQuestionsId,
  postQuestionsIdAnswer,
  postQuestionsIdAskBack,
  postQuestionsIdLater,
} from "../entities/contract";
import {
  type Added,
  type Draft,
  EMPTY,
  type Given,
  canSend,
  draftOf,
  givenOf,
  isSame,
  isTouched,
  textOf,
} from "../entities/draft";
import {
  type Answer,
  type Cancel,
  type Clock,
  type Kept,
  type Problem,
  type Reader,
  type Route,
  type Sender,
  answered,
  type Poll,
  createPoll,
  createWatched,
} from "../../../sdk/use-cases";

/** What can be under way to the Mac. One at a time: they share the turn. */
export type Sending = "answer" | "ask" | "later";

/** Why something was not sent. `not-arrived`: nobody answered, and it is not there. */
export interface Fault {
  readonly what: Sending;
  readonly why: Problem | { readonly kind: "not-arrived" };
}

export interface AnsweringState {
  /** As the Mac last said it; null before that. */
  readonly question: Question | null;
  /** Why it could not be read just now. */
  readonly problem: Problem | null;
  readonly draft: Draft;
  readonly sending: Sending | null;
  /** It was sent, nobody answered, and it is being looked at whether it is there. */
  readonly unsure: boolean;
  readonly fault: Fault | null;
  /** The answer was kept, and the user has not seen that yet. */
  readonly sent: boolean;
  /** The answer that counts is being changed. */
  readonly changing: boolean;
}

/** What was heard, to be sent or corrected. */
export interface Spoken {
  readonly id: string;
  readonly choices: readonly number[];
  readonly words: string;
}

/**
 * One question and the user's answer to it (ADR-045 I9). What is picked and
 * typed is kept apart from what the Mac says, so a new state, a reply and an
 * answer given elsewhere leave it alone.
 */
export interface Answering {
  state(): AnsweringState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  pick(choices: readonly number[]): void;
  write(words: string): void;
  ask(words: string): void;
  add(file: Added): void;
  takeAway(file: string): void;
  /** Puts what was heard into the draft, behind what is typed there. */
  correct(heard: Omit<Spoken, "id">): void;
  /** Each says whether the Mac has it. */
  send(): Promise<boolean>;
  sendSpoken(heard: Spoken): Promise<boolean>;
  askBack(): Promise<boolean>;
  putOff(when: Later["when"]): Promise<boolean>;
  /** Opens the answer again, while its minute lasts. */
  change(): void;
  leaveIt(): void;
  /** The user has seen that it was sent. */
  seen(): void;
  /** Puts away what went wrong. */
  forgive(): void;
}

export interface AnsweringParts {
  readonly id: string;
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  /** Where what is not sent yet outlives a reload, for this question alone. */
  readonly kept: Kept;
}

/** One sending, and how it is known again in the question it changed. */
interface Step<Q> {
  readonly what: Sending;
  readonly route: Route<Q, Question>;
  readonly body: Q;
  readonly isIn: (question: Question) => boolean;
  /** What of the draft went with it. */
  readonly after: (draft: Draft) => Draft;
}

const canChange = (answer: Answered | null | undefined) => (answer?.until ?? null) !== null;
const asksIn = (question: Question, words: string) =>
  question.talk.filter((said) => said.by === "you" && said.words === words).length;

export function createAnswering({ id, reader, sender, clock, kept }: AnsweringParts): Answering {
  const state = createWatched<AnsweringState>({
    question: null,
    problem: null,
    draft: draftOf(kept.read()),
    sending: null,
    unsure: false,
    fault: null,
    sent: false,
    changing: false,
  });
  const set = (more: Partial<AnsweringState>) => state.set({ ...state.get(), ...more });

  /** Counts the sendings: what was asked for before one is older than its answer. */
  let era = 0;
  /** Told of each new state of the question while it is not known how a sending ended. */
  let looking: ((question: Question | null) => void) | null = null;
  /** What was not sent when the answer was opened again. */
  let before: Draft = EMPTY;

  const poll: Poll<Question> = createPoll(async () => {
    const asked = era;
    const answer = await reader.read(getQuestionsId, { parts: { id } });
    const { question } = state.get();
    // Too old to be shown, but proof that the Mac is there. What stands there stays as old as it was.
    if (answer.ok && asked !== era && question !== null) return answered(question, (clock.now() - (poll.state().readAt ?? clock.now())) / 1000);
    if (answer.ok) saw(answer.data);
    // Refused to be shown at all, it holds nothing of ours either.
    else if (answer.problem.kind === "refused" || answer.problem.kind === "unpaired") looking?.(null);
    return answer;
  }, clock);
  poll.watch(() => set({ problem: poll.state().problem }));

  function saw(question: Question): void {
    const changing = state.get().changing && canChange(question.answer);
    set({ question, changing });
    looking?.(question);
  }

  function become(draft: Draft): void {
    kept.write(isTouched(draft) ? textOf(draft) : null);
    set({ draft });
  }
  const edit = (more: Partial<Draft>) => become({ ...state.get().draft, ...more });

  /** The question as the Mac has it after a sending nobody answered; null where it is gone. */
  function look(): Promise<Question | null> {
    return new Promise((found) => {
      looking = (question) => {
        looking = null;
        found(question);
      };
      void poll.wake();
    });
  }

  async function run<Q>({ what, route, body, isIn, after }: Step<Q>): Promise<boolean> {
    set({ sending: what, fault: null, sent: false });
    era += 1;
    const answer: Answer<Question> = await sender.send(route, body as never, { parts: { id } });
    era += 1;
    if (answer.ok) return landed(answer.data, what, after);
    const { problem } = answer;
    // Neither a silence nor "it was answered first" says that ours is not there.
    const mayBeThere = problem.kind === "unreached" || (problem.kind === "refused" && problem.status === 409);
    if (mayBeThere) {
      set({ unsure: problem.kind === "unreached" });
      const now = await look();
      if (now !== null && isIn(now)) return landed(now, what, after);
    }
    const why = problem.kind === "unreached" ? { kind: "not-arrived" as const } : problem;
    set({ sending: null, unsure: false, fault: { what, why } });
    return false;
  }

  function landed(question: Question, what: Sending, after: (draft: Draft) => Draft): boolean {
    become(after(state.get().draft));
    set({ question, sending: null, unsure: false, fault: null });
    if (what === "answer") set({ sent: true, changing: false });
    return true;
  }

  /** The question, where something may be sent to it now. */
  function free(): Question | null {
    const { question, sending } = state.get();
    return sending === null ? question : null;
  }

  function answerWith(question: Question, given: Given, spoken: string | null): Promise<boolean> {
    return run({
      what: "answer",
      route: postQuestionsIdAnswer,
      body: { ...given, spoken, turn: question.turn },
      isIn: (now) => isSame(given, now.answer),
      // What was typed meanwhile, or beside what was spoken, was not sent.
      after: (draft) => ({
        ...draft,
        choices: [],
        files: draft.files.filter((one) => !given.files.includes(one.file)),
        words: draft.words.trim() === given.words ? "" : draft.words,
      }),
    });
  }

  return {
    state: state.get,
    watch: state.watch,
    start: poll.start,
    stop: poll.stop,
    wake: poll.wake,
    pick: (choices) => edit({ choices }),
    write: (words) => edit({ words }),
    ask: (asking) => edit({ asking }),
    add(file) {
      const { files } = state.get().draft;
      if (!files.some((one) => one.file === file.file)) edit({ files: [...files, file] });
    },
    takeAway: (file) => edit({ files: state.get().draft.files.filter((one) => one.file !== file) }),
    correct({ choices, words }) {
      const { draft } = state.get();
      edit({
        choices: choices.length > 0 ? choices : draft.choices,
        words: [draft.words.trim(), words].filter(Boolean).join("\n"),
      });
    },
    async send() {
      const [question, { draft }] = [free(), state.get()];
      return question !== null && canSend(draft) && answerWith(question, givenOf(draft, question), null);
    },
    async sendSpoken({ id: heard, choices, words }) {
      const question = free();
      const files = state.get().draft.files.map((one) => one.file);
      return question !== null && answerWith(question, { choices, words, files }, heard);
    },
    async askBack() {
      const [question, words] = [free(), state.get().draft.asking.trim()];
      if (question === null || words === "") return false;
      const asked = asksIn(question, words);
      return run<Asking>({
        what: "ask",
        route: postQuestionsIdAskBack,
        body: { words, turn: question.turn },
        isIn: (now) => asksIn(now, words) > asked,
        after: (draft) => (draft.asking.trim() === words ? { ...draft, asking: "" } : draft),
      });
    },
    async putOff(when) {
      const question = free();
      if (question === null) return false;
      return run<Later>({
        what: "later",
        route: postQuestionsIdLater,
        body: { when, turn: question.turn },
        isIn: (now) => now.state === (when === "now" ? "open" : "put_off") && now.turn !== question.turn,
        after: (draft) => draft,
      });
    },
    change() {
      const { question, draft } = state.get();
      const answer = question?.answer ?? null;
      if (answer === null || !canChange(answer)) return;
      set({ changing: true, sent: false, fault: null });
      before = draft;
      become({
        ...draft,
        choices: draft.choices.length > 0 ? draft.choices : answer.choices,
        words: draft.words || answer.words,
        files: draft.files.length > 0 ? draft.files : answer.files.map((file) => ({ file, kind: "photo" })),
      });
    },
    leaveIt() {
      set({ changing: false, fault: null });
      become({ ...before, asking: state.get().draft.asking });
    },
    seen: () => set({ sent: false }),
    forgive: () => set({ fault: null }),
  };
}
