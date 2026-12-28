import { type Conversation, getConversationEarlier } from "../entities/contract";
import { type Picked, freshPicks, isWhole, picked, repliesOf, wordsOfReplies } from "../entities/answers";
import { type Mine, type Outgoing, followed, isGoing, isUndoable, withoutWords } from "../entities/mine";
import { type Talk, joined, knownOf, nameOfAsk, withEarlier } from "../entities/talk";
import { type Answer, type Cancel, type Clock, type Problem, type Reader, answered, createPoll, createWatched } from "../../../sdk/use-cases";
import { type Exchange, type WhyNot, isMine } from "./exchange";
import type { Handing } from "./handing";
import type { Presence } from "./presence";

/** Milliseconds between two reads, and while something that was sent is on its way. */
const READ = 2000;
const FOLLOW = 1000;

export interface TalkingState {
  /** How it stands, without what was said; null until it is read. */
  readonly now: Conversation | null;
  /** What was said. Null until it is read, and again after nobody looked for a while. */
  readonly talk: Talk | null;
  readonly problem: Problem | null;
  readonly failures: number;
  /** What was said before all this: being read, or why it did not come. */
  readonly further: { readonly isReading: boolean; readonly problem: Problem | null };
  /** What is typed. Nothing the Mac says touches it. */
  readonly draft: string;
  /** What is picked for each question that is asked. */
  readonly picks: readonly Picked[];
  /** What is on its way to the Mac. */
  readonly doing: Outgoing["kind"] | null;
  /** It was sent and nobody answered: it is being looked for. */
  readonly unsure: boolean;
  readonly fault: { readonly kind: Outgoing["kind"]; readonly why: WhyNot } | null;
  /** What was sent from here, and what became of it. */
  readonly mine: readonly Mine[];
  /** The one that is being taken back. */
  readonly undoing: string | null;
}

/** One conversation, and what the user types, picks and sends there. Each is sent once. */
export interface Talking {
  state(): TalkingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** Reads what was said before, where there is more and it was not in vain already. */
  further(): Promise<void>;
  furtherAgain(): Promise<void>;
  write(text: string): void;
  pick(at: number, more: Partial<Picked>): void;
  send(): Promise<void>;
  /** Stops what the agent does now. */
  halt(): Promise<void>;
  /** Sends what is picked, once every question has an answer. */
  answer(): Promise<void>;
  /** Sends one once more that was not sent. */
  again(id: string): Promise<void>;
  undo(id: string): Promise<void>;
  /** One that was sent by another part of the screen is followed too. */
  add(mine: Mine): void;
}

export interface TalkingParts {
  readonly of: string;
  readonly exchange: Exchange;
  readonly reader: Reader;
  readonly clock: Clock;
  readonly presence: Presence;
  readonly handing: Handing;
  /** What was said was let go: whoever holds more of it lets go too. */
  readonly onLetGo: () => void;
}

const RESTS = { isReading: false, problem: null } as const;

