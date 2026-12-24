/*
 * Written by scripts/generate.mjs, never by hand. Made from, each with its SHA-256:
 * oracle-app/contract/questions.schema.json 38caca515f4cd303de57a82d99db40935c6908dc2daf4a2c172701b70ecd5270
 * oracle-app/scripts/lib/schema.mjs 1455ef915bd3c2d00dd95be15cbdfbf9e3dcb3a8cf91e7f4c7c24cd0ee86f8a8
 */
import type { Bytes, Route } from "../../../sdk/entities";

/** The answer that counts, where it was given, until when it can be changed, or null, and whether the agent has it. */
export type Answered = {
  readonly at: number;
  readonly choices: ReadonlyArray<number>;
  readonly files: ReadonlyArray<string>;
  readonly got: string;
  readonly until: number | null;
  readonly where: string;
  readonly words: string;
};

/** An answer: choices by number, own words, files, or any of them together. ``spoken`` is the id of what was heard, where it was spoken. */
export type Answering = {
  readonly choices: ReadonlyArray<number>;
  readonly files: ReadonlyArray<string>;
  readonly spoken: string | null;
  readonly turn: string;
  readonly words: string;
};

/** Something asked back; the question stays open. */
export type Asking = {
  readonly turn: string;
  readonly words: string;
};

/**
 * A picture, a text or a page the question shows; a size where it has one.
 *
 * ``page`` and ``section`` say where a page stands among its project's documents, null for the rest; ``file`` holds it as it was when asked.
 */
export type Attached = {
  readonly caption: string;
  readonly file: string;
  readonly height: number | null;
  readonly kind: "picture" | "text" | "page";
  readonly page: string | null;
  readonly section: string | null;
  readonly width: number | null;
};

/**
 * One way to decide, and what it leads to.
 *
 * ``picture`` is the file that shows it. ``why`` is there on the recommended one alone, and ``signs`` where it will ask for a signature afterwards.
 */
export type Choice = {
  readonly leads_to: string;
  readonly number: number;
  readonly picture: string | null;
  readonly signs: string | null;
  readonly title: string;
  readonly why: string | null;
};

/** A name and its value, for what is technical. */
export type Detail = {
  readonly name: string;
  readonly value: string;
};

/** What was made of a recording: the text, the choices and own words read in it, the sentence to say yes to, or null, and whether it was a yes. ``why`` says why nothing was heard, else null. */
export type Heard = {
  readonly choices: ReadonlyArray<number>;
  readonly id: string;
  readonly says: string | null;
  readonly state: "working" | "done" | "nothing";
  readonly text: string;
  readonly why: string | null;
  readonly words: string;
  readonly yes: boolean;
};

/** A picture the user sent, as it was kept. */
export type Kept = {
  readonly file: string;
  readonly height: number;
  readonly type: string;
  readonly width: number;
};

/** When to be reminded; ``now`` takes a postponement back. */
export type Later = {
  readonly turn: string;
  readonly when: "hour" | "evening" | "tomorrow" | "now";
};

/** What stands in place of choices where only the user can word the answer: what helps to decide, an example, and the answer proposed with its reason. */
export type OpenAnswer = {
  readonly answer: string;
  readonly example: string;
  readonly helps: string;
  readonly why: string;
};

/**
 * One question, whole.
 *
 * ``asks`` is the sentence under its title. ``open`` is null where there are choices, and ``many`` says that several may be picked. ``place`` is "1 of 3" among those filed together and ``following`` the next one's id. ``lacks`` names what its writer left out. ``later`` are the choices for putting it off and ``put_off`` the sentence once it is. ``taken_back`` is the agent's reason for that, else null.
 */
export type Question = {
  readonly about: string;
  readonly answer: Answered | null;
  readonly asked: number;
  readonly asks: string;
  readonly attached: ReadonlyArray<Attached>;
  readonly choices: ReadonlyArray<Choice>;
  readonly following: string | null;
  readonly id: string;
  readonly lacks: ReadonlyArray<string>;
  readonly later: ReadonlyArray<Reminder>;
  readonly many: boolean;
  readonly name: string;
  readonly open: OpenAnswer | null;
  readonly place: string | null;
  readonly project: string;
  readonly put_off: string | null;
  readonly question: string;
  readonly speaking: Speaking;
  readonly state: "open" | "put_off" | "answered" | "read" | "taken_back";
  readonly taken_back: string | null;
  readonly talk: ReadonlyArray<Said>;
  readonly technical: ReadonlyArray<Detail>;
  readonly tint: number;
  readonly turn: string;
  readonly why_now: string;
};

/** One choice of when to be reminded, with its hour in words. */
export type Reminder = {
  readonly when: "hour" | "evening" | "tomorrow" | "now";
  readonly words: string;
};

/** A line of the talk back and forth. */
export type Said = {
  readonly at: number;
  readonly by: "you" | "agent";
  readonly words: string;
};

/** Whether the question can be answered by speaking, why not, or null, and the language it is read in. */
export type Speaking = {
  readonly can: boolean;
  readonly language: string;
  readonly why_not: string | null;
};

export const getQuestionsId: Route<null, Question> = { method: "GET", path: "/api/v1/questions/<id>" };

export const getQuestionsIdFilesFile: Route<null, Bytes> = { method: "GET", path: "/api/v1/questions/<id>/files/<file>" };

export const postQuestionsIdAnswer: Route<Answering, Question> = { method: "POST", path: "/api/v1/questions/<id>/answer" };

export const postQuestionsIdAskBack: Route<Asking, Question> = { method: "POST", path: "/api/v1/questions/<id>/ask-back" };

export const postQuestionsIdLater: Route<Later, Question> = { method: "POST", path: "/api/v1/questions/<id>/later" };

export const postQuestionsIdFiles: Route<Bytes, Kept> = { method: "POST", path: "/api/v1/questions/<id>/files" };

export const postQuestionsIdSpeech: Route<Bytes, Heard> = { method: "POST", path: "/api/v1/questions/<id>/speech" };

export const getQuestionsIdSpeechHeard: Route<null, Heard> = { method: "GET", path: "/api/v1/questions/<id>/speech/<heard>" };
