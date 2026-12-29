import { type Cancel, type Clock, type KeepingReader, type PollState, type Repeated, createOlder, createPoll, createWatched } from "../../../sdk/use-cases";
import { type Line, type Lines, type Project, type Stop, getLine, getLines, getStops } from "../entities/contract";
import type { Side } from "../entities/geometry";
import { type Shown, atEnd, joined, middleOf, tasksIn, withMore } from "../entities/kept";

/** What came last at an end, and for the how many-th time, so that it is said once. */
export interface Added {
  readonly side: Side;
  readonly tasks: number;
  readonly number: number;
}

export interface LineState {
  /** The newest answer. */
  readonly line: Line;
  /** That, with what was loaded around it. */
  readonly shown: Shown;
  /** The end that is being read on. */
  readonly loading: Side | null;
  /** The end that could not be read on. */
  readonly stuck: Side | null;
  readonly added: Added | null;
}

export interface LookingState<T> extends PollState<T> {
  /** By the project's key. */
  readonly lines: ReadonlyMap<string, LineState>;
  /** The folds that are open. */
  readonly open: ReadonlySet<string>;
}

/** The stop at a line's left edge, and how far into it that edge is. */
export interface Held {
  readonly key: string;
  readonly into: number;
}

/** A screen of lines, read again and again. */
export interface Looking<T> {
  state(): LookingState<T>;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** Reads a line on at one end. */
  more(project: string, side: Side): void;
  /** Opens a fold, or closes it. */
  toggle(fold: string): void;
  /** Where a reader has scrolled each line to. One that is at now has none. It is
   * no part of the state: nothing is drawn again for it. */
  readonly held: Map<string, Held>;
}

/** How many stops of a line were loaded beyond the answer's own, at each end. */
type Loaded = Readonly<Record<Side, number>>;

/**
 * What a reader did on a screen of lines. It outlives the screen, so that whoever comes back finds
 * each line where they left it. What was read is not in it: that is the host's to remember.
 */
export interface Place {
  open: ReadonlySet<string>;
  readonly held: Map<string, Held>;
  /** By the project's key, for a line that was read on. */
  loaded: ReadonlyMap<string, Loaded>;
}

export const newPlace = (): Place => ({ open: new Set(), held: new Map(), loaded: new Map() });

export const createFront = (reader: KeepingReader, clock: Clock, place: Place = newPlace()): Looking<Lines> =>
  createLooking(reader, clock, place, reader.again(getLines), ({ lines }) => lines);

export const createOne = (reader: KeepingReader, clock: Clock, project: string, place: Place = newPlace()): Looking<Project> =>
  createLooking(reader, clock, place, reader.again(getLine, { query: { project } }), ({ line }) => [line]);

/** Texts and numbers in one order, as the engine writes them. */
const same = (one: Line, other: Line) => JSON.stringify(one) === JSON.stringify(other);

const SIDES: readonly Side[] = ["past", "next"];

/** How far the stops that are drawn go beyond the answer's own. */
const beyond = ({ line, shown }: Pick<LineState, "line" | "shown">): Loaded => ({ past: shown.past.length - line.past.length, next: shown.next.length - line.next.length });
const isReadOn = (state: LineState): boolean => SIDES.some((side) => beyond(state)[side] > 0);

const NOTHING_READ = { data: null, readAt: null, failures: 0, problem: null, lines: new Map<string, LineState>() } as const;

/**
 * What was loaded around a line stays when the line is read again, and nothing
 * moves (ADR-045 I6). A line that has changed is read again as far as it was
 * loaded: a task taken off far down the line is gone there too.
 *
 * On a screen that is opened again a line is as far loaded as it was, out of what is
 * remembered (DEC_ADR_050_D10). That is older than the line, so the page's age counts it,
 * and it is read again with the first new answer.
 */