export function createTalking({ of, exchange, reader, clock, presence, handing, onLetGo }: TalkingParts): Talking {
  const state = createWatched<TalkingState>({
    now: null,
    talk: null,
    problem: null,
    failures: 0,
    further: RESTS,
    draft: "",
    picks: [],
    doing: null,
    unsure: false,
    fault: null,
    mine: [],
    undoing: null,
  });
  let isRunning = false;
  /** Counts how often what was said was let go: an answer from before that says nothing any more. */
  let round = 0;
  let soon: Cancel | null = null;
  let leave: Cancel | null = null;
  /** The last thing that was asked, by a name that holds none of it. */
  let asked: number | null = null;
  /** Put away here, though the Mac still lists them for a while. */
  const away = new Set<string>();

  const get = state.get;
  const set = (more: Partial<TalkingState>) => state.set({ ...get(), ...more });

  // The poll keeps no answer itself: what was said must be able to go.
  const poll = createPoll(read, clock);
  poll.watch(() => {
    const { problem, failures } = poll.state();
    set({ problem, failures });
    if (problem === null) follow();
  });

  async function read(): Promise<Answer<true>> {
    const mine = round;
    const answer = await exchange.read(knownOf(get().talk));
    if (mine !== round) return isRunning && presence.isHere() ? read() : answered(true);
    if (!answer.ok) return answer;
    const { talk: before, mine: sent, doing, picks } = get();
    const talk = joined(before, answer.data);
    const { asks } = answer.data;
    // The same question keeps what is picked, also where it was away for a moment.
    const sends = answer.data.sends.filter(({ id }) => !away.has(id));
    const isNew = asks !== null && asks.kind === "question" && nameOfAsk(asks) !== asked;
    if (asks !== null) asked = nameOfAsk(asks);
    set({
      now: { ...answer.data, turns: [] },
      talk,
      mine: followed(sent, sends, talk.turns.at(-1)?.key ?? null, doing !== null),
      picks: isNew ? freshPicks(asks) : picks,
      ...(talk.earlier === before?.earlier ? {} : { further: RESTS }),
    });
    return answered(true, answer.age);
  }

  /** Sooner than the poll's own pause: here somebody reads along. */
  function follow(): void {
    soon?.();
    soon = null;
    if (!isRunning || !presence.isHere()) return;
    const isClose = get().mine.some((one) => isGoing(one) && one.sent.state !== "queued");
    soon = clock.after(isClose ? FOLLOW : READ, () => void poll.wake());
  }

  function rest(): void {
    poll.stop();
    soon?.();
    soon = null;
  }

  /** All of it is read anew. */
  function startOver(): void {
    round += 1;
    exchange.forget();
    set({ talk: null, further: RESTS });
  }

  /** Nobody has looked for a while: no text of the conversation is held any longer (DEC_ADR_029_D24, D30). */
  function letGo(): void {
    const { now, talk, mine } = get();
    set({ now: now === null ? null : { ...now, asks: null, answer: null }, mine: withoutWords(mine, talk?.turns ?? []) });
    startOver();
    onLetGo();
  }

  function add(one: Mine): void {
    const [mine = one] = presence.isBare() ? withoutWords([one], []) : [one];
    set({ mine: [...get().mine.filter(({ sent }) => sent.id !== mine.sent.id), mine] });
    follow();
  }

  /** Puts one away for good. */
  function put(id: string): void {
    away.add(id);
    set({ mine: get().mine.filter(({ sent }) => sent.id !== id) });
  }

  /** Sends one thing, where nothing else is on its way. Says what came of it, or null. */
  async function send(going: Outgoing): Promise<Mine | null> {
    if (get().doing !== null) return null;
    set({ doing: going.kind, fault: null });
    const came = await exchange.send(going, { isOver: () => !isRunning, unsure: () => set({ unsure: true }) });
    if (isMine(came)) {
      set({ doing: null, unsure: false });
      add(came);
      return came;
    }
    set({ doing: null, unsure: false, fault: { kind: going.kind, why: came } });
    // A refusal says that it is not as it is shown any more.
    if (came.kind === "refused" || came.kind === "changed") void poll.wake();
    return null;
  }

  async function further(): Promise<void> {
    const { talk, further: now } = get();
    const before = talk?.earlier ?? null;
    if (before === null || now.isReading) return;
    const mine = round;
    set({ further: { isReading: true, problem: null } });
    const answer = await reader.read(getConversationEarlier, { query: { of, before } });
    const { talk: later } = get();
    if (mine !== round || later === null || later.earlier !== before) return;
    set(answer.ok ? { talk: withEarlier(later, answer.data), further: RESTS } : { further: { isReading: false, problem: answer.problem } });
  }

  const isOnItsWay = (kind: Outgoing["kind"]) => get().mine.some((one) => one.sent.kind === kind && isGoing(one));

  return {
    state: get,
    watch: state.watch,
    start() {
      if (isRunning) return;
      isRunning = true;
      leave = presence.watch({ left: rest, letGo, back: poll.start });
      const told = handing.take(of);
      if (told !== null) add(told);
      if (presence.isHere()) poll.start();
    },
    stop() {
      isRunning = false;
      rest();
      leave?.();
      leave = null;
    },
    wake: poll.wake,
    async further() {
      if (get().further.problem === null) await further();
    },
    async furtherAgain() {
      if (get().further.problem?.kind !== "refused") return further();
      // What was read does not hang together any more.
      startOver();
      await poll.wake();
    },
    write: (draft) => set({ draft, fault: null }),
    pick: (at, more) => set({ picks: picked(get().picks, at, more), fault: null }),
    async send() {
      const { draft } = get();
      const text = draft.trim();
      if (text === "") return;
      const came = await send({ kind: "message", text, about: null });
      if (came !== null && get().draft === draft) set({ draft: "" });
    },
    async halt() {
      if (!isOnItsWay("interrupt")) await send({ kind: "interrupt" });
    },
    async answer() {
      const { now, picks } = get();
      const asks = now?.asks ?? null;
      if (asks === null || asks.kind !== "question" || !isWhole(asks.questions, picks) || isOnItsWay("question")) return;
      const answers = repliesOf(asks.questions, picks);
      await send({ kind: "question", answers, asks, words: wordsOfReplies(asks.questions, answers) });
    },
    async again(id) {
      const old = get().mine.find(({ sent }) => sent.id === id);
      if (old === undefined || !old.sent.again || old.body === null) return;
      if ((await send(old.body)) !== null) put(id);
    },
    async undo(id) {
      const { mine, undoing } = get();
      const one = mine.find(({ sent }) => sent.id === id);
      if (one === undefined || one.sent.back === null || undoing !== null) return;
      set({ undoing: id });
      const answer = await exchange.undo(id);
      set({ undoing: null });
      // Too late, or nobody answered: how it stands now says which.
      if (!answer.ok) return poll.wake();
      const { draft, mine: now } = get();
      // As it is by now: its words may have been let go while the Mac thought about it.
      const body = now.find(({ sent }) => sent.id === id)?.body ?? null;
      // The words go back to where they were: into the empty field, or to what is still picked.
      const isBack = body?.kind === "question" || (body?.kind === "message" && body.about === null && draft === "");
      if (body?.kind === "message" && isBack) set({ draft: body.text });
      if (isBack) put(id);
      else set({ mine: get().mine.map((other) => (other.sent.id === id ? { ...other, sent: answer.data } : other)) });
    },
    add,
  };
}

/** Whether a message can still be undone, which holds the way to answer open. */
export const isHeld = ({ mine }: Pick<TalkingState, "mine">): boolean => mine.some(isUndoable);
