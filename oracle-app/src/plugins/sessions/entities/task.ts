import type { Part, Step, Task } from "./contract";
import type { Choice, Typed } from "./told";

/** The way a choice means, where that rule still stops the task and still has it. */
export const wayIn = (task: Pick<Task, "stopped">, { rule, way }: Choice) =>
  task.stopped.find((one) => one.rule === rule)?.ways?.open.find(({ id }) => id === way) ?? null;

/** What was typed to a way that is not there any more. */
export const leftOver = (task: Pick<Task, "stopped"> | null, typed: readonly Typed[]): readonly Typed[] =>
  typed.filter((one) => task === null || wayIn(task, one) === null);

/** The screen of a conversation, here or on today's page. */
export const CONVERSATION = "conversation";

/** Whether a step leads to the agent's own conversation. */
export const opensTalk = (step: Step | null): boolean => step?.action.opens?.to === CONVERSATION;

/** Where a part of the route stands, seen from the one the task is at. */
export type Stands = "behind" | "here" | "ahead";

/** Without one that is here all of them are behind: the task has been through. */
export function placed(parts: readonly Part[]): readonly { readonly part: Part; readonly stands: Stands }[] {
  const here = parts.findIndex((part) => part.here);
  return parts.map((part, at) => ({ part, stands: here < 0 || at < here ? "behind" : at === here ? "here" : "ahead" }));
}
