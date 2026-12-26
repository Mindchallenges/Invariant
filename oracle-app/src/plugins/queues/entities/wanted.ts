import type { AddingPlan, AfterTask, NewTask, TaskPick, TaskPicks } from "./contract";

/** What was picked from a list, with its words, so that it can still be named once it is not there any more. */
export type Picked = Pick<TaskPick, "value" | "short">;

/** How the one sentence says it: what was picked, or the project's own. */
export const shortOf = ({ picks }: TaskPicks, picked: Picked | null): string =>
  picks.find(({ value }) => value === (picked?.value ?? null))?.short ?? picked?.short ?? "";

/** A new task as it is typed and picked. A null is as the project has it. */
export interface Wanted {
  readonly words: string;
  readonly project: string;
  readonly place: NewTask["place"];
  readonly after: AfterTask | null;
  readonly route: Picked | null;
  readonly model: Picked | null;
  readonly effort: Picked | null;
}

/** For a project nothing was picked for yet, whose words may be there already. */
export const wantedIn = (project: string, words = ""): Wanted => ({
  words, project, place: "end", after: null, route: null, model: null, effort: null,
});

export const isBlank = ({ words }: Wanted): boolean => words.trim() === "";

/** What the Mac is asked about. */
export const taskOf = ({ words, project, place, after, route, model, effort }: Wanted): NewTask => ({
  words,
  project,
  place,
  after: place === "after" ? (after?.key ?? null) : null,
  route: route?.value ?? null,
  model: model?.value ?? null,
  effort: effort?.value ?? null,
});

/** What outlives a reload of the tab: words the Mac found nothing private in, and the change that was begun with them. */
export interface KeptTask {
  readonly wanted: Wanted;
  readonly run: AddingPlan | null;
}

export const textOf = (kept: KeptTask): string => JSON.stringify(kept);

/**
 * What a project's sheet begins with. A change that goes on is followed whichever sheet is
 * opened. Words typed in another project's come along, and what was picked for it does not.
 */
export function keptIn(text: string | null, project: string): KeptTask {
  const kept = read(text);
  if (kept === null) return { wanted: wantedIn(project), run: null };
  if (kept.run !== null || kept.wanted.project === project) return kept;
  return { wanted: wantedIn(project, kept.wanted.words), run: null };
}

/** Whether what is kept has one of these words, found private since: in this project, or in the one it was brought to. */
export const holdsAny = (text: string | null, marks: readonly string[]): boolean => {
  const words = read(text)?.wanted.words ?? "";
  return marks.some((mark) => words.includes(mark));
};

function read(text: string | null): KeptTask | null {
  if (text === null) return null;
  try {
    const kept = JSON.parse(text) as Partial<KeptTask> | null;
    return typeof kept?.wanted?.words === "string" ? { wanted: kept.wanted, run: kept.run ?? null } : null;
  } catch {
    return null;
  }
}

/** What stands in the place of the main button: it waits, it cannot be used yet, it can, or only the line for the Mac. */
export type Press = "wait" | "nothing" | "add" | "at-the-mac";

/** @param passkeys whether this browser can ask for one; the Mac knows the rest */
export function pressOf(plan: AddingPlan | null, waits: boolean, passkeys: boolean): Press {
  if (waits) return "wait";
  if (plan === null || plan.turn === null) return "nothing";
  return !plan.locked || (passkeys && plan.signing?.can === true) ? "add" : "at-the-mac";
}
