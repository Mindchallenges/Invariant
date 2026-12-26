import type { Landing } from "./contract";

/** What is typed about which finding, by its house rule. */
export type Disagreeing = Readonly<Record<string, string>>;

export const NOTHING_SAID: Disagreeing = {};

export const saying = (said: Disagreeing, rule: string, words: string): Disagreeing => ({ ...said, [rule]: words });

/** Without what has reached the line: a finding that was sent back needs its note no more. */
export function withoutSent(said: Disagreeing, { groups }: Landing): Disagreeing {
  const sent = new Set(groups.flatMap(({ findings }) => findings.filter(({ stands }) => stands === "back").map(({ rule }) => rule)));
  const left = Object.entries(said).filter(([rule]) => !sent.has(rule));
  return left.length === Object.keys(said).length ? said : Object.fromEntries(left);
}
