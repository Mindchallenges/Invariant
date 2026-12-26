import type { Opened, Opening, OpeningPlan, WorkChoice } from "./contract";

/** A new conversation as it is typed and picked, in one project. */
export interface WantedTalk {
  readonly name: string;
  /** Its first message. */
  readonly words: string;
  /** With its words, so that it can still be named once it cannot be picked any more. Null is as the project has it. */
  readonly model: Pick<WorkChoice, "value" | "says"> | null;
}

export const NOTHING_WANTED: WantedTalk = { name: "", words: "", model: null };

const orNull = (typed: string): string | null => (typed.trim() === "" ? null : typed);

export const isNothing = ({ name, words, model }: WantedTalk): boolean => orNull(name) === null && orNull(words) === null && model === null;

/** The first message, or null where only blanks were typed. */
export const messageOf = ({ words }: WantedTalk): string | null => orNull(words);

/** What the Mac is asked about. */
export const openingOf = (project: string, wanted: WantedTalk): Opening => ({
  project,
  name: orNull(wanted.name),
  words: messageOf(wanted),
  model: wanted.model?.value ?? null,
});

/** How the row says it: what was picked, or the project's own. */
export const modelOf = (models: readonly WorkChoice[], { model }: WantedTalk): string =>
  models.find(({ value }) => value === (model?.value ?? null))?.says ?? model?.says ?? "";

/** What outlives a reload of the tab: what the Mac found nothing private in, and the change that was begun with it. */
export interface KeptTalk {
  readonly wanted: WantedTalk;
  readonly run: OpeningPlan | null;
}

/** A draft for each project, in one text. */
type Drafts = Readonly<Record<string, KeptTalk>>;

const textOf = (drafts: Drafts): string | null => (Object.keys(drafts).length === 0 ? null : JSON.stringify(drafts));

/** What a project's sheet begins with. */
export const keptIn = (text: string | null, project: string): KeptTalk => draftsIn(text)[project] ?? { wanted: NOTHING_WANTED, run: null };

/** The text with this project's draft in it, or without one; null where none is left. */
export function withKept(text: string | null, project: string, kept: KeptTalk | null): string | null {
  const { [project]: _before, ...others } = draftsIn(text);
  return textOf(kept === null ? others : { ...others, [project]: kept });
}

/** The text without the drafts that hold one of these words: found private in one project, they are kept for none. */
export const withoutWords = (text: string | null, marks: readonly string[]): string | null =>
  textOf(
    Object.fromEntries(
      Object.entries(draftsIn(text)).filter(([, { wanted }]) => !marks.some((mark) => wanted.name.includes(mark) || wanted.words.includes(mark))),
    ),
  );

function draftsIn(text: string | null): Drafts {
  if (text === null) return {};
  try {
    const drafts = JSON.parse(text) as Readonly<Record<string, KeptTalk | null>> | null;
    return Object.fromEntries(Object.entries(drafts ?? {}).filter((entry): entry is [string, KeptTalk] => isDraft(entry[1])));
  } catch {
    return {};
  }
}

const isDraft = (kept: KeptTalk | null): kept is KeptTalk => typeof kept?.wanted?.name === "string" && typeof kept.wanted.words === "string";

/** What stands in the place of the main button: it waits, it cannot be used, it can, or only the line for the Mac. */
export type Press = "wait" | "nothing" | "open" | "at-the-mac";

/** @param passkeys whether this browser can ask for one; the Mac knows the rest */
export function pressOf(plan: OpeningPlan | null, waits: boolean, passkeys: boolean): Press {
  if (waits) return "wait";
  if (plan === null || plan.turn === null) return "nothing";
  return !plan.locked || (passkeys && plan.signing?.can === true) ? "open" : "at-the-mac";
}

/** How one that was opened stands: it is there, it is looked for, or it is not to be seen. */
export type End = "there" | "looked-for" | "unseen";

export function endOf({ conversation, waits }: Pick<Opened, "conversation" | "waits">): End {
  if (conversation !== null) return "there";
  return waits ? "looked-for" : "unseen";
}
