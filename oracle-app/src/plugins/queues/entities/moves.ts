/** How many stand before now, at now and after it, a count at an end among them. */
export interface Row {
  readonly before: number;
  readonly now: number;
  readonly after: number;
}

const inside = (at: number, count: number): number | null => (at >= 0 && at < count ? at : null);

/**
 * Where a key leads from the stop at `at`, all counted in the order of the page;
 * null for nowhere. Several at now are tracks above each other: Up and Down go
 * through them, Left and Right leave them for what is before and after.
 */
export function acrossTo(at: number, key: string, { before, now, after }: Row): number | null {
  const count = before + now + after;
  const past = before + now;
  const onTrack = now > 1 && at >= before && at < past;
  switch (key) {
    case "ArrowLeft":
      if (onTrack) return inside(before - 1, count);
      return at === past && now > 1 ? before : inside(at - 1, count);
    case "ArrowRight":
      return inside(onTrack ? past : at + 1, count);
    case "ArrowUp":
      return onTrack && at > before ? at - 1 : null;
    case "ArrowDown":
      return onTrack && at < past - 1 ? at + 1 : null;
    default:
      return toEnd(key, count);
  }
}

/** The same where every stop stands under the one before it. */
export function downTo(at: number, key: string, count: number): number | null {
  if (key === "ArrowUp") return inside(at - 1, count);
  if (key === "ArrowDown") return inside(at + 1, count);
  return toEnd(key, count);
}

function toEnd(key: string, count: number): number | null {
  if (key === "Home") return inside(0, count);
  return key === "End" ? inside(count - 1, count) : null;
}
