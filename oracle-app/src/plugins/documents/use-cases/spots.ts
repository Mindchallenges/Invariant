import type { Kept } from "../../../sdk/use-cases";
import type { Spot } from "../entities/parts";
import { type Where, nameOf } from "../entities/where";

/** Enough to come back to what was read lately, and little to read at each start. */
const MOST = 60;

type Text = Pick<Where, "project" | "page" | "draft">;

/** Where somebody stopped reading in each text, kept by this browser alone. */
export interface Spots {
  of(text: Text): Spot | null;
  keep(text: Text, spot: Spot | null): void;
}

export function createSpots(kept: Kept): Spots {
  function all(): [string, Spot][] {
    try {
      const read: unknown = JSON.parse(kept.read() ?? "[]");
      return Array.isArray(read) ? read : [];
    } catch {
      // Somebody else's text, or half of one: nothing was kept.
      return [];
    }
  }
  return {
    of: (text) => all().find(([name]) => name === nameOf(text))?.[1] ?? null,
    keep(text, spot) {
      const others = all().filter(([name]) => name !== nameOf(text));
      const next = spot === null ? others : [...others, [nameOf(text), spot]];
      kept.write(JSON.stringify(next.slice(-MOST)));
    },
  };
}
