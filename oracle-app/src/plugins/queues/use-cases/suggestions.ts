import { type Clock, type Poll, type KeepingReader, createPoll } from "../../../sdk/use-cases";
import { type Suggestions, getSuggestions } from "../entities/contract";

/** What is suggested in one project, read again and again: one that was put off comes back by itself. */
export type Suggesting = Poll<Suggestions>;

export const createSuggestions = (reader: KeepingReader, clock: Clock, project: string): Suggesting =>
  createPoll(reader.again(getSuggestions, { query: { project } }), clock);
