"use client";

import { type ReactNode, useEffect } from "react";
import { classes, tintOf, useHost } from "../../../sdk";
import { type Book, type BookPages, getDocumentsBook } from "../entities/contract";
import { Chapters } from "./Chapters";
import { Problem } from "./Problem";
import styles from "./Rows.module.css";
import { useAsking } from "./library";
import { WORDS } from "./words";

interface BookRowsProps {
  readonly books: readonly Book[];
  /** The project whose chapters are open. */
  readonly open: string | null;
  readonly onOpen: (project: string | null) => void;
  /** The part of its book that is open. */
  readonly part: string | null;
  readonly onPart: (part: string | null) => void;
}

/** Every project's documents, a row each; a tap opens its chapters in place. */
export function BookRows({ books, open, onOpen, part, onPart }: BookRowsProps) {
  return (
    <ul className={styles.rows}>
      {books.map((book) => (
        <li key={book.project} className={styles.row}>
          {book.why !== null && book.pages === 0 ? (
            <div className={styles.whole}>
              <span className={classes(styles.book, tintOf(book.tint))}>{book.name}</span>
              <span className={styles.second}>{book.why}</span>
            </div>
          ) : (
            <OneBook book={book} open={open === book.project} onOpen={(is) => onOpen(is ? book.project : null)}>
              <Inside project={book.project} part={part} onPart={onPart} />
            </OneBook>
          )}
        </li>
      ))}
    </ul>
  );
}

interface OneBookProps {
  readonly book: Book;
  readonly open: boolean;
  readonly onOpen: (open: boolean) => void;
  readonly children: ReactNode;
}

function OneBook({ book, open, onOpen, children }: OneBookProps) {
  return (
    <>
      <button type="button" className={styles.whole} aria-expanded={open} onClick={() => onOpen(!open)}>
        <span className={styles.apart}>
          <span className={classes(styles.book, tintOf(book.tint))}>{book.name}</span>
          <span>
            {WORDS.pages(book.pages)}{" "}
            <span className={styles.sign} aria-hidden="true">
              ›
            </span>
          </span>
        </span>
        {book.says !== "" && <span>{book.says}</span>}
        {book.lately !== null && <span className={styles.second}>{book.lately}</span>}
        {book.why !== null && <span className={styles.second}>{book.why}</span>}
      </button>
      {open && children}
    </>
  );
}

function Inside({ project, part, onPart }: { project: string } & Pick<BookRowsProps, "part" | "onPart">) {
  const { reader } = useHost();
  const [{ data, problem }, ask] = useAsking<string, BookPages>((of) => reader.read(getDocumentsBook, { query: { project: of } }));
  useEffect(() => ask(project), [ask, project]);
  return (
    <div className={styles.inside}>
      {problem !== null && <Problem why={problem} />}
      {data === null && problem === null && <p role="status">{WORDS.opening}</p>}
      {data !== null && <Chapters project={project} leaves={data.leaves} part={part} onPart={onPart} />}
    </div>
  );
}
