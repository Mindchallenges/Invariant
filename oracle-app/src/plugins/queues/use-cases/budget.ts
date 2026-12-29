import { type Clock, type Poll, type KeepingReader, createPoll } from "../../../sdk/use-cases";
import { type Budget, getBudget } from "../entities/contract";

/** The week's budget, read again and again: which of its cases holds is the engine's to say. */
export type Budgeting = Poll<Budget>;

export const createBudget = (reader: KeepingReader, clock: Clock): Budgeting => createPoll(reader.again(getBudget), clock);
