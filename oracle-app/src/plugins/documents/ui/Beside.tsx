"use client";

import { type ReactNode, createContext, useContext, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { Part, Sheet, Step, useHost, useRunning, useSender } from "../../../sdk";
import type { Note, Notes, PageRead, PartRead, TasksBehind } from "../entities/contract";
import type { Draft } from "../entities/keeping";
import { type Section, sentenceOf, shortened, topOf } from "../entities/section";
import { type LookState, createBehind, createNotes } from "../use-cases/notes";
import { type Left, createNoting } from "../use-cases/noting";
import { type Pinned, PinsProvider, notesAt } from "./NoteMark";
import { NoteRows, type NoteWays, TaskRows } from "./NoteRows";
import { TakingBack, Writing } from "./NoteSheet";
import styles from "./Notes.module.css";
import { Way } from "./Way";
import { LENT } from "./library";
import { WORDS } from "./words";

const SAID = WORDS.notes;

/** One part beside the text, there because it has something to say. */
interface BesidePart {
  readonly name: "tasks" | "mine";
  readonly title: string;
  readonly count: number;
  readonly rows: ReactNode;
}

interface Around {
  readonly parts: readonly BesidePart[];
  readonly top: Section;
  /** What the page asks for on account of its notes; null while nobody has said how they stand. */
  readonly asked: string | null;
  /** Opens a part as a sheet, where it has no column. */
  readonly onOpen: (name: BesidePart["name"]) => void;
}

const Lent = createContext<Around | null>(null);
const useAround = (): Around | null => useContext(Lent);

/** The page's title as a section, for its heading. */
export const useTop = (): Section | null => useAround()?.top ?? null;

/** The first line of a page: it follows the notes, which are read again and again. */
export const useAsked = (page: PageRead): string => useAround()?.asked ?? page.asked;

/** What is said in a part that cannot be read now; anything else that is refused is about the page and said by it. */
const unreadIn = ({ refused }: LookState<unknown>): string | null => (refused?.status === 503 ? refused.says : null);

/** What holds now, as far as the Mac says it. */
const nowIn = <T,>({ data, refused }: LookState<T>): T | null => (refused === null ? data : null);

/** A draft has none of it: a note is left on what has landed. */
const NOBODY = { start: () => undefined, stop: () => undefined };

/** The list a sheet shows: a part, or the notes of one section. */
type Listed = BesidePart["name"] | Section;

interface BesideProps {
  readonly page: PageRead;
  readonly parts: readonly PartRead[];
  readonly children: ReactNode;
}

/**
 * The user's notes on a page and the tasks behind it (ADR-045 I24B): it lends them to the
 * page's headings and to what stands beside the text, and has the one sheet of all of them.
 */
export function Beside({ page, parts, children }: BesideProps) {
  const { reader, clock } = useHost();
  const sender = useSender();
  const { project, page: name, edition } = page;
  const [{ behind, notes, noting }] = useState(() => {
    const of = { project, page: name, reader, clock, front: LENT.front };
    const here = createNotes({ ...of, sender });
    return { behind: createBehind(of), notes: here, noting: createNoting({ project, page: name, sender, kept: LENT.typed, notes: here, name: LENT.name }) };
  });
  const isDraft = page.draft?.showing === true;
  useRunning(isDraft ? NOBODY : behind);
  useRunning(isDraft ? NOBODY : noting);
  useRunning(isDraft ? NOBODY : notes);
  // In another edition a section may stand elsewhere, or be gone.
  const read = useRef(edition);
  useEffect(() => {
    if (read.current === edition) return;
    read.current = edition;
    void notes.wake();
    void behind.wake();
  }, [edition, notes, behind]);

  const tasks = useSyncExternalStore(behind.watch, behind.state, behind.state);
  const mine = useSyncExternalStore(notes.watch, notes.state, notes.state);
  const writing = useSyncExternalStore(noting.watch, noting.state, noting.state);
  const [list, setList] = useState<Listed | null>(null);
  const [asked, setAsked] = useState<Note | null>(null);

  const top = useMemo(() => topOf(page, parts), [page, parts]);
  const now = isDraft ? null : nowIn(mine);
  const { doing, fault } = mine;
  const { replaced } = writing;
  const pins = useMemo<Pinned | null>(
    () =>
      now && {
        notes: now,
        told: now.told.filter(({ sent }) => sent.state !== "cancelled" && !replaced.includes(sent.id)),
        top,
        doing,
        onLeave: (section, quote) =>
          noting.open(section, quote === "" ? sentenceOf(parts, section, now.most_quoted) : shortened(quote, now.most_quoted)),
        onShow: setList,
        onUntell: (id) => void noting.untell(id),
        onAgain: noting.again,
      },
    [now, replaced, top, doing, noting, parts],
  );
  const ways: NoteWays = {
    doing,
    fault,
    onChange: noting.change,
    onTakeBack: setAsked,
    onTry: ({ id }) => void notes.act(id, "try"),
  };
  const beside = isDraft ? [] : [tasksPart(tasks), minePart(mine, ways)].filter((one) => one !== null);
  const around = { parts: beside, top, asked: now?.asked ?? null, onOpen: setList };

  // -- the one sheet, for whatever is open ------------------------------------------------

  const { draft } = writing;
  const listed = list === null ? null : listOf(list);
  const taking = mine.data?.notes.find(({ id }) => id === asked?.id) ?? null;
  // What is typed is shown as soon as it is known what can become of it.
  const shown = isDraft ? null : draft !== null && mine.data !== null ? writeIn(mine.data, draft) : taking !== null ? takeBack(taking) : listed;

  function listOf(of: Listed): Shown | null {
    if (typeof of === "string") {
      const part = beside.find((one) => one.name === of);
      return part === undefined ? null : { name: of, over: page.title, title: part.title, inside: part.rows };
    }
    const here = now === null ? [] : notesAt(now.notes, of);
    if (here.length === 0) return null;
    return { name: "section", over: SAID.mine, title: of.heading, inside: <NoteRows notes={here} of={of.heading} {...ways} /> };
  }

  function writeIn(data: Notes, of: Draft): Shown {
    const title = of.note === null ? SAID.leave : SAID.changing;
    const inside = <Writing key={of.once} notes={data} draft={of} state={writing} noting={noting} />;
    return { name: "write", over: `${page.name}, ${page.title}`, title, inside };
  }

  function takeBack(note: Note): Shown {
    const yes = async () => {
      if (await notes.act(note.id, "take_back")) setAsked(null);
    };
    const inside = <TakingBack note={note} doing={doing} fault={fault} onYes={() => void yes()} onBack={() => setAsked(null)} />;
    return { name: "back", over: `${page.name}, ${page.title}`, title: SAID.takingBack, inside };
  }

  const close = () => {
    noting.shut();
    setAsked(null);
    setList(null);
  };
  useKeyboardBack(shown !== null, writing.left);
  return (
    <Lent.Provider value={around}>
      <PinsProvider value={pins}>{children}</PinsProvider>
      {shown !== null && (
        <Sheet over={shown.over} title={shown.title} onClose={close}>
          <Step name={shown.name}>{shown.inside}</Step>
        </Sheet>
      )}
    </Lent.Provider>
  );
}

/** The first button of a heading's notes: the mark where there is one, else "Leave a note". */
const buttonAt = (place: string | null) =>
  document.querySelector<HTMLElement>(place === null ? "[data-notes-top] button" : `[data-notes~="${CSS.escape(place)}"] button`);

/**
 * Where the keyboard goes as the sheet closes. The browser gives it back to what opened the
 * sheet; a note that was kept has it at its mark, and one that is gone leaves it at the title.
 */
function useKeyboardBack(isOpen: boolean, left: Left | null): void {
  const before = useRef({ isOpen, left });
  useLayoutEffect(() => {
    const { isOpen: wasOpen, left: last } = before.current;
    before.current = { isOpen, left };
    if (isOpen || !wasOpen) return;
    const isLeft = left !== null && left !== last;
    if (!isLeft && document.activeElement !== document.body) return;
    const told = isLeft && left.told !== null ? document.querySelector<HTMLElement>(`[data-told="${CSS.escape(left.told)}"]`) : null;
    (told ?? (isLeft ? buttonAt(left.place) : null) ?? buttonAt(null))?.focus({ preventScroll: true });
  });
}

interface Shown {
  readonly name: string;
  readonly over: string;
  readonly title: string;
  readonly inside: ReactNode;
}

function tasksPart(state: LookState<TasksBehind>): BesidePart | null {
  const [unread, data] = [unreadIn(state), nowIn(state)];
  const part = { name: "tasks", title: SAID.tasks } as const;
  if (unread !== null) return { ...part, count: 0, rows: <p role="status">{unread}</p> };
  if (data === null || data.tasks.length === 0) return null;
  return { ...part, count: data.tasks.length, rows: <TaskRows {...data} /> };
}

function minePart(state: LookState<Notes>, ways: NoteWays): BesidePart | null {
  const [unread, data] = [unreadIn(state), nowIn(state)];
  const part = { name: "mine", title: SAID.mine } as const;
  if (unread !== null) return { ...part, count: 0, rows: <p role="status">{unread}</p> };
  if (data === null || data.notes.length === 0) return null;
  return { ...part, count: data.notes.length, rows: <NoteRows notes={data.notes} {...ways} /> };
}

/** The parts at the right of the text, where there is room for them. */
export function BesideColumn() {
  const { parts = [] } = useAround() ?? {};
  if (parts.length === 0) return null;
  return (
    <aside className={styles.column} aria-label={parts.map(({ title }) => title).join(", ")}>
      {parts.map(({ name, title, rows }) => (
        <Part key={name} title={title}>
          {rows}
        </Part>
      ))}
    </aside>
  );
}

/** The same where there is less room: each behind its name, in the row of the chapters. */
export function BesideWays() {
  const { parts = [], onOpen } = useAround() ?? {};
  return parts.map(({ name, title, count }) => (
    <Way key={name} onClick={() => onOpen?.(name)}>
      {WORDS.counted(title, count)}
    </Way>
  ));
}
