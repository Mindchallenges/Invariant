import type { Planned } from "./contract";

/** What outlives a reload of the page: the draft, and the change that was begun. */
export interface KeptChange<D, P extends Planned = Planned> {
  /** What it changes: one setting of one project, one task, or one act on one house rule. */
  readonly of: string;
  readonly draft: D | null;
  readonly run: P | null;
}

export const textOf = (kept: KeptChange<unknown>): string => JSON.stringify(kept);

/** What was kept of this one, or null: of another one, of an older page, or none. */
export function keptOf<D, P extends Planned = Planned>(text: string | null, of: string): KeptChange<D, P> | null {
  if (text === null) return null;
  try {
    const kept = JSON.parse(text) as KeptChange<D, P>;
    return kept.of === of ? kept : null;
  } catch {
    return null;
  }
}
