import { type Rule, type Rulebook, getRulebook, getRulebookRule } from "../entities/contract";
import { type Clock, type Poll, type Reader, createPoll } from "../../../sdk/use-cases";
import { type Listing, createListingOf } from "./listing";

/** The house rules of the project that is looked at. */
export type House = Listing<Rulebook>;

export const createHouse = (reader: Reader, clock: Clock, first: string | null): House =>
  createListingOf((project) => reader.read(getRulebook, project === null ? {} : { query: { project } }), clock, first);

/** One rule, whole. Its screen reads it, and the sheet over it looks at the same reading. */
export const createOneRule = (reader: Reader, clock: Clock, project: string, id: string): Poll<Rule> =>
  createPoll(() => reader.read(getRulebookRule, { query: { project, id } }), clock);
