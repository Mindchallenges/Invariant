import type { Conversation, Earlier, Prompt, Turn } from "./contract";

/** A conversation as far as the page has read it: how it stands now, and every turn that was read. */
export interface Talk {
  readonly now: Conversation;
  readonly turns: readonly Turn[];
  /** What to ask for what is further back, or null. */
  readonly earlier: string | null;
  /** Why the reading ends there, or null. */
  readonly unread: string | null;
}

/** The newest answer, joined to what is there: its turns take the place of the one they join and of all after it. */
export function joined(before: Talk | null, now: Conversation): Talk {
  const at = before === null || now.joins === null ? -1 : before.turns.findIndex(({ key }) => key === now.joins);
  if (before === null || at < 0) return { now, turns: now.turns, earlier: now.earlier, unread: now.unread };
  const turns = now.turns.length === 0 ? before.turns : [...before.turns.slice(0, at), ...now.turns];
  // How far back it was read is the page's to know: the Mac speaks of the newest alone.
  return { now, turns, earlier: before.earlier, unread: before.unread };
}

/** With what was said before it. */
export function withEarlier(talk: Talk, { turns, earlier, unread }: Earlier): Talk {
  const known = new Set(talk.turns.map(({ key }) => key));
  return { ...talk, turns: [...turns.filter(({ key }) => !known.has(key)), ...talk.turns], earlier, unread };
}

/** What the next read says of what is there, so that it brings only what is new. */
export type Known = Readonly<Record<string, string>>;

export function knownOf(talk: Talk | null): Known {
  const after = talk?.turns.at(-1)?.key;
  return talk === null || after === undefined ? {} : { after, mark: talk.now.mark };
}

/** A name for what is asked, the same for the same: a number, so that nothing of its text is held by it. */
export const nameOfAsk = (asks: Prompt): number => [...JSON.stringify(asks)].reduce((name, letter) => (Math.imul(name, 31) + letter.codePointAt(0)!) | 0, 7);

/** Whether two reads ask the same of the user. */
export const isSameAsk = (one: Prompt | null, other: Prompt | null): boolean => JSON.stringify(one) === JSON.stringify(other);
