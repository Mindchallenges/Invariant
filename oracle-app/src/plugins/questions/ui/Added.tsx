"use client";

import { Button } from "../../../sdk";
import type { Added as One } from "../entities/draft";
import { addressOfFile } from "../entities/question";
import styles from "./Added.module.css";
import { WORDS } from "./words";

interface AddedProps {
  readonly id: string;
  readonly files: readonly One[];
  readonly onTakeAway: (file: string) => void;
}

/** The user's own pictures, on the Mac already and not sent yet. */
export function Added({ id, files, onTakeAway }: AddedProps) {
  if (files.length === 0) return null;
  return (
    <section>
      <h3 className={styles.heading}>{WORDS.added}</h3>
      <ul className={styles.files}>
        {files.map(({ file, kind }, n) => {
          const name = kind === "drawing" ? WORDS.drawing : WORDS.photo;
          return (
            <li key={file} className={styles.file}>
              <img src={addressOfFile(id, file)} alt="" className={styles.picture} />
              <span id={`added-${n}`}>{name}</span>
              <Button aria-describedby={`added-${n}`} onClick={() => onTakeAway(file)}>
                {WORDS.takeAway}
              </Button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
