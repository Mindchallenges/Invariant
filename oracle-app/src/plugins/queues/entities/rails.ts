import type { Row } from "./moves";

/** The rail beside a mark: thick through what is finished, thin through what is to come. */
export type Rail = "thick" | "thin" | "none";

/**
 * The rail before and after the item at `at`. It changes at now, else at the first
 * stop that is to come, and ends with the line.
 */
export function railsOf(at: number, { before, now, after }: Row): readonly [Rail, Rail] {
  const last = before + now + after - 1;
  return [at === 0 ? "none" : at <= before ? "thick" : "thin", at === last ? "none" : at < before ? "thick" : "thin"];
}
