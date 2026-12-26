import type { Rule, RulePlanning } from "./contract";

/** What a sheet of the house rules does: one of the four things to a rule, or a new one. */
export type RuleDeed = RulePlanning["act"];

/** Which rule of which project it is about; no rule for a new one. */
export interface RuleNamed {
  readonly project: string;
  readonly rule: string | null;
}

/** What is filled in on its sheet and not signed yet, as it was typed. */
export interface RuleDraft {
  readonly path: string;
  /** A pass for one line of the file, and not for all of it. */
  readonly line: boolean;
  /** The line that was picked, by its mark. */
  readonly mark: string | null;
  readonly level: RulePlanning["level"];
  readonly title: string;
  /** Null where the words, or the places, stay as they are. */
  readonly asks: string | null;
  readonly places: string | null;
  readonly reason: string;
}

export const EMPTY: RuleDraft = {
  path: "",
  line: false,
  mark: null,
  level: null,
  title: "",
  asks: null,
  places: null,
  reason: "",
};

const FIELDS = Object.keys(EMPTY) as (keyof RuleDraft)[];

export const isUntouched = (draft: RuleDraft): boolean => FIELDS.every((field) => draft[field] === EMPTY[field]);

type Sent = Pick<RulePlanning, "path" | "mark" | "level" | "title" | "asks" | "places">;

const NOTHING: Sent = { path: null, mark: null, level: null, title: null, asks: null, places: null };

interface Deed {
  /** The fields it reads, as they are sent. */
  readonly sent: (draft: RuleDraft) => Partial<Sent>;
  /** Whether they are filled in. */
  readonly isWhole: (draft: RuleDraft) => boolean;
}

const isGiven = (text: string | null): boolean => text !== null && text.trim() !== "";
const isKept = (text: string | null): boolean => text === null || isGiven(text);

/** What each act takes, a table and no question of acts. The reason is taken by every one. */
const DEEDS: Record<RuleDeed, Deed> = {
  pass: {
    sent: ({ path, line, mark }) => ({ path: path.trim(), mark: line ? mark : null }),
    isWhole: ({ path, line, mark }) => isGiven(path) && (!line || mark !== null),
  },
  hold: { sent: ({ level }) => ({ level }), isWhole: ({ level }) => level !== null },
  words: {
    sent: ({ asks, places }) => ({ asks, places }),
    isWhole: ({ asks, places }) => (asks !== null || places !== null) && isKept(asks) && isKept(places),
  },
  remove: { sent: () => ({}), isWhole: () => true },
  add: {
    sent: ({ title, asks, places, level }) => ({ title: title.trim(), asks, places, level }),
    isWhole: ({ title, asks, places, level }) => isGiven(title) && isGiven(asks) && isGiven(places) && level !== null,
  },
};

/** Whether there is something to ask the Mac about. */
export const isFilled = (act: RuleDeed, draft: RuleDraft): boolean => isGiven(draft.reason) && DEEDS[act].isWhole(draft);

export const planningOf = ({ project, rule }: RuleNamed, act: RuleDeed, draft: RuleDraft): RulePlanning => ({
  ...NOTHING,
  ...DEEDS[act].sent(draft),
  project,
  rule,
  act,
  reason: draft.reason.trim(),
});

/** What is typed in a field, or null where it is what stands there already. */
export const newTo = (stands: string, typed: string): string | null => (typed === stands ? null : typed);

/** The places of a rule as its field has them. */
export const placesTyped = ({ places }: Pick<Rule, "places">): string => places.join(", ");

/** One place each, as the Mac reads them: a comma in curly brackets belongs to its place. */
const placesOf = (typed: string): readonly string[] =>
  typed
    .split(/,(?![^{}]*\})/)
    .map((one) => one.trim())
    .filter((one) => one !== "");

/** What goes out of where a rule holds, and what comes to it. */
export function movedOf(places: readonly string[], typed: string): { readonly gone: readonly string[]; readonly come: readonly string[] } {
  const now = placesOf(typed);
  return { gone: places.filter((one) => !now.includes(one)), come: now.filter((one) => !places.includes(one)) };
}

/** A title in the middle of a line: "how code is built". One that begins with an abbreviation keeps it. */
export const midLine = (title: string): string => (/^\p{Lu}(?!\p{Lu})/u.test(title) ? `${title.charAt(0).toLowerCase()}${title.slice(1)}` : title);
