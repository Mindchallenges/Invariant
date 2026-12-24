import { type Cancel, type Clock, type Problem, type Reader, createWatched } from "../../../sdk/use-cases";
import { type PageRead, type PartRead, getDocumentsPage, getDocumentsPart } from "../entities/contract";
import { type Spot, holds, placeOf, trimmed } from "../entities/parts";
import { type Where, queryOf } from "../entities/where";
import type { Front } from "./ports";
import type { Spots } from "./spots";

/** Where the screen is to go now. Each has a number of its own, so going twice is two. */
export interface Aim {
  readonly number: number;
  /** Exactly here, where it is known. */
  readonly spot: Spot | null;
  /** Else here; null is the top. */
  readonly place: string | null;
}

export type End = "before" | "after";

export interface ReadingState {
  readonly page: PageRead | null;
  /** Neighbours, in order: what is on the screen of a long page. */
  readonly parts: readonly PartRead[];
  readonly aim: Aim | null;
  /** The end that is being read on. */
  readonly loading: End | null;
  /** The end that could not be read on. */
  readonly stuck: End | null;
  /** The Mac has a newer edition than the one on the screen. */
  readonly newer: boolean;
  /** Why there is no page yet. */
  readonly problem: Problem | null;
  /** Where this text was left the last time, while it is open at its top. */
  readonly left: Spot | null;
}

export interface Reading {
  state(): ReadingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  /** Somebody is back: how does the page stand by now? */
  wake(): void;
  more(end: End): void;
  /** To another place of the same text; null is the top. */
  to(place: string | null): void;
  /** Back to where it was left. */
  resume(): void;
  /** The reader has come to rest here, or at the page's head; what is far away
   * goes. Answers the place. */
  at(spot: Omit<Spot, "place" | "edition"> | null): string | null;
  /** Shows the newer edition, at the place that is read. */
  renew(): void;
}

interface Ports {
  readonly reader: Reader;
  readonly clock: Clock;
  readonly front: Front;
  readonly spots: Spots;
}

const NOTHING: ReadingState = {
  page: null,
  parts: [],
  aim: null,
  loading: null,
  stuck: null,
  newer: false,
  problem: null,
  left: null,
};

/** Milliseconds between two looks at how a page stands. */
const QUIET = 60_000;
/** The first of them while something is being made for the reader; each is twice the last. */
const EAGER = 5000;

const isWaiting = ({ older, draft }: PageRead) => older !== null || (draft !== null && draft.why !== null);

/** How a page may be opened: at a place, or exactly at a spot. */
interface Opening {
  readonly place: string | null;
  readonly spot: Spot | null;
}

/**
 * One text being read (ADR-045 I21): its head and a run of its parts, read on at
 * both ends. Whatever the Mac does meanwhile, nothing moves under the reader:
 * a newer edition is offered, and only a page nobody can read on is replaced.
 */
