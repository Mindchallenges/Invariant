/** The ports of this part, each an Adapter's (docs/patterns, gof.adapter), filled in `adapters/`. */

/** How far down the library was, noted in the step of the history that shows it. */
export interface Steps {
  /** Notes it, for whoever comes back to this step. */
  keep(down: number): void;
  /** What was noted; null for a step that is new. */
  kept(): number | null;
}

/** Whether somebody can see the page: it is the one in front, on a screen that is on. */
export interface Front {
  is(): boolean;
}
