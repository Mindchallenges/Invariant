import {
  type Answer,
  type Cancel,
  type Clock,
  type Problem,
  type Reader,
  type Sender,
  createWatched,
  failed,
} from "../../../sdk/use-cases";
import {
  type Note,
  type NoteChanged,
  type NoteKept,
  type Notes,
  type Sent,
  type TasksBehind,
  type Told,
  getDocumentsTasks,
  getNotes,
  postNotesChange,
  postNotesUntell,
} from "../entities/contract";
import { QUIET, pauseOf } from "../entities/note";
import type { Front } from "./ports";

/** The first pause after a look nobody answered; each is twice the last. */
const TRY = 5000;

export interface LookState<T> {
  /** The last answer. It stays, however old: the header says that nobody answers. */
  readonly data: T | null;
  /** Why the Mac cannot say it now, in its words. While this is there, `data` is not shown as how things stand. */
  readonly refused: Extract<Problem, { kind: "refused" }> | null;
}

/** Something beside the page, looked at again and again. */
export interface Look<T> {
  state(): LookState<T>;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
}

/** Which page it is beside, and what it takes of the host. */
interface LookParts {
  readonly project: string;
  readonly page: string;
  readonly reader: Reader;
  readonly clock: Clock;
  readonly front: Front;
}

interface OwnLook<T> extends Look<T> {
  /** What is known already, before the next look says it too. A look under way knows less and is dropped. */
  know(change: (data: T) => T): void;
}

function createLook<T>(read: () => Promise<Answer<T>>, pause: (data: T) => number, { clock, front }: LookParts): OwnLook<T> {
  const state = createWatched<LookState<T>>({ data: null, refused: null });
  let turn = 0;
  let failures = 0;
  let isRunning = false;
  let next: Cancel | null = null;

  function rest(): void {
    turn += 1;
    next?.();
    next = null;
  }

  function later(wait: number): void {
    next?.();
    next = clock.after(wait, () => (front.is() ? void look() : later(wait)));
  }

  async function look(): Promise<void> {
    if (!isRunning) return;
    rest();
    const mine = turn;
    const answer = await read();
    if (mine !== turn) return;
    failures = answer.ok ? 0 : failures + 1;
    later(answer.ok ? pause(answer.data) : Math.min(TRY * 2 ** (failures - 1), QUIET));
    if (answer.ok) state.set({ data: answer.data, refused: null });
    else if (answer.problem.kind === "refused") state.set({ ...state.get(), refused: answer.problem });
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      isRunning = true;
      void look();
    },
    stop() {
      isRunning = false;
      rest();
    },
    wake: look,
    know(change) {
      const { data } = state.get();
      if (data !== null) state.set({ data: change(data), refused: null });
      void look();
    },
  };
}

export type Behind = Look<TasksBehind>;

/** The tasks a page is the design of. */
export const createBehind = (parts: LookParts): Behind =>
  createLook(() => parts.reader.read(getDocumentsTasks, { query: { project: parts.project, page: parts.page } }), () => QUIET, parts);

/** One thing that was done to a note or a message, and did not come to be. */
export interface NoteFault {
  readonly id: string;
  readonly why: Problem;
}

export interface NotesState extends LookState<Notes> {
  /** The note or the message something is being done to. */
  readonly doing: string | null;
  readonly fault: NoteFault | null;
}

/** The user's notes on one page, how each stands, and what was sent from it to an agent. */
export interface NotesHere {
  state(): NotesState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  wake(): Promise<void>;
  /** This note is there now, or says something else. */
  put(note: Note): void;
  /** This was sent from the page. */
  sent(told: Told): void;
  /** Whether it was done. Where it was not, `fault` says why. */
  act(id: string, what: Exclude<NoteChanged["do"], "change">): Promise<boolean>;
  /** Takes a message back while it has not gone out: how it stands then, or null where nobody said. */
  untell(id: string): Promise<Sent | null>;
}

/** What came of a note as an answer that is a yes or a no: "refused" is a no in the Mac's words. */
export function keptIn(answer: Answer<NoteKept>): Answer<NoteKept> {
  if (!answer.ok || answer.data.refused === null) return answer;
  return failed({ kind: "refused", says: answer.data.refused, status: 409 });
}

const withNote = (notes: Notes, note: Note): Notes => {
  const isThere = notes.notes.some(({ id }) => id === note.id);
  return { ...notes, notes: isThere ? notes.notes.map((one) => (one.id === note.id ? note : one)) : [note, ...notes.notes] };
};

export function createNotes(parts: LookParts & { readonly sender: Sender }): NotesHere {
  const { project, page, reader, clock, sender } = parts;
  const look = createLook(() => reader.read(getNotes, { query: { project, page } }), (notes) => pauseOf(notes, clock.now()), parts);
  const state = createWatched<NotesState>({ ...look.state(), doing: null, fault: null });
  /** A fault is told until things were looked at twice: once at its end, and once after somebody could read it. */
  let looks = 0;

  look.watch(() => {
    const { fault } = state.get();
    looks += 1;
    state.set({ ...state.get(), ...look.state(), fault: looks > 1 ? null : fault });
  });

  function done(fault: NoteFault | null): void {
    looks = 0;
    state.set({ ...state.get(), doing: null, fault });
    if (fault !== null) void look.wake();
  }

  /** One thing at a time: a second tap is the first one's. */
  async function doing<T>(id: string, does: () => Promise<Answer<T>>): Promise<Answer<T> | null> {
    if (state.get().doing !== null) return null;
    state.set({ ...state.get(), doing: id, fault: null });
    const answer = await does();
    done(answer.ok ? null : { id, why: answer.problem });
    return answer;
  }

  return {
    state: state.get,
    watch: state.watch,
    start: look.start,
    stop: look.stop,
    wake: look.wake,
    put: (note) => look.know((notes) => withNote(notes, note)),
    sent: (told) => look.know((notes) => ({ ...notes, told: [told, ...notes.told.filter(({ sent }) => sent.id !== told.sent.id)] })),
    async act(id, what) {
      const answer = await doing(id, async () => keptIn(await sender.send(postNotesChange, { id, do: what, words: null })));
      if (answer?.ok !== true) return false;
      const { note } = answer.data;
      look.know((notes) => (note === null ? { ...notes, notes: notes.notes.filter((one) => one.id !== id) } : withNote(notes, note)));
      return true;
    },
    async untell(id) {
      const answer = await doing(id, () => sender.send(postNotesUntell, { id }));
      if (answer?.ok !== true) return null;
      const sent = answer.data;
      look.know((notes) => ({ ...notes, told: notes.told.map((one) => (one.sent.id === id ? { ...one, sent } : one)) }));
      return sent;
    },
  };
}

