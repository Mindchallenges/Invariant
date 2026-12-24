/** The least height of one track, and the width in which it leaves the rail (board 28 B). */
const TRACK = 48;
const FORK = 46;

export interface Tracks {
  readonly width: number;
  readonly height: number;
  /** For each track, the curve by which it leaves the rail and the one by which it joins it again. */
  readonly rows: readonly { readonly leaves: string; readonly joins: string }[];
}

/** The drawing of a line that splits into `count` tracks. There is no most. */
export function tracks(count: number): Tracks {
  const height = count * TRACK;
  const rail = height / 2;
  return {
    width: FORK,
    height,
    rows: Array.from({ length: count }, (_none, n) => {
      const own = (n + 0.5) * TRACK;
      return {
        leaves: `M0 ${rail} C26 ${rail} 14 ${own} ${FORK} ${own}`,
        joins: `M0 ${own} C32 ${own} 20 ${rail} ${FORK} ${rail}`,
      };
    }),
  };
}
