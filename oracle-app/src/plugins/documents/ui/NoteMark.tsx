"use client";

import { type ReactNode, createContext, useContext, useRef } from "react";
import { Heard, classes } from "../../../sdk";
import type { Note, Notes, Told } from "../entities/contract";
import { isStuck } from "../entities/note";
import { type Section, isAt } from "../entities/section";
import styles from "./Notes.module.css";
import { Way } from "./Way";
import { chosenAt } from "./chosen";
import { WORDS } from "./words";

const SAID = WORDS.notes;

/** What a page lends to its headings, so that notes can stand at them. */
export interface Pinned {
  readonly notes: Notes;
  /** What went to an agent from here and is still shown. */
  readonly told: readonly Told[];
  /** The page's title as a section. */
  readonly top: Section;
  /** The note or the message something is being done to. */
  readonly doing: string | null;
  /** @param quote what the reader has marked in the section, or nothing */
  onLeave(section: Section, quote: string): void;
  onShow(section: Section): void;
  onUntell(id: string): void;
  onAgain(told: Told): void;
}

const Pins = createContext<Pinned | null>(null);
export const PinsProvider = Pins.Provider;

/** Null where no note can be left: on a draft, and until the Mac has said how they stand. */
export const usePins = (): Pinned | null => useContext(Pins);

export const notesAt = (notes: readonly Note[], section: Section): readonly Note[] => notes.filter(({ place }) => isAt(section, place));

interface TitledProps {
  /** Null for a heading that is no section's: it only stands there. */
  readonly section: Section | null;
  /** The heading itself, which stays the same whatever comes beside it. */
  readonly children: ReactNode;
}

/** A heading with its notes: the mark that counts them, "Leave a note", and what was sent from here. */
export function Titled({ section, children }: TitledProps) {
  const pins = usePins();
  const box = useRef<HTMLDivElement>(null);
  return (
    <div ref={box} className={styles.titled} data-notes={section?.places.join(" ")} data-notes-top={section?.isTop || undefined}>
      <div className={styles.heading}>{children}</div>
      {section !== null && pins !== null && <Pinning section={section} pins={pins} of={() => box.current} />}
    </div>
  );
}

function Pinning({ section, pins, of }: { section: Section; pins: Pinned; of: () => HTMLElement | null }) {
  const { notes, told, doing, onLeave, onShow, onUntell, onAgain } = pins;
  const mine = notesAt(notes.notes, section);
  const sent = told.filter(({ place }) => isAt(section, place));
  /** A tap may let go of what is marked, so it is read as the finger comes down. */
  const chosen = useRef("");
  const choose = () => {
    const box = of();
    chosen.current = box === null ? "" : chosenAt(box);
  };
  return (
    <>
      <div className={styles.pins}>
        {mine.length > 0 && (
          <Way onClick={() => onShow(section)}>
            {SAID.mark(mine.length, mine.filter(isStuck).length)}
            <Heard>: {section.heading}</Heard>
          </Way>
        )}
        {section.places.length > 0 && (
          <Way
            onPointerDown={choose}
            onClick={() => {
              if (chosen.current === "") choose();
              onLeave(section, chosen.current);
              chosen.current = "";
            }}
          >
            {SAID.leave}
            <Heard>: {section.heading}</Heard>
          </Way>
        )}
      </div>
      {sent.map((one) => (
        <ToldLine key={one.sent.id} told={one} busy={doing !== null} onUntell={onUntell} onAgain={onAgain} />
      ))}
    </>
  );
}

interface ToldProps extends Pick<Pinned, "onUntell" | "onAgain"> {
  readonly told: Told;
  readonly busy: boolean;
}

/** What became of one message to an agent, as the Mac says it. */
function ToldLine({ told, busy, onUntell, onAgain }: ToldProps) {
  const { place, heading, sent } = told;
  return (
    <div className={styles.told} data-told={sent.id} tabIndex={-1}>
      <p role="status" className={classes(styles.says, styles[sent.tone])}>
        {place === null && `${SAID.gone(heading)}. `}
        {sent.says}
      </p>
      {sent.back !== null && (
        <Way disabled={busy} onClick={() => onUntell(sent.id)}>
          {sent.back}
        </Way>
      )}
      {sent.again && <Way onClick={() => onAgain(told)}>{SAID.sendAgain}</Way>}
    </div>
  );
}
