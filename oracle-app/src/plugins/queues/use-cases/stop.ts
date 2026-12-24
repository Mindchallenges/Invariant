import { type Clock, type Poll, type PollState, type Reader, createPoll } from "../../../sdk/use-cases";
import { type StopSheet, getStop } from "../entities/contract";

/** One stop, read again and again while its sheet is open: what it is may change meanwhile. */
export const createStop = (reader: Reader, clock: Clock, key: string): Poll<StopSheet> =>
  createPoll(() => reader.read(getStop, { query: { key } }), clock);

/** Whether the line has it no more. What was read of it last is then no news, and nothing can be done. */
export const isGone = ({ problem }: PollState<StopSheet>): boolean =>
  problem !== null && problem.kind === "refused" && problem.status === 404;
