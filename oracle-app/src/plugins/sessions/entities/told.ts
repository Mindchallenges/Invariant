import type { Sent } from "./contract";

/** One way past one rule, by their ids. */
export interface Choice {
  readonly rule: string;
  readonly way: string;
}

/** What is typed to a way, for the agent. */
export interface Typed extends Choice {
  readonly text: string;
}

/** A choice that was sent: its way's title, and by which name its conversation and the Mac know it. */
export interface Told extends Choice {
  readonly title: string;
  readonly of: string;
  readonly id: string;
}

/** What outlives a reload of the page. */
export interface Keeping {
  readonly typed: readonly Typed[];
  readonly told: Told | null;
}

export const NOTHING: Keeping = { typed: [], told: null };

export const isSame = (one: Choice, other: Choice): boolean => one.rule === other.rule && one.way === other.way;

/** With this text to that way; an empty one leaves nothing. */
export const written = (typed: readonly Typed[], choice: Choice, text: string): readonly Typed[] => [
  ...typed.filter((one) => !isSame(one, choice)),
  ...(text === "" ? [] : [{ rule: choice.rule, way: choice.way, text }]),
];

export const textTo = (typed: readonly Typed[], choice: Choice): string =>
  typed.find((one) => isSame(one, choice))?.text ?? "";

/** What is typed to the ways past one rule, by the way. */
export const textsOf = (typed: readonly Typed[], rule: string): Readonly<Record<string, string>> =>
  Object.fromEntries(typed.filter((one) => one.rule === rule).map(({ way, text }) => [way, text]));

/**
 * What a sending has come to: it is still on its way, it arrived, it may be sent
 * once more, or sending it once more helps nobody.
 */
export type Outcome = "going" | "arrived" | "back" | "stuck";

const OUTCOMES: Readonly<Record<Sent["state"], Outcome>> = {
  held: "going",
  queued: "going",
  due: "going",
  typed: "going",
  delivered: "arrived",
  cancelled: "back",
  not_confirmed: "stuck",
  refused: "stuck",
  dropped: "stuck",
};

export const outcomeOf = ({ state, again }: Pick<Sent, "state" | "again">): Outcome => (again ? "back" : OUTCOMES[state]);

const isText = (value: unknown): value is string => typeof value === "string";
const has = (value: unknown, names: readonly string[]): boolean =>
  typeof value === "object" && value !== null && names.every((name) => isText((value as Record<string, unknown>)[name]));

export const textOf = (keeping: Keeping): string | null =>
  keeping.typed.length === 0 && keeping.told === null ? null : JSON.stringify(keeping);

/** What was kept, or nothing: an older page may have kept it otherwise. */
export function keepingOf(text: string | null): Keeping {
  try {
    const kept: unknown = JSON.parse(text ?? "null");
    if (typeof kept === "object" && kept !== null && "typed" in kept && "told" in kept) {
      const { typed, told } = kept;
      const isTyped = Array.isArray(typed) && typed.every((one) => has(one, ["rule", "way", "text"]));
      if (isTyped && (told === null || has(told, ["rule", "way", "title", "of", "id"]))) return kept as Keeping;
    }
  } catch {
    // Not ours, or cut off: it begins anew.
  }
  return NOTHING;
}
