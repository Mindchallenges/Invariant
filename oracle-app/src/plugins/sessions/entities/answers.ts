import type { Asks, Prompt, Reply } from "./contract";

/** What is picked for one question. What is typed stays, also while it is not picked. */
export interface Picked {
  readonly choices: readonly number[];
  readonly isOwn: boolean;
  readonly own: string;
}

const NOTHING: Picked = { choices: [], isOwn: false, own: "" };

export const freshPicks = ({ questions }: Prompt): readonly Picked[] => questions.map(() => NOTHING);

export const picked = (picks: readonly Picked[], at: number, more: Partial<Picked>): readonly Picked[] =>
  picks.map((pick, one) => (one === at ? { ...pick, ...more } : pick));

const isAnswered = ({ choices, isOwn, own }: Picked): boolean => (isOwn ? own.trim() !== "" : choices.length > 0);

/** Whether every question has an answer. */
export const isWhole = (questions: readonly Asks[], picks: readonly Picked[]): boolean =>
  questions.every((_, at) => picks[at] !== undefined && isAnswered(picks[at]));

/** What is sent. One's own words take the place of the one answer, and stand beside several. */
export const repliesOf = (questions: readonly Asks[], picks: readonly Picked[]): readonly Reply[] =>
  questions.map(({ many }, at) => {
    const { choices, isOwn, own } = picks[at] ?? NOTHING;
    return { choices: isOwn && !many ? [] : [...choices].sort((one, other) => one - other), other: isOwn ? own.trim() : null };
  });

/** The answers in words, a line for each question. */
export const wordsOfReplies = (questions: readonly Asks[], replies: readonly Reply[]): string =>
  questions
    .map(({ choices }, at) => {
      const reply = replies[at];
      const names = choices.filter(({ number }) => reply?.choices.includes(number)).map(({ says }) => says);
      return [...names, ...(reply?.other === null || reply === undefined ? [] : [reply.other])].join(", ");
    })
    .join("\n");
