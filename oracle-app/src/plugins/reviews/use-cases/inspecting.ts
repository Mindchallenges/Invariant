import { type Inspections, getInspections } from "../entities/contract";
import { type Clock, type Poll, type KeepingReader, createPoll } from "../../../sdk/use-cases";

/** What the agents found in the last days, read again and again. */
export type Inspecting = Poll<Inspections>;

export const createInspections = (reader: KeepingReader, clock: Clock): Inspecting => createPoll(reader.again(getInspections), clock);
