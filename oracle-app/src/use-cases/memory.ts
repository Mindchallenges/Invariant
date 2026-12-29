import type { Answer } from "../entities/answer";
import { KEPT, type Last, goneAt, isDrawable, isSilence } from "../entities/last";
import { type Route, addressOf } from "../entities/route";
import { type Changes, deeds } from "./deeds";
import type { Asked, Cancel, Clock, KeepingReader, Reader } from "./ports";
import { heard, shut } from "./shut";

/** An answer that is kept, or one that is waited for, by the route it is from. */
interface Of {
  readonly path: string;
}

/**
 * The last answers of the Mac, so that a screen that is opened again is drawn from its own at
 * once: a Proxy for the reader (docs/guidelines/patterns, gof.proxy). That what it gives is old
 * is met by the time that goes with it, which the header counts (DEC_ADR_050_D10).
 *
 * It keeps what is asked with `again` and nothing else, in this page's memory and nowhere else, and
 * no longer than it may be drawn: some of it has somebody's words in it.
 */
export function createMemory(reader: Reader, clock: Clock): KeepingReader {
  /** By their addresses, the one that came first in front. */
  const kept = new Map<string, Of & Last<unknown>>();
  /** What is asked now, unless something was done since that may have changed it. */
  const underWay = new Set<Of>();

  function letGo(changes: Changes): void {
    const goes = (one: Of) => changes === null || changes.some(({ path }) => path === one.path);
    for (const [address, one] of kept) if (goes(one)) kept.delete(address);
    for (const one of underWay) if (goes(one)) underWay.delete(one);
  }
  deeds.watch(() => letGo(deeds.get()));
  shut.watch(() => letGo(null));

  let due: Cancel | null = null;
  /** Lets go of all that may not be drawn any more, and comes back when the next of it may not. */
  function tidy(): void {
    const now = clock.now();
    for (const [address, one] of kept) if (!isDrawable(one, now)) kept.delete(address);
    due?.();
    due = kept.size === 0 ? null : clock.after(Math.min(...[...kept.values()].map(goneAt)) - now, tidy);
  }

  const read: Reader["read"] = async (route, asked) => heard(await reader.read(route, asked));

  function took(address: string, path: string, answer: Answer<unknown>, asked: number): void {
    if (!answer.ok) {
      if (!isSilence(answer.problem)) kept.delete(address);
      return;
    }
    const readAt = asked - (answer.age ?? 0) * 1000;
    // What is from later than now goes first, or it would win over each that comes.
    tidy();
    // Two screens may ask the same, and the first be answered last.
    if ((kept.get(address)?.readAt ?? readAt) > readAt) return;
    kept.delete(address);
    kept.set(address, { path, data: answer.data, readAt });
    for (const [first] of kept) {
      if (kept.size <= KEPT.most) break;
      kept.delete(first);
    }
    tidy();
  }

  const own: KeepingReader = {
    read,
    again<T>(route: Route<null, T>, asked: Asked = {}) {
      const address = addressOf(route, asked.parts, asked.query);
      return {
        async ask() {
          const [mine, from]: [Of, number] = [{ path: route.path }, clock.now()];
          underWay.add(mine);
          const answer = await own.read(route, asked);
          if (underWay.delete(mine)) took(address, route.path, answer, from);
          return answer;
        },
        last() {
          tidy();
          const one = kept.get(address);
          // What stands at an address is what its route answered there.
          return one === undefined ? null : { data: one.data as T, readAt: one.readAt };
        },
      };
    },
  };
  return own;
}
