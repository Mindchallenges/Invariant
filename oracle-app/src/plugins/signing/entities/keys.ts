import type { NewKey, SigningKey } from "./contract";

/** One name, and the passkeys that sign with it. */
export interface Holder {
  readonly name: string;
  readonly keys: readonly SigningKey[];
}

/** The passkeys by who signs with them, both in the order they came. */
export function holdersOf(keys: readonly SigningKey[]): readonly Holder[] {
  const names = [...new Set(keys.map(({ name }) => name))];
  return names.map((name) => ({ name, keys: keys.filter((key) => key.name === name) }));
}

/** The name all of them sign with; empty where there is none, or more than one. */
export function oneName(keys: readonly SigningKey[]): string {
  const [first, ...others] = holdersOf(keys);
  return first !== undefined && others.length === 0 ? first.name : "";
}

/** Whether this device holds another passkey than that one. */
export const heldHere = (keys: readonly SigningKey[], butFor: string): boolean =>
  keys.some(({ signer, here }) => here && signer !== butFor);

/** The newest of those that wait and did not wait before. */
export function newcomerIn(waiting: readonly NewKey[], before: readonly string[]): NewKey | null {
  const others = waiting.filter(({ pending }) => !before.includes(pending));
  return others.reduce<NewKey | null>((last, one) => (last === null || one.at > last.at ? one : last), null);
}
