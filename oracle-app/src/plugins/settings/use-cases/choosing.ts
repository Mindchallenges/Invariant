import { type TaskModel, getSettingsTask, postSettingsTaskPlan } from "../entities/contract";
import { type Picked, hasNow, isAnother } from "../entities/picked";
import { createPoll } from "../../../sdk/use-cases";
import { type Drafting, type DraftingPorts, type DraftingState, createDrafting } from "./drafting";

export type ChoosingState = DraftingState<TaskModel, Picked>;

/** What one waiting task works with, and what the user picked in its two lists: one plan and one yes for both. */
export interface Choosing extends Omit<Drafting<TaskModel, Picked>, "become"> {
  /** One of a list. The other list stays as it was picked, or as the task has it. */
  pick(one: Partial<Picked>): void;
}

export interface ChoosingParts extends DraftingPorts {
  /** The key its stop has on the line. */
  readonly stop: string;
}

export function createChoosing({ stop, ...ports }: ChoosingParts): Choosing {
  const { reader, sender, clock } = ports;
  const { become, ...drafting } = createDrafting<TaskModel, Picked>({
    ...ports,
    of: stop,
    source: createPoll(reader.again(getSettingsTask, { query: { stop } }), clock),
    plan: (picked) => sender.send(postSettingsTaskPlan, { stop, ...picked }, { changes: [] }),
    isOpen: ({ fixed }) => fixed === null,
    isTouched: isAnother,
    isWhole: () => true,
    // The line reads itself, and this screen reads the task.
    onChanged: () => undefined,
  });
  return { ...drafting, pick: (one) => become((task, picked) => ({ ...(picked ?? hasNow(task)), ...one })) };
}
