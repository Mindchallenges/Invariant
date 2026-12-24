import type { Action, Card } from "./contract";

/** The first words of a card stand out and say whose it is; the rest is what is asked. */
export function headOf({ name, says }: Pick<Card, "name" | "says">): readonly [string | null, string] {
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
