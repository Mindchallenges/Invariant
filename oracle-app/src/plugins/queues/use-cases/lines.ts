import { type Answer, type Cancel, type Clock, type PollState, type Reader, createPoll, createWatched } from "../../../sdk/use-cases";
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

export const createFront = (reader: Reader, clock: Clock): Looking<Lines> =>
  createLooking(reader, clock, () => reader.read(getLines), ({ lines }) => lines);

export const createOne = (reader: Reader, clock: Clock, project: string): Looking<Project> =>
  createLooking(reader, clock, () => reader.read(getLine, { query: { project } }), ({ line }) => [line]);

/** Texts and numbers in one order, as the engine writes them. */
const same = (one: Line, other: Line) => JSON.stringify(one) === JSON.stringify(other);

const SIDES: readonly Side[] = ["past", "next"];

/**
 * What was loaded around a line stays when the line is read again, and nothing
 * moves (ADR-045 I6). A line that has changed is read again as far as it was
 * loaded: a task taken off far down the line is gone there too.
 */
function createLooking<T>(
  reader: Reader,
  clock: Clock,
  read: () => Promise<Answer<T>>,
  linesOf: (data: T) => readonly Line[],
): Looking<T> {
  const poll = createPoll(read, clock);
  const state = createWatched<LookingState<T>>({ ...poll.state(), lines: new Map(), open: new Set() });

  const of = (project: string) => state.get().lines.get(project);
  function change(project: string, next: Partial<LineState>): void {
    const was = of(project);
    if (was !== undefined) state.set({ ...state.get(), lines: new Map(state.get().lines).set(project, { ...was, ...next }) });
  }

  const stopsFrom = (project: string, side: Side, from: string) =>
    reader.read(getStops, { query: { project, side, from } });

  function took(line: Line, was: LineState | undefined): LineState {
    if (was === undefined) return { line, shown: middleOf(line), loading: null, stuck: null, added: null };
    // Where nothing was loaded there is nothing to keep: a line does not grow by itself.
    return same(line, was.line) ? was : { ...was, line, shown: joined(line, was.added === null ? null : was.shown) };
  }

  /** Reads what was loaded beyond the newest answer again. */
  async function renew({ line, shown }: LineState): Promise<void> {
    for (const side of SIDES) {
      const wanted = shown[side].length - line[side].length;
      let fresh = middleOf(line);
      const loaded = () => fresh[side].length - line[side].length;
      while (loaded() < wanted) {
        const from = atEnd(fresh, side)?.at;
        const answer = from === undefined ? null : await stopsFrom(line.project, side, from);
        if (answer === null) break;
        if (!answer.ok) return;
        fresh = withMore(fresh, side, answer.data);
      }
      const now = of(line.project);
      // Read on or changed again meanwhile: then this is no news any more.
      if (now === undefined || now.line !== line || now.shown[side].length !== shown[side].length) return;
      if (wanted > 0) change(line.project, { shown: joined(line, { ...now.shown, ...sideOf(fresh, side) }) });
    }
  }

  poll.watch(() => {
    const now = poll.state();
    const { lines: were, data } = state.get();
    if (now.data === null || now.data === data) {
      state.set({ ...state.get(), ...now });
      return;
    }
    const lines = new Map(linesOf(now.data).map((line) => [line.project, took(line, were.get(line.project))]));
    state.set({ ...state.get(), ...now, lines });
    for (const [project, line] of lines) if (line !== were.get(project)) void renew(line);
  });

  async function more(project: string, side: Side): Promise<void> {
    const was = of(project);
    const from = was === undefined ? undefined : atEnd(was.shown, side)?.at;
    if (was === undefined || from === undefined || was.loading !== null) return;
    change(project, { loading: side, stuck: null });
    const answer = await stopsFrom(project, side, from);
    const now = of(project);
    if (now === undefined) return;
    if (!answer.ok) {
      // Refused: the line is another by now, and nobody can go on from that stop.
      const gone = answer.problem.kind === "refused";
      change(project, gone ? { loading: null, added: null, shown: middleOf(now.line) } : { loading: null, stuck: side });
    } else if (atEnd(now.shown, side)?.at !== from) change(project, { loading: null });
    else {
      const added = { side, tasks: tasksIn(answer.data.stops), number: (now.added?.number ?? 0) + 1 };
      change(project, { loading: null, added, shown: withMore(now.shown, side, answer.data) });
    }
  }

  return {
    state: state.get,
    watch: state.watch,
    start: poll.start,
    stop: poll.stop,
    wake: poll.wake,
    more: (project, side) => void more(project, side),
    toggle(fold) {
      const open = new Set(state.get().open);
      if (!open.delete(fold)) open.add(fold);
      state.set({ ...state.get(), open });
    },
    held: new Map(),
  };
}

const sideOf = (shown: Shown, side: Side): Partial<Shown> & { readonly [key in Side]?: readonly Stop[] } =>
  side === "past" ? { past: shown.past, earlier: shown.earlier } : { next: shown.next, later: shown.later };
