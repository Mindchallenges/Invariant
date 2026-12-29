import type { Answer, Problem } from "../entities/answer";
import { isShut } from "../entities/last";
import type { Files } from "./ports";
import { createWatched } from "./watched";

/**
 * That the Mac speaks to this page no more, and why, for whoever draws from the memory: an
 * Observer's subject (docs/guidelines/patterns, gof.observer). It is one for the page and not
 * lent, as `deeds` is: whoever is told so is told it for all of them (DEC_ADR_050_D10).
 */
export const shut = createWatched<Problem | null>(null);

/** An answer of the Mac on its way to who asked. Where it shuts this page out, everybody hears of it. */
export function heard<T>(answer: Answer<T>): Answer<T> {
  if (!answer.ok && isShut(answer.problem)) shut.set(answer.problem);
  return answer;
}

/** The port that reads files, which tells of that too: a Decorator (docs/guidelines/patterns, gof.decorator). */
export const createHearing = (files: Files): Files => ({
  read: async (route, asked) => heard(await files.read(route, asked)),
});