export function createReading({ reader, clock, front, spots }: Ports, where: Where): Reading {
  const state = createWatched(NOTHING);
  const change = (next: Partial<ReadingState>) => state.set({ ...state.get(), ...next });
  let turn = 0;
  let moves = 0;
  let next: Cancel | null = null;
  let looks = 0;
  let resting: Spot | null = null;

  const ask = (place: string | null) =>
    reader.read(getDocumentsPage, { query: queryOf({ ...where, place }) });

  const partOf = (page: PageRead, number: number) => {
    const { project, draft } = where;
    const query = queryOf({ project, page: page.page, need: null, place: null, draft });
    return reader.read(getDocumentsPart, { query: { ...query, part: String(number), edition: page.edition } });
  };

  const aimed = (opening: Opening): Aim => ({ ...opening, number: (moves += 1) });

  function later(wait: number, then: () => void): void {
    next?.();
    next = clock.after(wait, then);
  }

  function lookLater(page: PageRead): void {
    looks = isWaiting(page) ? looks + 1 : 0;
    later(looks === 0 ? QUIET : Math.min(EAGER * 2 ** (looks - 1), QUIET), () => void look());
  }

  async function open(opening: Opening, failures = 0): Promise<void> {
    const mine = (turn += 1);
    const answer = await ask(opening.place);
    if (mine !== turn) return;
    if (!answer.ok) {
      change({ problem: answer.problem, loading: null });
      later(Math.min(EAGER * 2 ** failures, QUIET), () => void open(opening, failures + 1));
      return;
    }
    const page = answer.data;
    let { shown } = page;
    let spot = opening.spot?.edition === page.edition ? opening.spot : null;
    if (spot !== null && spot.part !== shown.number) {
      const part = await partOf(page, spot.part);
      if (mine !== turn) return;
      if (part.ok) shown = part.data;
      else spot = null;
    }
    const kept = spots.of({ ...where, page: page.page });
    const atTop = opening.place === null && opening.spot === null;
    change({
      ...NOTHING,
      page,
      parts: [shown],
      aim: aimed({ spot, place: opening.place }),
      left: atTop && kept !== null && kept.place !== null ? kept : null,
    });
    lookLater(page);
  }

  /** How the page stands by now. What is read stays as it is. */
  async function look(): Promise<void> {
    const { page } = state.get();
    if (page === null) return;
    if (!front.is()) return lookLater(page);
    const mine = turn;
    const answer = await ask(resting?.place ?? null);
    if (mine !== turn) return;
    if (!answer.ok) return lookLater(page);
    const now = answer.data;
    const isSame = now.edition === page.edition;
    // The draft was asked for and is there: it is what the reader waits for.
    const isAwaited = where.draft !== null && page.draft?.showing !== true && now.draft?.showing === true;
    if (isAwaited) return void open({ place: resting?.place ?? null, spot: null });
    change(isSame ? { page: { ...now, shown: page.shown } } : { newer: true });
    lookLater(isSame ? now : page);
  }

  const renew = () => void open({ place: resting?.place ?? null, spot: null });

  async function more(end: End): Promise<void> {
    const { page, parts, loading } = state.get();
    const number = end === "after" ? (parts.at(-1)?.number ?? 0) + 1 : (parts[0]?.number ?? 0) - 1;
    if (page === null || loading !== null || number < 0 || number >= page.parts) return;
    const mine = turn;
    change({ loading: end, stuck: null });
    const answer = await partOf(page, number);
    if (mine !== turn) return;
    if (answer.ok) {
      const run = state.get().parts;
      change({ loading: null, parts: end === "after" ? [...run, answer.data] : [answer.data, ...run] });
    } else if (answer.problem.kind === "refused" && answer.problem.status === 409) {
      // Nobody can read on in an edition that is gone.
      renew();
    } else change({ loading: null, stuck: end });
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      const wanted = where.place ?? where.need;
      const spot = where.page === null ? null : spots.of({ ...where, page: where.page });
      // The address follows the reader, so the place it has is the one they left.
      void open({ place: wanted, spot: wanted !== null && spot?.place === wanted ? spot : null });
    },
    stop() {
      turn += 1;
      next?.();
      next = null;
    },
    wake: () => void look(),
    more: (end) => void more(end),
    to(place) {
      const { parts } = state.get();
      const isHere = place === null ? parts[0]?.number === 0 : holds(parts, place);
      if (isHere) change({ aim: aimed({ place, spot: null }) });
      else void open({ place, spot: null });
    },
    resume() {
      const { left } = state.get();
      if (left !== null) void open({ place: left.place, spot: left });
    },
    at(found) {
      const { page, parts } = state.get();
      if (page === null || found === null) {
        resting = null;
        return null;
      }
      const at = { ...found, edition: page.edition };
      resting = { ...at, place: placeOf(parts, at) };
      // The top is no place to come back to, and does not take the last one away.
      if (resting.place !== null) {
        spots.keep({ ...where, page: page.page }, resting);
        if (state.get().left !== null) change({ left: null });
      }
      const near = trimmed(parts, found.part);
      if (near !== parts) change({ parts: near });
      return resting.place;
    },
    renew,
  };
}
