import {
  type Conversation,
  type Sent,
  getConversation,
  postConversationAnswer,
  postConversationChoice,
  postConversationSend,
  postConversationStop,
  postConversationUndo,
} from "../entities/contract";
import { type Mine, type Outgoing, withoutWords } from "../entities/mine";
import { type Known, isSameAsk } from "../entities/talk";
import { type Answer, type Clock, type Problem, type Reader, type Sender, answered, happened } from "../../../sdk/use-cases";

import type { Presence } from "./presence";

/** Milliseconds between two looks for a sending nobody answered. */
const LOOK = 5000;

/** The Mac takes a turn for two minutes. An older one than this is not worth the try. */
const GOOD_FOR = 60_000;

/** The most bytes a message or an answer may have, as their routes take them. */
const MOST_BYTES = 32 * 1024;

/**
 * Why nothing was sent. `not-arrived`: nobody answered, and the Mac knows of none.
 * `closed`: nothing can be sent there now. `changed`: something else is asked by now.
 */
export type WhyNot = Problem | { readonly kind: "not-arrived" } | { readonly kind: "changed" } | { readonly kind: "closed"; readonly says: string | null };

/** Who sends: whether they still wait for it, and to be told that nobody answered. */
export interface Sends {
  isOver(): boolean;
  unsure(): void;
}

/**
 * One conversation as the Mac has it, for all of a screen that reads it or sends to
 * it. Each read gives a turn that is good for one sending and ends the one before, so
 * everything goes through here, one after the other. Nothing is sent twice.
 */
export interface Exchange {
  /** What is new for somebody who knows this much; all of it where nothing is known. */
  read(known: Known): Promise<Answer<Conversation>>;
  /** How things stand now, for who needs no turns. */
  look(): Promise<Answer<Conversation>>;
  /** The newest answer without its turns, or null: how things stand. */
  newest(): Conversation | null;
  /** Lets go of what was read. */
  forget(): void;
  send(going: Outgoing, by: Sends): Promise<Mine | WhyNot>;
  undo(id: string): Promise<Answer<Sent>>;
}

export interface ExchangeParts {
  readonly reader: Reader;
  readonly sender: Sender;
  readonly clock: Clock;
  readonly presence: Presence;
}

const NOT_ARRIVED: WhyNot = { kind: "not-arrived" };

/** Whether asking once more would be answered the same. */
export const isFinal = ({ kind }: Problem): boolean => kind === "refused" || kind === "unpaired";

export const isMine = (one: Mine | WhyNot): one is Mine => "sent" in one;

/** What stands in the conversation for it, until the Mac says how it words it. */
const wordsOf = (going: Outgoing): string | null => (going.kind === "message" ? going.text : going.kind === "interrupt" ? null : going.words);

