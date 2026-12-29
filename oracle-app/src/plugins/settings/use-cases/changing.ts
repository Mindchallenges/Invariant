import { type Setting, getSetting, postSettingsPlan } from "../entities/contract";
import { type Draft, isTouched, isWhole, standingOf } from "../entities/draft";
import { createPoll } from "../../../sdk/use-cases";
import { type Drafting, type DraftingPorts, type DraftingState, createDrafting } from "./drafting";

/** Milliseconds without a letter before what is typed is asked about. */
export const REST = 600;
/** The most a mapping, a command or a rule's words may be, in bytes, as their routes take it. */
export const MOST = 16_384;

export type ChangingState = DraftingState<Setting, Draft>;

/** One setting and what the user picked for it. */
export interface Changing extends Omit<Drafting<Setting, Draft>, "become"> {
  pick(value: string | null): void;
  /** The same for a field, asked about once the typing rests. */
  write(value: string | null): void;
  everywhere(on: boolean): void;
}

export interface ChangingParts extends DraftingPorts {
  readonly project: string;
  readonly key: string;
  /** The Mac has changed something: what else shows it should look again. */
  readonly onChanged: () => void;
}

/** Which setting of which project it is, for what is kept of it. */
export const settingOf = (project: string, key: string): string => JSON.stringify([project, key]);

export function createChanging({ project, key, onChanged, ...ports }: ChangingParts): Changing {
  const { reader, sender, clock } = ports;
  const { become, ...drafting } = createDrafting<Setting, Draft>({
    ...ports,
    of: settingOf(project, key),
    source: createPoll(reader.again(getSetting, { query: { project, key } }), clock),
    plan: (draft) => sender.send(postSettingsPlan, { project, key, ...draft }, { most: MOST, changes: [] }),
    isOpen: ({ by }) => by !== "nothing",
    isTouched,
    isWhole,
    onChanged,
  });
  const is = (value: string | null) => (_: Setting, draft: Draft | null) => ({ value, everywhere: draft?.everywhere ?? false });
  return {
    ...drafting,
    pick: (value) => become(is(value)),
    write: (value) => become(is(value), REST),
    everywhere: (on) => become((setting, draft) => ({ ...(draft ?? standingOf(setting)), everywhere: on })),
  };
}
