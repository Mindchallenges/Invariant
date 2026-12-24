import type { Setting, SettingChoice } from "./contract";

/** What the user has picked or typed, and not saved yet. A null value is nothing set. */
export interface Draft {
  readonly value: string | null;
  readonly everywhere: boolean;
}

/** Several choices as the engine takes them, always in the setting's own order. */
export function severalOf(choices: readonly SettingChoice[], picked: readonly (string | null)[]): string {
  return choices.filter(({ value }) => picked.includes(value)).map(({ value }) => value).join(", ");
}

export const pickedOf = (value: string | null): readonly string[] =>
  value === null || value === "" ? [] : value.split(", ");

/** How the setting stands, as a draft nobody touched. */
export function standingOf({ by, choices, typed }: Setting): Draft {
  const now = choices.filter((choice) => choice.now).map((choice) => choice.value);
  return { value: by === "several" ? severalOf(choices, now) : typed, everywhere: false };
}

export function isTouched(draft: Draft, setting: Setting): boolean {
  return draft.everywhere || draft.value !== standingOf(setting).value;
}

export interface Hours {
  readonly from: string;
  readonly to: string;
}

/** "8-20" as its two hours; an empty one is not picked yet. */
export function hoursOf(value: string | null): Hours {
  const [from = "", to = ""] = (value ?? "").split("-");
  return { from, to };
}

export const spanOf = ({ from, to }: Hours): string => `${from}-${to}`;

/**
 * Whether there is something to ask the Mac about: not a field just emptied to
 * type anew, which must not pass for "nothing set", and not half a span.
 */
export function isWhole({ value }: Draft, { by }: Setting): boolean {
  if (value === null || by === "entries" || by === "several") return true;
  if (by === "hours") return /^\d+-\d+$/.test(value);
  return value.trim() !== "";
}
