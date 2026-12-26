import { type Answer, type Cancel, type Kept, type Problem, type Sender, createWatched } from "../../../sdk/use-cases";
import { type Note, type NoteKept, type Sent, type Told, postNotes, postNotesChange, postNotesTell } from "../entities/contract";
import { type Draft, type Keeping, type Sending, keepingOf, textOf } from "../entities/keeping";
import { isGoing } from "../entities/note";
import type { Section } from "../entities/section";
import { type NotesHere, keptIn } from "./notes";

/** The most bytes a note may have, as its routes take them. */
const MOST_BYTES = 16 * 1024;

/** Into the backlog, or to an agent. */
export type Way = "keep" | "tell";

export interface NotingFault {
  readonly way: Way;
  readonly why: Problem;
  /** The words that caused it, as they were typed. */
  readonly marks: readonly string[];
}

/** What was left last, so that the keyboard goes there. Each has a number of its own. */
export interface Left {
  readonly number: number;
  readonly place: string | null;
  /** The message, where it went to an agent. */
  readonly told: string | null;
}

export interface NotingState {
  /** What the sheet that is open is about; null while none is. */
  readonly draft: Draft | null;
  readonly doing: Way | null;
  readonly fault: NotingFault | null;
  readonly left: Left | null;
  /** The messages that were sent again, which are not shown any more. */
  readonly replaced: readonly string[];
}

/**
 * One note on its sheet. What is typed is kept as it is typed, apart from all the Mac says,
 * until the note was kept or the reader goes back; and it has one name however often it is
 * sent, so it is one note. Words that were refused as private stand in the field alone: what
 * outlives the page has the rest without them.
 */
export interface Noting {
  state(): NotingState;
  watch(changed: () => void): Cancel;
  start(): void;
  stop(): void;
  /** A new note on a section, or the one that was begun there. */
  open(section: Section, quote: string): void;
  /** Other words for a note there is. */
  change(note: Note): void;
  /** What did not go out, to be sent again. */
  again(told: Told): void;
  write(words: string): void;
  /** Into the backlog, or into the note whose words these are. */
  keep(): Promise<void>;
  tell(session: string): Promise<void>;
  /** The message is taken back, and what it said is there again. */
  untell(id: string): Promise<void>;
  /** Puts the sheet away; what is typed stays. */
  shut(): void;
  /** "Go back": what is typed goes too. */
  leave(): void;
}

export interface NotingParts {
  readonly project: string;
  readonly page: string;
  readonly sender: Sender;
  readonly kept: Kept;
  readonly notes: NotesHere;
  /** A name nobody else has. */
  readonly name: () => string;
}

const isSamePlace = (one: Draft, other: Pick<Draft, "note" | "place">) => one.note === other.note && one.place === other.place;