function createExchange(of: string, { reader, sender, clock, presence }: ExchangeParts): Exchange {
  let newest: Conversation | null = null;
  /** The key of the last turn, also where the newest answer brought none. */
  let known: Known = {};
  let isSpent = true;
  let readAt = 0;
  let last: Promise<unknown> = Promise.resolve();
  /** What was taken back. The Mac lists it no more, and whoever follows it here should not take it for lost. */
  const undone = new Map<string, Sent>();

  /** One thing at a time, in the order they were asked for. */
  function inTurn<T>(does: () => Promise<T>): Promise<T> {
    const mine = last.then(does, does);
    last = mine.catch(() => undefined);
    return mine;
  }

  async function read(asked: Known): Promise<Answer<Conversation>> {
    const times = presence.times();
    const answer = await reader.read(getConversation, { query: { of, ...asked } });
    if (!answer.ok) return answer;
    const now = { ...answer.data, sends: [...answer.data.sends.filter(({ id }) => !undone.has(id)), ...undone.values()] };
    // It was under way when all texts were let go: whoever asked may look at it, and nothing of it stays here.
    if (times !== presence.times() || presence.isBare()) return answered(now, answer.age);
    // Typed, arrived or refused: later than it was sent, and other screens may show what it changed.
    const stood = new Map(newest?.sends.map((sent) => [sent.id, sent.state]));
    if (now.sends.some(({ id, state }) => stood.has(id) && stood.get(id) !== state)) happened();
    const key = now.turns.at(-1)?.key ?? asked["after"];
    known = key === undefined ? {} : { after: key, mark: now.mark };
    [newest, isSpent, readAt] = [{ ...now, turns: [] }, false, clock.now()];
    return answered(now, answer.age);
  }

  const isGood = () => newest !== null && newest.turn !== null && !isSpent && clock.now() - readAt < GOOD_FOR;

  function post(going: Outgoing, turn: string): Promise<Answer<Sent>> {
    switch (going.kind) {
      case "message":
        return sender.send(postConversationSend, { of, turn, text: going.text, about: going.about }, { most: MOST_BYTES });
      case "interrupt":
        return sender.send(postConversationStop, { of, turn });
      case "question":
        return sender.send(postConversationAnswer, { of, turn, answers: going.answers }, { most: MOST_BYTES });
      case "permission":
        return sender.send(postConversationChoice, { of, turn: going.turn, choice: going.choice });
    }
  }

  const mineOf = (sent: Sent, going: Outgoing): Mine => {
    const since = known["after"] ?? null;
    return { sent, text: sent.text ?? wordsOf(going), body: going, since, place: since, turn: null, isLost: false };
  };

  /** Nobody answered. It is looked for among what this device sent. */
  async function sought(going: Outgoing, before: readonly Sent[], by: Sends): Promise<Mine | WhyNot> {
    by.unsure();
    const old = new Set(before.map(({ id }) => id));
    for (;;) {
      // Nothing is looked for where nobody sees it. The turns that come with the answer would stay here.
      await presence.here();
      if (by.isOver()) return NOT_ARRIVED;
      const now = await inTurn(() => read(known));
      if (now.ok) {
        const found = now.data.sends.find(({ id, kind }) => kind === going.kind && !old.has(id) && !undone.has(id));
        return found === undefined ? NOT_ARRIVED : mineOf(found, going);
      }
      if (isFinal(now.problem)) return now.problem;
      await new Promise<void>((go) => void clock.after(LOOK, go));
    }
  }

  function forget(): void {
    newest = null;
    known = {};
  }
  // For as long as the screen is there, which is as long as this is.
  presence.watch({ letGo: forget });

  return {
    read: (asked) => inTurn(() => read(asked)),
    look: () => inTurn(() => read(known)),
    newest: () => newest,
    forget,
    async send(going, by) {
      const times = presence.times();
      /** Its words were let go meanwhile, so its line comes without them (DEC_ADR_029_D30). */
      const kept = (one: Mine | WhyNot): Mine | WhyNot => (isMine(one) && times !== presence.times() ? (withoutWords([one], [])[0] ?? one) : one);
      let before: readonly Sent[] = [];
      const answer = await inTurn(async (): Promise<Answer<Sent> | WhyNot> => {
        let stands = newest;
        if (!isGood()) {
          const now = await read(known);
          if (!now.ok) return now.problem;
          stands = now.data;
        }
        const { turn = null, asks = null, sends = [], may } = stands ?? {};
        if (going.kind === "question" && !isSameAsk(asks, going.asks)) return { kind: "changed" };
        if (turn === null) return { kind: "closed", says: may?.why_not ?? null };
        before = sends;
        isSpent = true;
        return post(going, turn);
      });
      if (!("ok" in answer)) return answer;
      if (answer.ok) return kept(mineOf(answer.data, going));
      return answer.problem.kind === "unreached" ? kept(await sought(going, before, by)) : answer.problem;
    },
    undo: (id) =>
      inTurn(async () => {
        const answer = await sender.send(postConversationUndo, { id });
        if (answer.ok) undone.set(id, answer.data);
        return answer;
      }),
  };
}

/** The conversations of one screen, each made once however many ask for it. */
export type Exchanges = (of: string) => Exchange;

export function createExchanges(parts: ExchangeParts): Exchanges {
  const made = new Map<string, Exchange>();
  return (of) => {
    const exchange = made.get(of) ?? createExchange(of, parts);
    made.set(of, exchange);
    return exchange;
  };
}
