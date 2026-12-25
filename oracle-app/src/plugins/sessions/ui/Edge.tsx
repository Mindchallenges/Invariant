"use client";

import { type ReactNode, type Ref, useImperativeHandle, useLayoutEffect, useRef, useState } from "react";
import { Heard, classes } from "../../../sdk";
import styles from "./Edge.module.css";
import { isCalm } from "./room";

/** For who keeps the page where it is: how much of its room an edge leaves free. */
export interface EdgeRoom {
  spare(): number;
}

interface EdgeProps {
  readonly at: "top" | "bottom";
  /** It stands in a box of its own on a Mac, and not on the edge of the page. */
  readonly isInBox?: boolean;
  readonly isOpen: boolean;
  readonly onOpen: () => void;
  /** What its row says while it is folded, and what a tap on it opens. */
  readonly row: ReactNode;
  readonly opens: string;
  /** What never folds away: it stands beside the row. */
  readonly beside?: ReactNode;
  /** What floats at its inner side, open or folded. */
  readonly over?: ReactNode;
  readonly ref?: Ref<EdgeRoom>;
  readonly children: ReactNode;
}

/**
 * What stands at the top or at the bottom of the page and folds to one row while
 * somebody reads. Its room stays its own, so nothing on the page moves by it. The
 * keyboard goes to what opened, and to the row where what had it is folded away.
 */
export function Edge({ at, isInBox = false, isOpen, onOpen, row, opens, beside, over, ref, children }: EdgeProps) {
  const [place, open, folded] = [useRef<HTMLDivElement>(null), useRef<HTMLDivElement>(null), useRef<HTMLDivElement>(null)];
  const button = useRef<HTMLButtonElement>(null);
  const was = useRef(isOpen);
  const isTapped = useRef(false);
  const [moves] = useState(() => !isCalm());

  useImperativeHandle(ref, () => ({ spare: () => (isOpen ? 0 : (place.current?.offsetHeight ?? 0) - (folded.current?.offsetHeight ?? 0)) }), [isOpen]);

  useLayoutEffect(() => {
    if (was.current === isOpen) return;
    was.current = isOpen;
    if (isOpen && isTapped.current) open.current?.focus({ preventScroll: true });
    if (!isOpen && open.current?.contains(document.activeElement) === true) button.current?.focus({ preventScroll: true });
    isTapped.current = false;
  }, [isOpen]);

  return (
    <div ref={place} className={classes(styles.edge, styles[at], isInBox && styles.boxed)} data-moves={moves}>
      <div ref={open} tabIndex={-1} hidden={!isOpen} className={classes(styles.open, moves && styles.moves)}>
        {isOpen && over}
        <div className={styles.inside}>{children}</div>
      </div>
      <div ref={folded} hidden={isOpen} className={classes(styles.folded, moves && styles.moves)}>
        {!isOpen && over}
        <button
          ref={button}
          type="button"
          className={styles.row}
          aria-expanded={false}
          onClick={() => {
            isTapped.current = true;
            onOpen();
          }}
        >
          <span className={styles.words}>{row}</span> <Heard>{opens}</Heard>
          <svg className={styles.sign} viewBox="0 0 16 16" aria-hidden="true">
            <path d={at === "top" ? "m3 6 5 5 5-5" : "m3 11 5-5 5 5"} />
          </svg>
        </button>
        {!isOpen && beside}
      </div>
    </div>
  );
}
