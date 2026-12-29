import type { Route } from "../entities/route";
import type { Sender } from "./ports";
import { heard } from "./shut";
import { createWatched } from "./watched";

/** The routes whose answers something changed; null for all of them. */
export type Changes = readonly Pick<Route<unknown, unknown>, "path">[] | null;

/**
 * That something was done from this page, for whoever keeps an answer: an Observer's subject
 * (docs/guidelines/patterns, gof.observer). It is one for the page and not lent, as `runningPolls`
 * is, so that no feature can forget it (DEC_ADR_050_D10).
 */
export const deeds = createWatched<Changes>(null);

/** Says that something has happened on the Mac. Whoever does not know what it changed says nothing of it. */
export const happened = (changes: Changes = null): void => deeds.set(changes);

/**
 * The port that sends, which tells of every sending: a Decorator (docs/guidelines/patterns,
 * gof.decorator). It does so before, since a screen may be opened while it is on its way, and
 * after, since what was asked for meanwhile may be from before it.
 */
export function createTelling(sender: Sender): Sender {
  return {
    async send(route, body, sending) {
      const changes = sending?.changes ?? null;
      happened(changes);
      try {
        return heard(await sender.send(route, body, sending));
      } finally {
        happened(changes);
      }
    },
  };
}
