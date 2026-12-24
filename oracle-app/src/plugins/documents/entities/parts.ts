import type { NodeRead, PartRead } from "./contract";

/**
 * The parts of a long page that are on the screen (ADR-045 I21): one run of
 * neighbours, never more than these, so that a page of forty parts costs a
 * phone what one of twelve does.
 */
export const MOST_PARTS = 12;

/** Exactly where somebody reads: a block, and how far into it. */
export interface Spot {
  /** Numbers of parts and blocks mean something in one edition only. */
  readonly edition: string;
  readonly part: number;
  readonly block: number;
  /** Pixels of the block above the top of the screen. */
  readonly offset: number;
  /** The last place at or before it, which every edition may have. */
  readonly place: string | null;
}

const isTop = ({ part, block, offset }: Spot) => part === 0 && block === 0 && offset <= 0;

/** The place of a block, or of the nearest one before it that has a name; null at the top. */
export function placeOf(parts: readonly PartRead[], spot: Omit<Spot, "place">): string | null {
  if (isTop({ ...spot, place: null })) return null;
  for (const part of [...parts].reverse()) {
    if (part.number > spot.part) continue;
    const last = part.number === spot.part ? spot.block : part.blocks.length - 1;
    for (let number = last; number >= 0; number -= 1) {
      const place = part.blocks[number]?.place;
      if (place) return place;
    }
  }
  return null;
}

const names = (node: NodeRead, place: string): boolean =>
  (node.has["places"]?.split(" ").includes(place) ?? false) || node.nodes.some((one) => names(one, place));

/** Whether a place is on the screen's parts, so that nothing must be asked for. */
export const holds = (parts: readonly PartRead[], place: string): boolean =>
  parts.some(({ blocks }) => blocks.some((block) => block.place === place || names(block.node, place)));

/** Lets go of the parts farthest from the one being read. */
export function trimmed(parts: readonly PartRead[], reading: number, most = MOST_PARTS): readonly PartRead[] {
  const kept = [...parts];
  while (kept.length > most) {
    const [first, last] = [kept[0]?.number ?? 0, kept.at(-1)?.number ?? 0];
    if (reading - first > last - reading) kept.shift();
    else kept.pop();
  }
  return kept.length === parts.length ? parts : kept;
}
