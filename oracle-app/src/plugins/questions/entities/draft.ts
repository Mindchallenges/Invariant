import type { Answered, Question } from "./contract";

/** A picture of the user's that the Mac keeps for the answer still to come. */
export interface Added {
  readonly file: string;
  readonly kind: "photo" | "drawing";
}

/**
 * What the user has picked, typed and added to one question and not sent. It is
 * theirs alone: nothing the Mac says ever changes it.
 */
export interface Draft {
  readonly choices: readonly number[];
  readonly words: string;
  readonly files: readonly Added[];
  /** What is typed in the field for asking back. */
  readonly asking: string;
}

/** An answer as it goes to the Mac. */
export interface Given {
  readonly choices: readonly number[];
  readonly words: string;
  readonly files: readonly string[];
}

export const EMPTY: Draft = { choices: [], words: "", files: [], asking: "" };

/** Whether there is an answer in it. A question back is none. */
export const canSend = ({ choices, words, files }: Draft): boolean =>
  choices.length > 0 || words.trim() !== "" || files.length > 0;

/** Whether anything would be lost with it. */
export const isTouched = (draft: Draft): boolean => canSend(draft) || draft.words !== "" || draft.asking !== "";

export function givenOf(draft: Draft, question: Question): Given {
  const there = new Set(question.choices.map((choice) => choice.number));
  return {
    choices: draft.choices.filter((one) => there.has(one)).sort((a, b) => a - b),
    words: draft.words.trim(),
    files: draft.files.map((one) => one.file),
  };
}

const alike = (one: readonly unknown[], other: readonly unknown[]) =>
  one.length === other.length && one.every((each) => other.includes(each));

/** Whether the answer that counts says just this. */
export const isSame = (given: Given, answer: Answered | null): boolean =>
  answer !== null &&
  answer.words === given.words &&
  alike(given.choices, answer.choices) &&
  alike(given.files, answer.files);

export const textOf = (draft: Draft): string => JSON.stringify(draft);

const isAdded = (one: unknown): one is Added => {
  const { file, kind } = (one ?? {}) as Partial<Added>;
  return typeof file === "string" && (kind === "photo" || kind === "drawing");
};

/** What was kept, as far as it is a draft: an older page may have written it. */
export function draftOf(text: string | null): Draft {
  let raw: unknown = null;
  try {
    raw = JSON.parse(text ?? "null");
  } catch {
    // What cannot be read is as good as nothing.
  }
  const { choices, words, files, asking } = (raw ?? {}) as Record<string, unknown>;
  return {
    choices: Array.isArray(choices) ? choices.filter((one) => Number.isInteger(one)) : [],
    words: typeof words === "string" ? words : "",
    files: Array.isArray(files) ? files.filter(isAdded) : [],
    asking: typeof asking === "string" ? asking : "",
  };
}
