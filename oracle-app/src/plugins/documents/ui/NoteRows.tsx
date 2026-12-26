"use client";

import { type ReactNode, useEffect, useRef, useState } from "react";
import { Heard, classes, useFocusHeld } from "../../../sdk";
import type { Note, TaskBehind } from "../entities/contract";
import type { NoteFault } from "../use-cases/notes";
import styles from "./Notes.module.css";
import { Way, WayTo } from "./Way";
import { WORDS, wordsOfNotDone } from "./words";

const SAID = WORDS.notes;

interface FoldedProps {
  readonly rows: readonly { readonly key: string; readonly row: ReactNode }[];
  /** How many stand before the rest is asked for. */
  readonly shown: number;
  /** What opens the rest, in the Mac's words where it has some. */
  readonly more: string | null;
}

/** Rows with the first in view. The rest opens in place, and the keyboard goes on with the first of it. */
export function Folded({ rows, shown, more }: FoldedProps) {
  const [isOpen, setOpen] = useState(false);
  const next = useRef<HTMLLIElement>(null);
  useEffect(() => {
    if (isOpen) next.current?.focus();
  }, [isOpen]);
  const isFolded = !isOpen && more !== null && rows.length > shown;
  return (
    <ul className={styles.rows}>
      {(isFolded ? rows.slice(0, shown) : rows).map(({ key, row }, at) => (
        <li key={key} className={styles.row} {...(at === shown && isOpen ? { ref: next, tabIndex: -1 } : {})}>
          {row}
        </li>
      ))}
      {isFolded && (
        <li className={styles.row}>
          <Way onClick={() => setOpen(true)}>{more}</Way>
        </li>
      )}
    </ul>
  );
}

/** The tasks a page is the design of. */
export function TaskRows({ tasks, shown, more }: { tasks: readonly TaskBehind[]; shown: number; more: string | null }) {
  const rows = tasks.map(({ key, title, says, opens }) => ({
    key,
    row: (
      <div className={styles.inside}>
        <p className={styles.title}>{title}</p>
        <p className={styles.says}>{says}</p>
        <WayTo opens={opens}>
          {WORDS.showOnLine}
          <Heard>: {title}</Heard>
        </WayTo>
      </div>
    ),
  }));
  return <Folded rows={rows} shown={shown} more={more} />;
}

/** How many notes stand before "5 more". */
const SHOWN = 3;

/** What can be done with a note from its row. */
export interface NoteWays {
  readonly doing: string | null;
  readonly fault: NoteFault | null;
  onChange(note: Note): void;
  onTakeBack(note: Note): void;
  onTry(note: Note): void;
}

interface NoteRowsProps extends NoteWays {
  readonly notes: readonly Note[];
  /** The section whose notes these are, which its sheet names already. */
  readonly of?: string;
}

/** Notes, each with how it stands, as the Mac puts them in order. */
export function NoteRows({ notes, of, ...ways }: NoteRowsProps) {
  const rows = notes.map((note) => ({ key: note.id, row: <NoteRow note={note} of={of} {...ways} /> }));
  return <Folded rows={rows} shown={SHOWN} more={WORDS.more(notes.length - SHOWN)} />;
}

/** The button of each thing that may be done, and what it says. */
const DOES = {
  change: { says: SAID.change, on: "onChange" },
  try: { says: WORDS.tryAgain, on: "onTry" },
  take_back: { says: SAID.takeBack, on: "onTakeBack" },
} as const satisfies Record<Note["may"][number], { says: string; on: keyof NoteWays }>;

const ORDER = ["change", "try", "take_back"] as const;

function NoteRow({ note, of, doing, fault, ...on }: NoteWays & { note: Note; of: string | undefined }) {
  const held = useFocusHeld();
  const { id, place, heading, words, says, tone, may, opens } = note;
  const where = place === null ? SAID.gone(heading) : heading;
  return (
    <div {...held} className={styles.inside}>
      {where !== of && <p className={styles.title}>{where}</p>}
      <p className={styles.words}>{words}</p>
      <p className={classes(styles.says, styles[tone])}>{says}</p>
      <p role="status" className={classes(styles.says, doing !== id && styles.bad)}>
        {doing === id ? SAID.doing : fault?.id === id && wordsOfNotDone(fault.why)}
      </p>
      <div className={styles.ways}>
        {ORDER.filter((one) => may.includes(one)).map((one) => (
          <Way key={one} disabled={doing !== null} onClick={() => on[DOES[one].on](note)}>
            {DOES[one].says}
            <Heard>: {heading}</Heard>
          </Way>
        ))}
        {opens !== null && (
          <WayTo opens={opens}>
            {WORDS.showOnLine}
            <Heard>: {heading}</Heard>
          </WayTo>
        )}
      </div>
    </div>
  );
}
