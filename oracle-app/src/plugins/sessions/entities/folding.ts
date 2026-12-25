/** What of the head and the foot is open; the other is one row. */
export interface Open {
  readonly head: boolean;
  readonly foot: boolean;
}

/** As the screen opens. */
export const OPEN: Open = { head: true, foot: true };

/** What the reader did: scrolled this many pixels, or tapped the upper or the lower row. */
export type Happened = { readonly kind: "read"; readonly by: number } | { readonly kind: "head" | "foot" };

/** From how many pixels on somebody reads, and did not only touch the page. */
const READS = 24;

/**
 * What is open after that (ADR-045 ruling 36). Nothing opens but by a tap.
 *
 * @param isHeld the foot stays open: its field has the keyboard, or a message can still be undone
 */
export function folded(open: Open, happened: Happened, isHeld: boolean): Open {
  const next = after(open, happened, isHeld && open.foot);
  return next.head === open.head && next.foot === open.foot ? open : next;
}

function after(open: Open, happened: Happened, foot: boolean): Open {
  switch (happened.kind) {
    case "read":
      return happened.by < READS ? open : { head: false, foot };
    case "head":
      return { head: true, foot };
    case "foot":
      return { head: false, foot: true };
  }
}
