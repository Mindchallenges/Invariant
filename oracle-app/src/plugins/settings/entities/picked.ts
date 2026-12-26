import type { TaskModel, WorkChoice } from "./contract";

/** What is picked for a task and not saved yet. A null is as the project has it. */
export interface Picked {
  readonly model: string | null;
  readonly effort: string | null;
}

const nowOf = (choices: readonly WorkChoice[]) => choices.find((choice) => choice.now)?.value ?? null;

/** What the task has of its own now. */
export const hasNow = ({ models, efforts }: TaskModel): Picked => ({ model: nowOf(models), effort: nowOf(efforts) });

export function isAnother(picked: Picked, task: TaskModel): boolean {
  const { model, effort } = hasNow(task);
  return picked.model !== model || picked.effort !== effort;
}
