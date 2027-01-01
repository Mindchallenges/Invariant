import type { Action, Card } from "./contract";

/** The Mac's own cards whose first sentence says it all: how much is free (boards 42 and 43). */
const WHOLE: ReadonlySet<Card["kind"]> = new Set(["space"]);

/** The first words of a card stand out and say whose it is; the rest is what is asked. */
export function headOf({ kind, name, says }: Pick<Card, "kind" | "name" | "says">): readonly [string | null, string] {
  if (WHOLE.has(kind)) return [says, ""];
  if (name === null) return [null, says];
  if (!says.startsWith(name) || /^\w/.test(says.slice(name.length))) return [`${name}:`, ` ${says}`];
  // "Billing asks: …" up to its colon, as long as that is in the first sentence.
  const colon = /^[^.?!:]*:/.exec(says.slice(name.length));
  const head = name.length + (colon?.[0].length ?? 0);
  return [says.slice(0, head), says.slice(head)];
}

/** What stands beside each other on a sheet: the two ways of moving a task. */
const PAIR: ReadonlySet<string> = new Set(["move_up", "move_down"]);

/** The actions in their order, those that belong side by side in one row. */
export function grouped(actions: readonly Action[]): readonly (readonly Action[])[] {
  const rows: Action[][] = [];
  for (const action of actions) {
    const last = rows.at(-1);
    if (last !== undefined && PAIR.has(action.id) && last.every(({ id }) => PAIR.has(id))) last.push(action);
    else rows.push([action]);
  }
  return rows;
}

/** What is asked over a suggestion's sheet before its action is: until when, or what becomes of others. */
export type Asks = "later" | "dismissing";

/** One button at the foot of a suggestion: an action as the engine has it, or what is asked first. */
export type FootButton = Action | Asks;

/** The actions of a suggestion that stand at its foot, a row for each, the first row's the main one. */
const FOOT: readonly ReadonlySet<string>[] = [
  new Set(["accept", "add_item"]),
  new Set(["start", "start_item", "bring_back"]),
  new Set(["dismiss"]),
];
/** In which of those rows each question stands, last in it. */
const ASKED: readonly (Asks | null)[] = [null, "later", "dismissing"];

/** The buttons at the foot (board 34), row by row, without a row there is nothing for. */
export function footOf(actions: readonly Action[], asks: ReadonlySet<Asks>): readonly (readonly FootButton[])[] {
  return FOOT.map((ids, row): readonly FootButton[] => {
    const asked = ASKED[row] ?? null;
    return [...actions.filter(({ id }) => ids.has(id)), ...(asked !== null && asks.has(asked) ? [asked] : [])];
  }).filter((row) => row.length > 0);
}

/** What stands with the text and not at the foot. */
export const besideFoot = (actions: readonly Action[]): readonly Action[] =>
  actions.filter(({ id }) => !FOOT.some((ids) => ids.has(id)));