function createLooking<T>(
  reader: KeepingReader,
  clock: Clock,
  place: Place,
  reads: Repeated<T>,
  linesOf: (data: T) => readonly Line[],
): Looking<T> {
  const poll = createPoll(reads, clock);
  /** Of a line that was loaded from memory: when the oldest of that was read. */
  const remembered = new Map<string, number>();
  const older = createOlder(() => [...remembered.keys()].forEach(forget));
  const count = () => older(remembered.size > 0 ? Math.min(...remembered.values()) : null);

  const stopsFrom = (project: string, side: Side, from: string) => reader.again(getStops, { query: { project, side, from } });

  /**
   * A line this screen has not drawn yet, as far as it was loaded and is remembered. A page that
   * adds nothing is the last: two that were read at different times can lead back to each other.
   */
  function opened(line: Line): LineState {
    const wanted = place.loaded.get(line.project);
    let shown = middleOf(line);
    let oldest = Infinity;
    for (const side of SIDES) {
      while (wanted !== undefined && shown[side].length - line[side].length < wanted[side]) {
        const from = atEnd(shown, side)?.at;
        const more = from === undefined ? null : stopsFrom(line.project, side, from).last();
        if (more === null) break;
        const had = shown[side].length;
        oldest = Math.min(oldest, more.readAt);
        shown = withMore(shown, side, more.data);
        if (shown[side].length === had) break;
      }
    }
    if (oldest < Infinity) remembered.set(line.project, oldest);
    return { line, shown, loading: null, stuck: null, added: null };
  }

  const openedAll = (data: T | null) => new Map(data === null ? [] : linesOf(data).map((line) => [line.project, opened(line)]));
  const state = createWatched<LookingState<T>>({ ...poll.state(), lines: openedAll(poll.state().data), open: place.open });

  const of = (project: string) => state.get().lines.get(project);
  function change(project: string, next: Partial<LineState>): void {
    const was = of(project);
    if (was !== undefined) state.set({ ...state.get(), lines: new Map(state.get().lines).set(project, { ...was, ...next }) });
  }

  /** Of what was loaded around a line, all that nobody but the memory said. */
  function forget(project: string): void {
    const was = of(project);
    remembered.delete(project);
    if (was !== undefined) change(project, { shown: middleOf(was.line) });
    count();
  }

  function took(line: Line, was: LineState | undefined): LineState {
    if (was === undefined) return opened(line);
    // Where nothing was loaded there is nothing to keep: a line does not grow by itself.
    return same(line, was.line) ? was : { ...was, line, shown: joined(line, isReadOn(was) ? was.shown : null) };
  }

  /** Reads what was loaded beyond the newest answer again. Here too a page that adds nothing is the last. */
  async function renew({ line, shown }: LineState): Promise<void> {
    for (const side of SIDES) {
      const wanted = shown[side].length - line[side].length;
      let fresh = middleOf(line);
      const loaded = () => fresh[side].length - line[side].length;
      while (loaded() < wanted) {
        const from = atEnd(fresh, side)?.at;
        const answer = from === undefined ? null : await stopsFrom(line.project, side, from).ask();
        if (answer === null) break;
        if (!answer.ok) {
          // What only the memory said does not outlive the Mac's word against it.
          if (answer.problem.kind === "refused" && remembered.has(line.project)) forget(line.project);
          return;
        }
        const had = loaded();
        fresh = withMore(fresh, side, answer.data);
        if (loaded() === had) break;
      }
      const now = of(line.project);
      // Read on or changed again meanwhile: then this is no news any more.
      if (now === undefined || now.line !== line || now.shown[side].length !== shown[side].length) return;
      if (wanted > 0) change(line.project, { shown: joined(line, { ...now.shown, ...sideOf(fresh, side) }) });
    }
    // Nothing of it is from the memory any more.
    if (remembered.delete(line.project)) count();
  }

  function take(): void {
    const now = poll.state();
    const { lines: were, data, readAt } = state.get();
    if (now.data === null) {
      // Nothing is said of it any more, so nothing of it is drawn and nothing counts.
      remembered.clear();
      count();
      return state.set({ ...state.get(), ...now, lines: new Map() });
    }
    // Nobody answered: it is what it was.
    if (now.data === data && now.readAt === readAt) return state.set({ ...state.get(), ...now });
    const lines = new Map(linesOf(now.data).map((line) => [line.project, took(line, were.get(line.project))]));
    state.set({ ...state.get(), ...now, lines });
    for (const project of remembered.keys()) if (!lines.has(project)) remembered.delete(project);
    count();
    for (const [project, line] of lines) if (line !== were.get(project) || remembered.has(project)) void renew(line);
  }
  poll.watch(take);

  async function more(project: string, side: Side): Promise<void> {
    const was = of(project);
    const from = was === undefined ? undefined : atEnd(was.shown, side)?.at;
    if (was === undefined || from === undefined || was.loading !== null) return;
    change(project, { loading: side, stuck: null });
    const answer = await stopsFrom(project, side, from).ask();
    const now = of(project);
    if (now === undefined) return;
    if (!answer.ok) {
      // Refused: the line is another by now, and nobody can go on from that stop.
      const gone = answer.problem.kind === "refused";
      change(project, gone ? { loading: null, added: null, shown: middleOf(now.line) } : { loading: null, stuck: side });
    } else if (atEnd(now.shown, side)?.at !== from) change(project, { loading: null });
    else {
      const shown = withMore(now.shown, side, answer.data);
      // What was put there: a stop that stands on the line already did not come in.
      const added = { side, tasks: tasksIn(shown[side]) - tasksIn(now.shown[side]), number: (now.added?.number ?? 0) + 1 };
      change(project, { loading: null, added, shown });
    }
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      count();
      poll.start();
      // Begun again: what may still be drawn was put away with the screen.
      if (state.get().data !== poll.state().data) take();
    },
    stop() {
      remembered.clear();
      count();
      poll.stop();
      place.loaded = new Map([...state.get().lines].map(([project, line]) => [project, beyond(line)]));
      // The host could not let go of what stands here, so it goes with the screen.
      state.set({ ...state.get(), ...NOTHING_READ });
    },
    wake: poll.wake,
    more: (project, side) => void more(project, side),
    toggle(fold) {
      const open = new Set(state.get().open);
      if (!open.delete(fold)) open.add(fold);
      place.open = open;
      state.set({ ...state.get(), open });
    },
    held: place.held,
  };
}

const sideOf = (shown: Shown, side: Side): Partial<Shown> & { readonly [key in Side]?: readonly Stop[] } =>
  side === "past" ? { past: shown.past, earlier: shown.earlier } : { next: shown.next, later: shown.later };
