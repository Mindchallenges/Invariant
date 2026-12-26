import { type PollState, wordsOfProblem } from "../../../sdk";
import type { Finding } from "../entities/contract";

/** The words of this feature's own controls. What was found, and what may be done about it, is the Mac's to say. */
export const WORDS = {
  title: "Inspections",
  one: "A landing",
  allLines: "All lines",
  reading: "Reading…",
  worth: (count: number) => `Worth a look, ${count}`,
  clear: (count: number) => `All clear, ${count}`,
  landed: ", landed",
  howMany: "How it was judged",
  disagree: "Disagree? Say why, for the agent",
  letters: (most: number) => `1 to ${most} letters.`,
  send: "Send it back",
  stands: { fail: "Fail", pass: "Pass", na: "Not applicable", back: "Sent back" } satisfies Record<Finding["stands"], string>,
} as const;

/**
 * What is said of a read that brought nothing, or null. While what was read before stands, the header says
 * how old that is, so a Mac that does not answer is not said twice.
 */
export function wordsOfRead({ data, problem, failures }: PollState<unknown>): string | null {
  if (problem === null) return data === null ? WORDS.reading : null;
  return data !== null && problem.kind === "unreached" ? null : wordsOfProblem(problem, failures);
}
