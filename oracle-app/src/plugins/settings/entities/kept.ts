import type { Planned } from "./contract";
import type { Draft } from "./draft";

/** What outlives a reload of the page: the draft, and the change that was begun. */
export interface KeptChange {
  readonly project: string;
  readonly key: string;
  readonly draft: Draft | null;
  readonly run: Planned | null;
}

export const textOf = (kept: KeptChange): string => JSON.stringify(kept);

/** What was kept of this setting, or null: of another one, of an older page, or none. */
export function keptOf(text: string | null, project: string, key: string): KeptChange | null {
  if (text === null) return null;
  try {
    const kept = JSON.parse(text) as KeptChange;
    return kept.project === project && kept.key === key ? kept : null;
  } catch {
    return null;
  }
}