export function createNoting({ project, page, sender, kept, notes, name }: NotingParts): Noting {
  const isHere = (one: { readonly project: string; readonly page: string }) => one.project === project && one.page === page;
  const read = () => keepingOf(kept.read());
  const first = read();
  const replacedIn = ({ sendings }: Keeping) => sendings.filter((one) => isHere(one) && one.isReplaced).map(({ id }) => id);
  const state = createWatched<NotingState>({
    // Whoever was writing as the page was loaded again goes on writing.
    draft: first.drafts.find((one) => isHere(one) && one.once === first.open) ?? null,
    doing: null,
    fault: null,
    left: null,
    replaced: replacedIn(first),
  });
  const set = (more: Partial<NotingState>) => state.set({ ...state.get(), ...more });
  let unwatch: Cancel | null = null;
  let times = 0;
  /** The words that were refused as private, the longer first. The field may have them, the browser's store never. */
  let secrets: readonly string[] = [];

  const without = (draft: Draft): Draft => ({ ...draft, words: secrets.reduce((text, word) => text.replaceAll(word, ""), draft.words) });

  function store(change: (keeping: Keeping) => Keeping): void {
    const next = change(read());
    const { drafts, open, sendings } = next;
    kept.write(textOf({
      drafts: drafts.map(without),
      open,
      sendings: sendings.map((one) => (one.draft === null ? one : { ...one, draft: without(one.draft) })),
    }));
    const [was, now] = [state.get().replaced, replacedIn(next)];
    if (was.join() !== now.join()) set({ replaced: now });
  }

  const others = (keeping: Keeping, draft: Draft) => keeping.drafts.filter(({ once }) => once !== draft.once);

  function show(draft: Draft): void {
    set({ draft, fault: null });
    store((keeping) => ({ ...keeping, drafts: [...others(keeping, draft), draft], open: draft.once }));
  }

  const begun = (at: Pick<Draft, "note" | "place">) => read().drafts.find((one) => isHere(one) && isSamePlace(one, at)) ?? null;

  const drafted = (more: Omit<Draft, "once" | "onceTold" | "project" | "page">): Draft => ({
    once: name(),
    onceTold: name(),
    project,
    page,
    ...more,
  });

  /** It is where it should be, so nothing of it is typed any more. */
  function finish(draft: Draft, sent: Sent | null): void {
    const left: Left = { number: (times += 1), place: draft.place, told: sent?.id ?? null };
    // Whoever has put the sheet away meanwhile is reading, and is left there.
    set({ doing: null, ...(state.get().draft?.once === draft.once ? { draft: null, fault: null, left } : {}) });
    store((keeping) => {
      const { again } = draft;
      const replaced: Sending[] = again === null ? [] : [{ id: again, project, page, draft: null, isReplaced: true }];
      const told: Sending[] = sent === null ? [] : [{ id: sent.id, project, page, draft: { ...draft, again: null }, isReplaced: false }];
      return {
        drafts: others(keeping, draft),
        open: keeping.open === draft.once ? null : keeping.open,
        sendings: [...keeping.sendings.filter(({ id }) => id !== again), ...replaced, ...told],
      };
    });
  }

  function failed(draft: Draft, way: Way, why: Problem, marks: readonly string[]): void {
    // The sheet may be put away by now. What was typed on it is there when it is opened again.
    set({ doing: null, fault: state.get().draft?.once === draft.once ? { way, why, marks } : null });
    if (marks.length > 0) {
      secrets = [...new Set([...secrets, ...marks])].filter((word) => word !== "").sort((one, other) => other.length - one.length);
      store((keeping) => keeping);
    }
    void notes.wake();
  }

  function sentAs({ note, once, need, place, heading, quote }: Draft, words: string): Promise<Answer<NoteKept>> {
    if (note !== null) return sender.send(postNotesChange, { id: note, do: "change", words }, { most: MOST_BYTES });
    // Where it was kept the first time, though nobody heard so, it takes these words.
    return sender.send(postNotes, { once, project, page, need, place, heading, quote, words }, { most: MOST_BYTES });
  }

  /** The Mac says what became of a message: once it is over, what it said is let go. */
  function follow(): void {
    const { data } = notes.state();
    if (data === null) return;
    const sent = new Map(data.told.map((one) => [one.sent.id, one.sent]));
    const isWanted = (one: Sending) => {
      const now = sent.get(one.id);
      return now !== undefined && (one.isReplaced || isGoing(now) || now.again);
    };
    if (read().sendings.some((one) => isHere(one) && !isWanted(one))) {
      store((keeping) => ({ ...keeping, sendings: keeping.sendings.filter((one) => !isHere(one) || isWanted(one)) }));
    }
  }

  const wordsOf = (id: string) => read().sendings.find((one) => isHere(one) && one.id === id)?.draft ?? null;

  function shut(): void {
    const { draft } = state.get();
    if (draft === null) return;
    set({ draft: null, fault: null });
    const isEmpty = draft.words.trim() === "";
    store((keeping) => ({ ...keeping, drafts: isEmpty ? others(keeping, draft) : keeping.drafts, open: null }));
  }

  return {
    state: state.get,
    watch: state.watch,
    start() {
      const { draft } = state.get();
      if (draft !== null) show(draft);
      unwatch ??= notes.watch(follow);
    },
    stop() {
      unwatch?.();
      unwatch = null;
      // Another page is opened: its own sheets are its own.
      store((keeping) => ({ ...keeping, open: null }));
    },
    open(section, quote) {
      const place = section.places[0] ?? null;
      const before = begun({ note: null, place });
      const { need, heading } = section;
      const draft = before ?? drafted({ note: null, again: null, place, need, heading, quote, words: "" });
      show({ ...draft, quote: quote === "" ? draft.quote : quote });
    },
    change({ id, place, heading, quote, words }) {
      show(begun({ note: id, place }) ?? drafted({ note: id, again: null, place, need: null, heading, quote, words }));
    },
    again({ place, heading, sent }) {
      const [said, before] = [wordsOf(sent.id), begun({ note: null, place })];
      const draft = before ?? { ...(said ?? drafted({ note: null, again: null, place, need: null, heading, quote: "", words: "" })), once: name() };
      show({ ...draft, onceTold: name(), again: sent.id });
    },
    write(words) {
      const { draft, doing, fault } = state.get();
      if (draft === null || doing !== null) return;
      // A message cannot be given other words afterwards, so with other words it is another one.
      const isOther = fault?.way === "tell" && words !== draft.words;
      const next = { ...draft, words, onceTold: isOther ? name() : draft.onceTold };
      // What was wrong with the words is said until none of them stands there any more.
      const isMended = fault !== null && fault.marks.length > 0 && !fault.marks.some((mark) => words.includes(mark));
      set({ draft: next, fault: isMended ? null : fault });
      store((keeping) => ({ ...keeping, drafts: [...others(keeping, next), next] }));
    },
    async keep() {
      const { draft, doing } = state.get();
      const words = draft?.words.trim() ?? "";
      if (draft === null || doing !== null || words === "") return;
      set({ doing: "keep", fault: null });
      const answer = await sentAs(draft, words);
      const came = keptIn(answer);
      if (!came.ok) return failed(draft, "keep", came.problem, answer.ok ? answer.data.marks : []);
      if (came.data.note !== null) notes.put(came.data.note);
      finish(draft, null);
    },
    async tell(session) {
      const { draft, doing } = state.get();
      const words = draft?.words.trim() ?? "";
      if (draft === null || doing !== null || words === "") return;
      set({ doing: "tell", fault: null });
      const { onceTold: once, place, heading, quote } = draft;
      const answer = await sender.send(postNotesTell, { once, session, project, page, place, heading, quote, words }, { most: MOST_BYTES });
      if (!answer.ok) return failed(draft, "tell", answer.problem, []);
      const sent = { ...answer.data, text: null };
      notes.sent({ place, heading, sent });
      finish(draft, sent);
    },
    async untell(id) {
      const said = wordsOf(id);
      const sent = await notes.untell(id);
      if (sent?.state !== "cancelled" || said === null || begun({ note: null, place: said.place }) !== null) return;
      store((keeping) => ({ ...keeping, drafts: [...keeping.drafts, { ...said, once: name(), onceTold: name() }] }));
    },
    shut,
    leave() {
      const { draft } = state.get();
      if (draft === null) return;
      set({ draft: null, fault: null });
      store((keeping) => ({ ...keeping, drafts: others(keeping, draft), open: null }));
    },
  };
}
