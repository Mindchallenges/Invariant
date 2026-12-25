import type { About, Prompt, Reply, Sent, Turn } from "./contract";
import { outcomeOf } from "./told";

/** What is sent into a conversation. `words` is what stands there for it. */
export type Outgoing =
  | { readonly kind: "message"; readonly text: string; readonly about: About | null }
  | { readonly kind: "interrupt" }
  | { readonly kind: "question"; readonly answers: readonly Reply[]; readonly asks: Prompt; readonly words: string }
  | { readonly kind: "permission"; readonly choice: number; readonly turn: string; readonly words: string };

/** One sending of this device, with what only this page knows of it. */
export interface Mine {
  readonly sent: Sent;
  /** What it says; null where the page was loaded after it was sent. */
  readonly text: string | null;
  /** To send it once more. */
  readonly body: Outgoing | null;
  /** The last turn before it was sent, or null where nobody knows. */
  readonly since: string | null;
  /** The last turn while it was on its way: it stands after that one. */
  readonly place: string | null;
  /** The turn it has become, by its key, once its words are let go. */
  readonly turn: string | null;
  /** The Mac knows no more of it. */
  readonly isLost: boolean;
}

export const isGoing = ({ sent, isLost }: Mine): boolean => !isLost && outcomeOf(sent) === "going";

/** Whether it can still be undone; one that waits for the agent can be taken back, for as long as it waits. */
export const isUndoable = (mine: Mine): boolean => isGoing(mine) && mine.sent.until !== null && mine.sent.back !== null;

/**
 * What was sent, after one more answer of the Mac.
 *
 * @param last the newest turn there is now
 * @param isSending one is on its way that nobody has a name for yet: an unknown one may be that
 */
export function followed(mine: readonly Mine[], sends: readonly Sent[], last: string | null, isSending: boolean): readonly Mine[] {
  const now = new Map(sends.map((sent) => [sent.id, sent]));
  const known = mine.map((one) => {
    const sent = now.get(one.sent.id);
    now.delete(one.sent.id);
    if (sent === undefined) return isGoing(one) ? { ...one, isLost: true } : one;
    return { ...one, sent, isLost: false, place: isGoing(one) ? last : one.place };
  });
  if (isSending) return known;
  // One that arrived before the page was loaded is among the turns, and one that was taken back is nowhere.
  const others = [...now.values()].filter((sent) => outcomeOf(sent) !== "arrived" && sent.state !== "cancelled");
  return [...known, ...others.map((sent) => ({ sent, text: null, body: null, since: null, place: last, turn: null, isLost: false }))];
}

/** What is drawn: a turn, with what became of it where it came from here, or a sending that is no turn yet. */
export type Laid =
  | { readonly kind: "turn"; readonly turn: Turn; readonly mine: Mine | null }
  | { readonly kind: "sent"; readonly mine: Mine };

/** The turns with what was sent from here, each where it belongs. */
export function laidOut(turns: readonly Turn[], mine: readonly Mine[]): readonly Laid[] {
  const placeOf = new Map(turns.map(({ key }, at) => [key, at]));
  const taken = new Map<number, Mine>();
  const after = new Map<number, Mine[]>();
  for (const one of mine) {
    if (one.turn !== null) {
      const its = placeOf.get(one.turn);
      // Its turn is not read here any more, and it is not known where it stood.
      if (its !== undefined) taken.set(its, one);
      continue;
    }
    const from = placeOf.get(one.since ?? "") ?? -1;
    const isIt = ({ by, text }: Turn, at: number) => at > from && by === "you" && !taken.has(at) && text.trim() === one.text?.trim();
    const at = outcomeOf(one.sent) === "arrived" ? turns.findIndex(isIt) : -1;
    if (at >= 0) taken.set(at, one);
    else {
      const place = placeOf.get(one.place ?? "") ?? turns.length - 1;
      after.set(place, [...(after.get(place) ?? []), one]);
    }
  }
  const sentAfter = (at: number): Laid[] => (after.get(at) ?? []).map((one) => ({ kind: "sent", mine: one }));
  return [...sentAfter(-1), ...turns.flatMap((turn, at): Laid[] => [{ kind: "turn", turn, mine: taken.get(at) ?? null }, ...sentAfter(at)])];
}

/**
 * The same with none of its words, after nobody has looked for a while (DEC_ADR_029_D30):
 * its line stays, where it is, and what could send it once more is gone with them.
 */
export function withoutWords(mine: readonly Mine[], turns: readonly Turn[]): readonly Mine[] {
  const turnOf = new Map(laidOut(turns, mine).flatMap((one) => (one.kind === "turn" && one.mine !== null ? [[one.mine, one.turn.key] as const] : [])));
  return mine.map((one) => ({ ...one, sent: { ...one.sent, text: null }, text: null, body: null, turn: one.turn ?? turnOf.get(one) ?? null }));
}
